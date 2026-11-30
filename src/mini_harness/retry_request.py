import time
import random
from typing import Callable
from httpx import RemoteProtocolError
from openai import APIConnectionError, InternalServerError, RateLimitError


def retry_call(
    func: Callable,              # 要执行的函数（无参或已绑定好参数的 callable）
    max_retry: int = 3,        # 普通错误（连接错误 / 5xx 等）的最大重试次数
    rate_retry: int = 5,         # 限流（RateLimitError）单独的重试次数上限
    retry_base: float = 1.0,     # 普通重试的指数退避基数（秒）
    rate_base: float = 2.0,      # 限流重试的指数退避基数（秒）
    rate_cap: float = 60.0,      # 限流退避单次等待的上限（秒），避免等待过长
) -> Callable:
    """带指数退避的重试函数
    Args:
        func: 要执行的函数
        max_retry: 普通错误的最大重试次数
        rate_retry: 限流错误的最大重试次数
        retry_base: 普通错误的基础等待时间（秒）
        rate_base: 限流错误的基础等待时间（秒）
        rate_cap: 限流错误的最大等待时间（秒）
    
    Returns:
        函数的返回值
    
    Raises:
        最后一次重试仍然失败时抛出异常
    """
    for attempt in range(max(max_retry, rate_retry)):
        try:
            return func()
        except (APIConnectionError, InternalServerError, RateLimitError, RemoteProtocolError) as e:
            limited = isinstance(e, RateLimitError)
            allow = rate_retry if limited else max_retry
            
            if attempt >= allow - 1:
                raise
            
            base = rate_base if limited else retry_base
            wait = base * (2 ** attempt) + random.uniform(0, 1)
            
            if limited:
                wait = min(wait, rate_cap)
            
            print(f'[retry]: {type(e).__name__}, waiting {wait:.1f}s ({attempt + 1}/{allow})')
            time.sleep(wait)
        except Exception as e:
            print(f'[retry]: {type(e).__name__}, {e}')
            raise
    
    raise ValueError(f'Invalid retry configuration: max_retry={max_retry}')