"""Config 层 — 环境配置与常量

六层护盾架构第二层。
提供系统运行的配置参数，依赖 Types 层的枚举定义。
"""

from .logging import get_logger, persist_exception
from .settings import Settings, ensure_data_dirs, settings
from .utils import generate_id

__all__ = [
    "Settings",
    "settings",
    "generate_id",
    "get_logger",
    "persist_exception",
    "ensure_data_dirs",
]
