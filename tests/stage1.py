"""阶段 1 测试脚本"""
import sys
import os
# 添加项目根目录的 src 到 Python 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

def test_config():
    print("\n🧪 测试 1: 配置加载")
    try:
        from mini_harness.config import CONFIG
        print(f"✅ 配置加载成功")
        print(f"   模型: {CONFIG.main_model.model}")
        return True
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return False

def test_agent_init():
    print("\n🧪 测试 2: Agent 初始化")
    try:
        from mini_harness.agent import SimpleAgent
        agent = SimpleAgent()
        print(f"✅ Agent 初始化成功")
        return True, agent
    except Exception as e:
        print(f"❌ Agent 初始化失败: {e}")
        return False, None

def test_single_turn(agent):
    print("\n🧪 测试 3: 单轮对话")
    try:
        reply = agent.chat("请自我介绍")
        print(f"🤖 AI: {reply[:50]}...")
        print(f"✅ 单轮对话成功")
        return True
    except Exception as e:
        print(f"❌ 单轮对话失败: {e}")
        return False

def test_multi_turn(agent):
    print("\n🧪 测试 4: 多轮对话（记忆能力）")
    try:
        agent.chat("我的名字叫小明")
        reply = agent.chat("我叫什么名字？")
        print(f"🤖 AI: {reply}")
        if "小明" in reply:
            print(f"✅ AI 记住了信息")
            return True
        else:
            print(f"⚠️ AI 可能没有记住")
            return False
    except Exception as e:
        print(f"❌ 多轮对话失败: {e}")
        return False

def main():
    print("\n🚀 Mini-Harness 阶段 1 测试套件")
    results = []
    results.append(("配置加载", test_config()))
    success, agent = test_agent_init()
    results.append(("Agent 初始化", success))
    if success:
        results.append(("单轮对话", test_single_turn(agent)))
        results.append(("多轮对话", test_multi_turn(agent)))
    
    print("\n📊 测试结果汇总")
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\n总计: {passed}/{total} 通过")
    if passed == total:
        print("\n🎉 恭喜！阶段 1 所有测试通过！")

if __name__ == "__main__":
    main()