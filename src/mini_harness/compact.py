"""上下文压缩模块"""
import time
import json
from pathlib import Path
from openai import OpenAI
from mini_harness.config import CONFIG
from mini_harness.retry_request import retry_call


class CompactContent:
    """上下文压缩器"""
    
    def _get_cut_point(self, messages: list, recent_keep: int = 10) -> int:
        """计算切割点：保留最近的消息，压缩旧消息"""
        cut = len(messages) - recent_keep
        # 确保不会切到 tool 消息中间
        while cut > 1 and messages[cut].get('role') == 'tool':
            cut -= 1
        return max(1, cut)
    
    def _build_summary_prompt(self, old_messages: list) -> str:
        """构建摘要提示词"""
        hits = []
        for item in old_messages:
            role = item.get('role')
            if role == 'user':
                hits.append(f'[user]: {item.get("content")}')
            elif role == 'assistant':
                if item.get("content"):
                    hits.append(f'[assistant]: {item.get("content")}')
                if item.get("tool_calls"):
                    for tc in item.get("tool_calls"):
                        fun = tc['function']['name']
                        args = tc['function']['arguments']
                        hits.append(f'[tool call]: {fun}: {args[:200]}')
            elif role == 'tool':
                hits.append(f'[tool result]: {str(item.get("content"))[:200]}')
        
        hits_content = '\n'.join(hits)
        return f"""请总结以下对话历史，生成一份简洁的工作摘要，包含：
1. 用户的总体目标是什么？
2. 已经完成了哪些事项？
3. 做出了哪些决定？
4. 涉及哪些文件？
5. 当前进展到哪一步，下一步是什么？

{hits_content}
"""
    
    def _request_summary(self, client: OpenAI, prompt: str) -> str:
        """请求 AI 生成摘要"""
        response = client.chat.completions.create(
            model=CONFIG.main_model.model,
            messages=[
                {
                    'role': 'system',
                    'content': '你是一个摘要助手，负责总结对话历史。'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            max_tokens=1024,
            temperature=0.3,
            stream=False
        )
        return response.choices[0].message.content
    
    def compact(self, client: OpenAI, messages: list, session_path: Path = None) -> list:
        """压缩上下文
        
        Args:
            client: OpenAI 客户端
            messages: 消息列表
            session_path: 会话文件路径（用于保存被压缩的历史）
        
        Returns:
            压缩后的消息列表
        """
        cut = self._get_cut_point(messages, CONFIG.context.recent_keep)
        
        if cut <= 1:
            return messages
        
        old = messages[1:cut]  # 排除系统提示
        prompt = self._build_summary_prompt(old)
        
        start = time.time()
        print(f'[compact]: 正在压缩上下文...')
        
        try:
            summary = retry_call(
                lambda: self._request_summary(client, prompt),
                max_retry=CONFIG.retry.max_retry
            )
            
            # 保存被压缩的历史（可选）
            if session_path:
                try:
                    hist_file = session_path.with_name('history_backup.jsonl')
                    with open(hist_file, 'a', encoding='utf-8') as f:
                        f.write(json.dumps({
                            'timestamp': time.time(),
                            'removed': old
                        }, ensure_ascii=False) + '\n')
                except Exception as e:
                    print(f'[compact]: 历史备份失败: {e}')
            
            # 构造新消息列表
            new_messages = [
                messages[0],  # 系统提示
                {
                    'role': 'assistant',
                    'content': f'以下是之前对话的摘要：{summary}'
                },
                *messages[cut:]  # 保留最近的消息
            ]
            
        except Exception as e:
            print(f'[compact]: 压缩失败: {e}，跳过本次压缩')
            return messages
        
        elapsed = time.time() - start
        print(f'[compact]: 压缩完成 -- {elapsed:.1f}s')
        return new_messages


COMPACT = CompactContent()