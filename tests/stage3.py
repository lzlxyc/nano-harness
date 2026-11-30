"""阶段 3 测试脚本"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def test_retry_mechanism():
    print("\n🧪 测试 1: 重试机制")
    try:
        import httpx
        from openai import APIConnectionError
        from mini_harness.retry_request import retry_call

        call_count = 0
        def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise APIConnectionError(
                    request=httpx.Request("POST", "http://mock"))
            return "成功"

        result = retry_call(failing_func, max_retry=5, retry_base=0.01)
        print(f"✅ 重试机制工作正常，调用 {call_count} 次后成功")
        return True
    except Exception as e:
        print(f"❌ 重试机制测试失败: {e}")
        return False


def test_stream_output():
    print("\n🧪 测试 2: 流式输出")
    try:
        from mini_harness.agent import StreamAgent
        
        agent = StreamAgent()
        print("👤 用户: 你好")
        reply = agent.chat("你好")
        print(f"\n✅ 流式输出正常工作")
        return True
    except Exception as e:
        print(f"❌ 流式输出测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("\n🚀 Mini-Harness 阶段 3 测试套件")
    results = []
    results.append(("重试机制", test_retry_mechanism()))
    results.append(("流式输出", test_stream_output()))
    
    print("\n📊 测试结果汇总")
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\n总计: {passed}/{total} 通过")
    if passed == total:
        print("\n🎉 恭喜！阶段 3 所有测试通过！")


if __name__ == "__main__":
    main()