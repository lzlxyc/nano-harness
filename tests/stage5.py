import sys
import os
import subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def test_cli_help():
    print("\n🧪 测试 1: CLI 帮助信息")
    try:
        # 让子进程也能找到 src 下的 mini_harness 包
        src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
        env = os.environ.copy()
        env["PYTHONPATH"] = src_dir + os.pathsep + env.get("PYTHONPATH", "")

        result = subprocess.run(
            [sys.executable, "-m", "mini_harness.main", "--help"],
            capture_output=True,
            text=True,
            cwd=os.path.dirname(__file__),
            env=env,
        )
        
        if result.returncode == 0 and "--task" in result.stdout:
            print(f"✅ CLI 帮助信息正常")
            print(f"   输出: {result.stdout[:200]}...")
            return True
        else:
            print(f"❌ CLI 帮助信息异常")
            print(f"   stderr: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ CLI 测试失败: {e}")
        return False


def test_import_main():
    print("\n🧪 测试 2: 导入 main 模块")
    try:
        from mini_harness.main import main, EXIT_CODES
        print(f"✅ main 模块导入成功")
        print(f"   退出码: {EXIT_CODES}")
        return True
    except Exception as e:
        print(f"❌ main 模块导入失败: {e}")
        return False


def main():
    print("\n🚀 Mini-Harness 阶段 5 测试套件")
    results = []
    results.append(("CLI 帮助", test_cli_help()))
    results.append(("导入 main", test_import_main()))
    
    print("\n📊 测试结果汇总")
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\n总计: {passed}/{total} 通过")
    if passed == total:
        print("\n🎉 恭喜！阶段 5 所有测试通过！")


if __name__ == "__main__":
    main()