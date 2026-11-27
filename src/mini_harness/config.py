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
class HConfig:
    provider: str = 'xqd' 
    api_key: str = os.environ.get("API_KEY", "")
    base_url: str = os.environ.get("BASE_URL", "")
    reasoning_effort: str | None = None
    system_prompt: str = SystemPrompt
    work_space: Path = Path.cwd()
    main_model: MainModelConfig = MainModelConfig()
        

CONFIG = HConfig()

if not CONFIG.api_key:
    raise RuntimeError(f'[api error]: set {CONFIG.api_key_env} or API_KEY')

print(f"✅ 配置加载成功")
print(f"   模型: {CONFIG.main_model.model}")
print(f"   工作目录: {CONFIG.work_space}")