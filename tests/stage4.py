import sys
import os
import json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def test_session_save_load():
    print("\n🧪 测试 1: 会话保存和加载")
    try:
        from mini_harness.agent import MemoryAgent
        from mini_harness.config import CONFIG
        
        # 创建 Agent 并发送消息
        agent = MemoryAgent()
        agent.chat("我的名字叫小明")
        
        # 检查会话文件是否存在
        if CONFIG.context.session_path.exists():
            data = json.loads(CONFIG.context.session_path.read_text(encoding='utf-8'))
            print(f"✅ 会话文件已创建，包含 {len(data)} 条消息")
            
            # 检查是否包含我们的消息
            has_xiaoming = any("小明" in str(msg) for msg in data)
            if has_xiaoming:
                print(f"✅ 会话内容正确")
                return True
            else:
                print(f"⚠️ 会话内容可能不完整")
                return False
        else:
            print(f"❌ 会话文件未创建")
            return False
    except Exception as e:
        print(f"❌ 会话测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_compact():
    print("\n🧪 测试 2: 上下文压缩")
    try:
        from mini_harness.compact import COMPACT
        from openai import OpenAI
        from mini_harness.config import CONFIG
        
        client = OpenAI(api_key=CONFIG.api_key, base_url=CONFIG.base_url)
        
        # 创建大量消息
        messages = [{'role': 'system', 'content': '你是助手'}]
        for i in range(20):
            messages.append({'role': 'user', 'content': f'这是第 {i} 条消息'})
            messages.append({'role': 'assistant', 'content': f'这是第 {i} 条回复'})
        
        print(f"压缩前: {len(messages)} 条消息")
        
        # 压缩
        compressed = COMPACT.compact(client, messages)
        
        print(f"压缩后: {len(compressed)} 条消息")
        
        if len(compressed) < len(messages):
            print(f"✅ 压缩成功，减少了 {len(messages) - len(compressed)} 条消息")
            return True
        else:
            print(f"⚠️ 消息数量未减少")
            return False
    except Exception as e:
        print(f"❌ 压缩测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("\n🚀 Mini-Harness 阶段 4 测试套件")
    results = []
    results.append(("会话保存加载", test_session_save_load()))
    results.append(("上下文压缩", test_compact()))
    
    print("\n📊 测试结果汇总")
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\n总计: {passed}/{total} 通过")
    if passed == total:
        print("\n🎉 恭喜！阶段 4 所有测试通过！")


if __name__ == "__main__":
    main()