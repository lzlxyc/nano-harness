"""最简单的 Agent 实现 - 仅支持对话"""
from openai import OpenAI
from mini_harness.config import CONFIG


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


def main():
    agent = SimpleAgent()
    agent.run()


if __name__ == "__main__":
    main()