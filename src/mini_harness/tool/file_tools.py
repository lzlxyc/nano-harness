from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict

from .base import ToolBase


class ReadFileInput(BaseModel):
    """read file 工具的参数模型"""
    model_config = ConfigDict(extra="forbid")
    file_path: str = Field(..., description="要读取的文件路径")


def read_file(inp: ReadFileInput) -> str:
    """读取文件内容"""
    path = Path(inp.file_path)

    if not path.exists():
        return f"[错误] 文件不存在: {inp.file_path}"

    if not path.is_file():
        return f"[错误] 不是文件: {inp.file_path}"

    try:
        content = path.read_text(encoding="utf-8")
        lines = content.count("\n") + 1 
        chars = len(content)
        return f"[成功] 读取了 {lines} 行，{chars} 字符\n\n{content}"
    except UnicodeDecodeError:
        return f"[错误] 文件不是 UTF-8 编码: {inp.file_path}"
    except Exception as e:
        return f"[错误] 读取失败: {e}"


TOOLS = [
    ToolBase(
        name="read_file",
        description="读取指定文件的内容。返回文件的完整文本内容。",
        parameters=ReadFileInput,
        function=read_file,
        risky=False
    )
]        
