import os 
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


from .prompt import SystemPrompt

# 加载 .env 文件
load_dotenv()

@dataclass(frozen=True)
class MainModelConfig:
    model: str = 'deepseek-v4.1-flash'
    temperature: float = 0.5
    max_turns: int = 50
    max_tokens: int = 100000
    think: str = 'enable'

@dataclass(frozen=True)
class RetryConfig:
    max_retry: int = 3
    rate_retry: int = 5
    retry_base: float = 1.0
    rate_base: float = 2.0
    rate_cap: float = 60.0

@dataclass(frozen=True)
class HConfig:
    provider: str = 'xqd' 
    api_key: str = os.environ.get("API_KEY", "")
    base_url: str = os.environ.get("BASE_URL", "")
    reasoning_effort: str | None = None
    system_prompt: str = SystemPrompt
    work_space: Path = Path.cwd()
    main_model: MainModelConfig = MainModelConfig()
    
    # 重试设置
    retry: RetryConfig = RetryConfig()

    stream: bool = True

        

CONFIG = HConfig()

if not CONFIG.api_key:
    raise RuntimeError(f'[api error]: set {CONFIG.api_key_env} or API_KEY')

print(f"✅ 配置加载成功")
print(f"   模型: {CONFIG.main_model.model}")
print(f"   工作目录: {CONFIG.work_space}")
print(f"   流式输出: {CONFIG.stream}")