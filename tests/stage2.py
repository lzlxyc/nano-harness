"""阶段 2 测试脚本"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def test_tool_definition():
    print("\n🧪 测试 1: 工具定义")
    try:
        from mini_harness.tool import ToolBase, ReadFileInput, read_file
        
        tool = ToolBase(
            name="test_tool",
            description="测试工具",
            parameters=ReadFileInput,
            function=read_file
        )
        
        print(f"✅ 工具定义成功")
        api_format = tool.to_api_format()
        print(f"   API 格式: {api_format['function']['name']}")
        return True
    except Exception as e:
        print(f"❌ 工具定义失败: {e}")
        return False


def test_read_file_tool():
    print("\n🧪 测试 2: read_file 工具")
    try:
        from mini_harness.tool import read_file, ReadFileInput
        
        test_file = "sandbox/hello.txt"
        os.makedirs("sandbox", exist_ok=True)
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("Hello, World!\n这是测试文件。")
        
        inp = ReadFileInput(file_path=test_file)
        result = read_file(inp)
        
        print(f"📄 读取结果:\n{result}")
        
        if "[成功]" in result and "Hello, World!" in result:
            print(f"\n✅ read_file 工具测试通过")
            return True
        else:
            print(f"\n❌ read_file 返回异常")
            return False
    except Exception as e:
        print(f"❌ read_file 测试失败: {e}")
        return False


def test_agent_with_tools():
    print("\n🧪 测试 3: Agent 工具调用")
    try:
        from mini_harness.agent import ToolAgent
        
        agent = ToolAgent()
        question = "请读取 sandbox/hello.txt 文件的内容"
        print(f"👤 用户: {question}")
        
        reply = agent.chat(question)
        print(f"\n🤖 AI: {reply}")
        
        if "Hello" in reply or "测试文件" in reply:
            print(f"\n✅ Agent 成功调用了工具")
            return True
        else:
            print(f"\n⚠️ AI 可能没有正确使用工具")
            return False
    except Exception as e:
        print(f"❌ Agent 工具调用测试失败: {e}")
        return False


def main():
    print("\n🚀 Mini-Harness 阶段 2 测试套件")
    results = []
    results.append(("工具定义", test_tool_definition()))
    results.append(("read_file 工具", test_read_file_tool()))
    results.append(("Agent 工具调用", test_agent_with_tools()))
    
    print("\n📊 测试结果汇总")
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\n总计: {passed}/{total} 通过")
    if passed == total:
        print("\n🎉 恭喜！阶段 2 所有测试通过！")


if __name__ == "__main__":
    main()