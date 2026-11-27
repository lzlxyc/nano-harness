"""工具定义结构"""
from dataclasses import dataclass
from typing import Callable
from pydantic import BaseModel


@dataclass(frozen=True)
class ToolBase:
    """工具定义"""
    name: str                        # 工具名
    description: str                 # 工具描述
    parameters: type[BaseModel]      # 参数结构（Pydantic 模型类）
    function: Callable               # 实际执行的函数
    risky: bool = False              # 是否为危险操作

    def to_api_format(self) -> dict:
        """转换为 OpenAI API 格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters.model_json_schema()
            }
        }


