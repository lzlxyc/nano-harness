"""最简单的 Agent 实现 - 仅支持对话"""
import json
from telnetlib import TN3270E
from openai import OpenAI

from mini_harness.config import CONFIG
from mini_harness.tool import ToolBase, TOOLS


class SimpleAgent:
    """简单对话 Agent"""
    
    def __init__(self):
        """初始化 Agent"""
        self.client = OpenAI(
            api_key=CONFIG.api_key,
            base_url=CONFIG.base_url
        )
        self.messages = [
            {
                "role": "system",
                "content": CONFIG.system_prompt
            }
        ]
        print("🤖 Agent 初始化完成")
    
    def chat(self, user_input: str) -> str:
        """发送消息并获取回复"""
        # 1. 添加用户消息到历史
        self.messages.append({
            "role": "user",
            "content": user_input
        })
        
        # 2. 调用 API
        try:
            response = self.client.chat.completions.create(
                model=CONFIG.main_model.model,
                messages=self.messages,
                max_tokens=CONFIG.main_model.max_tokens,
                temperature=CONFIG.main_model.temperature
            )
        except Exception as e:
            return f"❌ API 调用失败: {e}"
        
        # 3. 提取回复
        reply = response.choices[0].message.content
        
        # 4. 添加 AI 回复到历史
        self.messages.append({
            "role": "assistant",
            "content": reply
        })
        
        # 5. 打印 token 使用量
        if response.usage:
            print(f"   [tokens] 输入: {response.usage.prompt_tokens}, "
                  f"输出: {response.usage.completion_tokens}")
        
        return reply
    
    def run(self):
        """运行交互式对话循环"""
        print("\n" + "="*60)
        print("💬 简单对话模式")
        print("="*60)
        print("命令：quit / exit / bye - 退出程序")
        print("="*60 + "\n")
        
        while True:
            try:
                user_input = input("你: ").strip()
                
                if user_input.lower() in ["quit", "exit", "bye"]:
                    print("\n👋 再见！")
                    break
                
                if not user_input:
                    continue
                
                print("\n🤖 AI 思考中...\n")
                reply = self.chat(user_input)
                print(f"AI: {reply}\n")
                
            except KeyboardInterrupt:
                print("\n\n⚠️ 检测到 Ctrl+C，退出程序")
                break
            except Exception as e:
                print(f"\n❌ 错误: {e}\n")


class ToolAgent:
    """带工具调用的 Agent"""

    def __init__(self, tools: list[ToolBase] = None):
        self.client = OpenAI(
            api_key=CONFIG.api_key,
            base_url=CONFIG.base_url
        )
        self.tools = tools or TOOLS
        self.tool_registry = {t.name: t for t in self.tools}
        self.api_tools = [t.to_api_format() for t in self.tools]

        self.messages = [
            {
                "role": "system",
                "content": CONFIG.system_prompt
            }
        ]

        print(f"🤖 Agent 初始化完成")
        print(f"   可用工具: {[t.name for t in self.tools]}")

    def chat(self, user_input: str) -> str:
        """发送消息并获取回复（支持工具调用）"""
        self.messages.append({
            "role": "user",
            "content": user_input
        })
        
        max_iterations = 10
        for i in range(max_iterations):
            print(f"\n🔄 迭代 {i+1}")
            
            try:
                response = self.client.chat.completions.create(
                    model=CONFIG.main_model.model,
                    messages=self.messages,
                    tools=self.api_tools if self.api_tools else None,
                    max_tokens=CONFIG.main_model.max_tokens,
                    temperature=CONFIG.main_model.temperature
                )
            except Exception as e:
                return f"❌ API 调用失败: {e}"
            
            message = response.choices[0].message
            
            if message.tool_calls:
                print(f"🔧 AI 请求调用 {len(message.tool_calls)} 个工具")
                self.messages.append(message.model_dump())
                
                for tool_call in message.tool_calls:
                    result = self._execute_tool(tool_call)
                    self.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })
                continue
            else:
                reply = message.content
                self.messages.append({
                    "role": "assistant",
                    "content": reply
                })
                return reply
        
        return "❌ 达到最大迭代次数，任务未完成"
    
    def _execute_tool(self, tool_call) -> str:
        """执行单个工具调用"""
        tool_name = tool_call.function.name
        tool_args_json = tool_call.function.arguments
        
        print(f"   🔧 执行工具: {tool_name}")
        print(f"      参数: {tool_args_json}")
        
        tool = self.tool_registry.get(tool_name)
        if not tool:
            return f"[错误] 未知工具: {tool_name}"
        
        try:
            args = tool.parameters.model_validate_json(tool_args_json)
        except Exception as e:
            return f"[错误] 参数解析失败: {e}"
        
        try:
            result = tool.function(args)
            print(f"      结果: {result[:100]}..." if len(result) > 100 else f"      结果: {result}")
            return result
        except Exception as e:
            return f"[错误] 工具执行失败: {e}"
    
    def run(self):
        """运行交互式对话"""
        print("\n" + "="*60)
        print("🛠️ 工具调用模式")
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
                print(f"\n✅ AI: {reply}\n")
                
            except KeyboardInterrupt:
                print("\n\n⚠️ 退出程序")
                break
            except Exception as e:
                print(f"\n❌ 错误: {e}\n")


def main():
    agent = ToolAgent()
    agent.run()


if __name__ == "__main__":
    main()