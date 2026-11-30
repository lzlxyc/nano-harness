"""最简单的 Agent 实现 - 仅支持对话"""
import json
from pathlib import Path
from openai import OpenAI

from mini_harness.config import CONFIG
from mini_harness.retry_request import retry_call
from mini_harness.tool import ToolBase, TOOLS
from mini_harness.compact import COMPACT


def atomic_write(path: Path, data: str):
    """原子写入：先写临时文件，再重命名"""
    tmp = path.with_suffix('.tmp')
    tmp.write_text(data, encoding='utf-8')
    tmp.rename(path)


class MemoryAgent:
    """支持会话保存和上下文压缩的 Agent"""
    
    def __init__(self, tools: list[ToolBase] = None):
        self.client = OpenAI(
            api_key=CONFIG.api_key,
            base_url=CONFIG.base_url,
            max_retries=0
        )
        
        self.tools = tools or TOOLS
        self.tool_registry = {t.name: t for t in self.tools}
        self.api_tools = [t.to_api_format() for t in self.tools]
        
        self.system_message = {
            "role": "system",
            "content": (
                "你是一个有帮助的编程助手。你可以使用工具来完成任务。\n"
                "当需要读取文件时，使用 read_file 工具。\n"
                "请用中文回答问题。"
            )
        }
        self.messages = [self.system_message]
        self.last_prompt_tokens = 0
        
        print(f"🤖 Agent 初始化完成")
        print(f"   可用工具: {[t.name for t in self.tools]}")
        print(f"   会话文件: {CONFIG.context.session_path}")
    
    def load_memory(self) -> None:
        """加载会话历史"""
        if CONFIG.context.session_path.exists():
            ans = input('\n发现历史会话，是否继续？(yes/no) -> ').strip().lower()
            if ans in CONFIG.context.agree_words:
                try:
                    data = json.loads(CONFIG.context.session_path.read_text(encoding='utf-8'))
                    self.messages = data
                    print(f"✅ 已加载 {len(self.messages)} 条历史消息")
                except (OSError, json.JSONDecodeError) as e:
                    print(f"❌ 加载失败: {e}，开始新对话")
    
    def save_memory(self, quiet: bool = False) -> None:
        """保存会话历史"""
        try:
            data = json.dumps(self.messages, indent=2, ensure_ascii=False)
            atomic_write(CONFIG.context.session_path, data)
            if not quiet:
                print(f"💾 会话已保存")
        except (TypeError, ValueError, OSError) as e:
            print(f"❌ 保存失败: {e}")
    
    def check_and_compact(self) -> None:
        """检查是否需要压缩上下文"""
        if self.last_prompt_tokens >= CONFIG.context.compact_limit:
            print(f"\n⚠️ Token 数 ({self.last_prompt_tokens}) 超过阈值 ({CONFIG.context.compact_limit})，触发压缩")
            self.messages = COMPACT.compact(self.client, self.messages, CONFIG.context.session_path)
            self.save_memory(quiet=True)
            self.last_prompt_tokens = 0
    
    def chat(self, user_input: str) -> str:
        """发送消息并获取回复"""
        self.messages.append({
            "role": "user",
            "content": user_input
        })
        
        max_iterations = 10
        for i in range(max_iterations):
            # 检查是否需要压缩
            self.check_and_compact()
            
            print(f"\n🔄 迭代 {i+1}")
            
            # 调用 API
            try:
                response = retry_call(
                    lambda: self.client.chat.completions.create(
                        model=CONFIG.main_model.model,
                        messages=self.messages,
                        tools=self.api_tools if self.api_tools else None,
                        max_tokens=CONFIG.main_model.max_tokens,
                        temperature=CONFIG.main_model.temperature,
                        stream=CONFIG.stream,
                        stream_options={'include_usage': True} if CONFIG.stream else None
                    ),
                    max_retry=CONFIG.retry.max_retry
                )
            except Exception as e:
                return f"❌ API 调用失败: {e}"
            
            # 处理响应
            if CONFIG.stream:
                message = self._handle_stream_response(response)
            else:
                message = response.choices[0].message
                if response.usage:
                    self.last_prompt_tokens = response.usage.prompt_tokens
                    print(f"   [tokens] 输入: {response.usage.prompt_tokens}, 输出: {response.usage.completion_tokens}")
            
            # 检查工具调用
            if hasattr(message, 'tool_calls') and message.tool_calls:
                print(f"🔧 AI 请求调用 {len(message.tool_calls)} 个工具")
                self.messages.append(message.model_dump(exclude_none=True))
                
                for tool_call in message.tool_calls:
                    result = self._execute_tool(tool_call)
                    self.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })
                
                self.save_memory(quiet=True)
                continue
            else:
                reply = message.content if hasattr(message, 'content') else str(message)
                self.messages.append({
                    "role": "assistant",
                    "content": reply
                })
                self.save_memory(quiet=True)
                return reply
        
        return "❌ 达到最大迭代次数"
    
    def _handle_stream_response(self, response):
        """处理流式响应（简化版）"""
        buffer = ''
        tool_calls = []
        usage = None
        
        print("\n🤖 AI: ", end='', flush=True)
        
        for chunk in response:
            if hasattr(chunk, 'usage') and chunk.usage:
                usage = chunk.usage
                self.last_prompt_tokens = usage.prompt_tokens
                print(f"\n   [tokens] 输入: {usage.prompt_tokens}, 输出: {usage.completion_tokens}")
            
            if not chunk.choices:
                continue
            
            delta = chunk.choices[0].delta
            
            if hasattr(delta, 'content') and delta.content:
                buffer += delta.content
                print(delta.content, end='', flush=True)
            
            if hasattr(delta, 'tool_calls') and delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    while len(tool_calls) <= idx:
                        tool_calls.append({'id': '', 'function': {'name': '', 'arguments': ''}})
                    if tc.id:
                        tool_calls[idx]['id'] = tc.id
                    if tc.function:
                        if tc.function.name:
                            tool_calls[idx]['function']['name'] += tc.function.name
                        if tc.function.arguments:
                            tool_calls[idx]['function']['arguments'] += tc.function.arguments
        
        print()
        
        class Message:
            def __init__(self, content, tool_calls_list):
                self.content = content
                self.tool_calls = tool_calls_list if tool_calls_list else None
            
            def model_dump(self, exclude_none=False):
                d = {'role': 'assistant', 'content': self.content}
                if self.tool_calls:
                    d['tool_calls'] = self.tool_calls
                return d
        
        formatted_tool_calls = []
        for tc in tool_calls:
            if tc['id'] and tc['function']['name']:
                formatted_tool_calls.append({
                    'id': tc['id'],
                    'function': {
                        'name': tc['function']['name'],
                        'arguments': tc['function']['arguments']
                    }
                })
        
        return Message(buffer, formatted_tool_calls if formatted_tool_calls else None)
    
    def _execute_tool(self, tool_call) -> str:
        """执行工具调用"""
        tool_name = tool_call.function.name
        tool_args_json = tool_call.function.arguments
        
        print(f"   🔧 执行: {tool_name}")
        
        tool = self.tool_registry.get(tool_name)
        if not tool:
            return f"[错误] 未知工具: {tool_name}"
        
        try:
            args = tool.parameters.model_validate_json(tool_args_json)
            return tool.function(args)
        except Exception as e:
            return f"[错误] {e}"
    
    def run(self):
        """运行交互式对话"""
        self.load_memory()
        
        print("\n" + "="*60)
        print("💾 会话管理 + 上下文压缩模式")
        print("="*60)
        print("命令: quit / exit - 退出程序")
        print("="*60 + "\n")
        
        while True:
            try:
                user_input = input("你: ").strip()
                
                if user_input.lower() in ["quit", "exit"]:
                    self.save_memory()
                    print("\n👋 再见！")
                    break
                
                if not user_input:
                    continue
                
                print("\n🤖 AI 处理中...")
                reply = self.chat(user_input)
                print(f"\n✅ 完成\n")
                
            except KeyboardInterrupt:
                print("\n\n⚠️ 退出程序")
                self.save_memory()
                break
            except Exception as e:
                print(f"\n❌ 错误: {e}\n")


def main():
    agent = MemoryAgent()
    agent.run()

if __name__ == "__main__":
    main()