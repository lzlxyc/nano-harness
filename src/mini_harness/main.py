"""命令行入口"""
import argparse
import json
from pathlib import Path
from mini_harness.config import CONFIG
from mini_harness.agent import MemoryAgent
from mini_harness.tool import TOOLS


EXIT_CODES = {
    'COMPLETED': 0,
    'ERROR': 1,
    'EXHAUSTED': 3,
    'TIMEOUT': 4,
    'INTERRUPTED': 130
}


def main():
    parser = argparse.ArgumentParser(description='My Agent - AI 编程助手')
    parser.add_argument('--task', default=None, help='单次任务模式：执行指定任务后退出')
    parser.add_argument('--telemetry-out', default=None, help='遥测数据输出路径（JSON）')
    args = parser.parse_args()
    
    agent = MemoryAgent(TOOLS)
    
    print(f"[my_agent]: workspace={CONFIG.work_space}, model={CONFIG.main_model.model}")
    
    if not args.task:
        # 交互模式
        agent.run()
        return
    
    # 单次任务模式
    print(f"\n📋 执行任务: {args.task}\n")
    
    # 这里简化处理，实际应该调用 agent.run_task()
    agent.messages.append({'role': 'user', 'content': args.task})
    reply = agent.chat(args.task)
    
    print(f"\n✅ 任务完成")
    print(f"回复: {reply[:200]}...")
    
    # 保存遥测数据
    if args.telemetry_out:
        telemetry = {
            'task': args.task,
            'model': CONFIG.main_model.model,
            'reply_length': len(reply),
            'messages_count': len(agent.messages)
        }
        Path(args.telemetry_out).write_text(
            json.dumps(telemetry, indent=2, ensure_ascii=False),
            encoding='utf-8'
        )
        print(f"📊 遥测数据已保存到: {args.telemetry_out}")


if __name__ == '__main__':
    main()