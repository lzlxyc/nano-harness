"""最简单的 Agent 实现 - 仅支持对话"""
import json
from openai import OpenAI

from mini_harness.config import CONFIG
from mini_harness.retry_request import retry_call
from mini_harness.tool import ToolBase, TOOLS


class StreamAgent:
    """支持流式输出和重试的 Agent"""
    
    def __init__(self, tools: list[ToolBase] = None):
        self.client = OpenAI(
            api_key=CONFIG.api_key,
            base_url=CONFIG.base_url,
            max_retries=0  # 我们自己处理重试
        )
        
        self.tools = tools or TOOLS
        self.tool_registry = {t.name: t for t in self.tools}
        self.api_tools = [t.to_api_format() for t in self.tools]
        
        self.messages = [
            {
                "role": "system",
                "content": (
                    "你是一个有帮助的编程助手。你可以使用工具来完成任务。\n"
                    "当需要读取文件时，使用 read_file 工具。\n"
                    "请用中文回答问题。"
                )
            }
        ]
        
        print(f"🤖 Agent 初始化完成")
        print(f"   可用工具: {[t.name for t in self.tools]}")
        print(f"   流式输出: {CONFIG.stream}")
    
    def _request_stream(self):
        """发起流式请求"""
        response = self.client.chat.completions.create(
            model=CONFIG.main_model.model,
            messages=self.messages,
            tools=self.api_tools if self.api_tools else None,
            max_tokens=CONFIG.main_model.max_tokens,
            temperature=CONFIG.main_model.temperature,
            stream=CONFIG.stream,
            stream_options={'include_usage': True} if CONFIG.stream else None
        )
        return response
    
    def chat(self, user_input: str) -> str:
        """发送消息并获取回复（支持流式和重试）"""
        self.messages.append({
            "role": "user",
            "content": user_input
        })
        
        max_iterations = 10
        for i in range(max_iterations):
            print(f"\n🔄 迭代 {i+1}")
            
            # 使用重试机制调用 API
            try:
                response = retry_call(
                    lambda: self._request_stream(),
                    max_retry=CONFIG.retry.max_retry,
                    rate_retry=CONFIG.retry.rate_retry,
                    retry_base=CONFIG.retry.retry_base,
                    rate_base=CONFIG.retry.rate_base,
                    rate_cap=CONFIG.retry.rate_cap
                )
            except Exception as e:
                return f"❌ API 调用失败: {e}"
            
            # 处理流式响应
            if CONFIG.stream:
                message = self._handle_stream_response(response)
            else:
                message = response.choices[0].message
            
            # 检查是否有工具调用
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
                continue
            else:
                reply = message.content if hasattr(message, 'content') else str(message)
                self.messages.append({
                    "role": "assistant",
                    "content": reply
                })
                return reply
        
        return "❌ 达到最大迭代次数，任务未完成"
    
    def _handle_stream_response(self, response):
        """处理流式响应"""
        buffer = ''
        reasoning = ''
        tool_calls = []
        usage = None
        
        print("\n🤖 AI: ", end='', flush=True)
        
        for chunk in response:
            # 处理使用量信息
            if hasattr(chunk, 'usage') and chunk.usage:
                usage = chunk.usage
                print(f"\n   [tokens] 输入: {usage.prompt_tokens}, 输出: {usage.completion_tokens}")
            
            if not chunk.choices:
                continue
            
            delta = chunk.choices[0].delta
            
            # 处理推理内容（thinking mode）
            if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                reasoning += delta.reasoning_content
                print(delta.reasoning_content, end='', flush=True)
            
            # 处理普通内容
            if hasattr(delta, 'content') and delta.content:
                buffer += delta.content
                print(delta.content, end='', flush=True)
            
            # 处理工具调用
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
        
        print()  # 换行
        
        # 构造消息对象
        class Message:
            def __init__(self, content, tool_calls_list, reasoning_content):
                self.content = content
                self.tool_calls = tool_calls_list if tool_calls_list else None
                self.reasoning_content = reasoning_content
            
            def model_dump(self, exclude_none=False):
                d = {'role': 'assistant', 'content': self.content}
                if self.reasoning_content:
                    d['reasoning_content'] = self.reasoning_content
                if self.tool_calls:
                    d['tool_calls'] = self.tool_calls
                return d
        
        # 转换工具调用格式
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
        
        return Message(buffer, formatted_tool_calls if formatted_tool_calls else None, reasoning)
    
    def _execute_tool(self, tool_call) -> str:
        """执行单个工具调用"""
        tool_name = tool_call.function.name
        tool_args_json = tool_call.function.arguments
        
        print(f"   🔧 执行工具: {tool_name}")
        
        tool = self.tool_registry.get(tool_name)
        if not tool:
            return f"[错误] 未知工具: {tool_name}"
        
        try:
            args = tool.parameters.model_validate_json(tool_args_json)
        except Exception as e:
            return f"[错误] 参数解析失败: {e}"
        
        try:
            result = tool.function(args)
            return result
        except Exception as e:
            return f"[错误] 工具执行失败: {e}"
    
    def run(self):
        """运行交互式对话"""
        print("\n" + "="*60)
        print("🛠️ 流式输出 + 重试模式")
        print("="*60)
        print("可用工具:")
        for tool in self.tools:
            print(f"  - {tool.name}: {tool.description[:50]}...")
        print("\n命令: quit / exit - 退出程序")
        print("="*60 + "\n")
        
        while True:
            try:
                user_input = input("你: ").strip()
                
                if user_input.lower() in ["quit", "exit"]:
                    print("\n👋 再见！")
                    break
                
                if not user_input:
                    continue
                
                print("\n🤖 AI 处理中...")
                reply = self.chat(user_input)
                print(f"\n✅ 完成\n")
                
            except KeyboardInterrupt:
                print("\n\n⚠️ 退出程序")
                break
            except Exception as e:
                print(f"\n❌ 错误: {e}\n")

def main():
    agent = StreamAgent()
    agent.run()


if __name__ == "__main__":
    main()