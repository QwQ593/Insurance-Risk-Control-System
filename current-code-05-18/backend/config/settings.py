"""Config 层 — 全局配置参数。

依赖: types（仅引用枚举无实际依赖）。
"""

from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    """全局配置——特性开关和常量的集中管理。

    当前使用 pydantic.BaseModel，不支持环境变量自动加载。
    后续如需环境变量覆盖可迁移至 pydantic-settings.BaseSettings。
    """

    max_appeal_count: int = 0
    """补件次数上限（已禁用）。达到此次数后再次全部拒付则案件终结。"""

    app_data_dir: str = "app_data"
    """运行时数据根目录，含 database / logger / exception 三个子目录。"""

    database_url: str = "sqlite:///app_data/database/riskcontrol.db"
    """数据库连接地址。SQLite 文件位于 app_data/database/。"""

    exception_log_path: str = "app_data/exception/exceptions.jsonl"
    """全局异常持久化文件路径（JSONL 格式）。"""

    secret_key: str = ""
    """应用密钥（预留，当前 session 使用 uuid token 不依赖密钥）。"""

    default_admin_username: str = "admin"
    """系统首次启动时自动创建的默认管理员用户名。"""

    default_admin_password: str = "admin123"
    """系统首次启动时自动创建的默认管理员密码。建议首次使用后修改。"""

    port: int = 12354
    """服务监听端口。"""

    host: str = "0.0.0.0"
    """服务监听地址。"""

    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    """允许跨域的来源列表。"""

    model_dir: str = "app_data/models"
    """风险模型文件目录。"""

    log_level: str = "INFO"
    """全局日志级别：DEBUG / INFO / WARNING / ERROR。"""


settings = Settings()


def ensure_data_dirs() -> None:
    """确保 app_data 子目录存在。首次启动时调用。"""
    for sub in ("database", "logger", "exception", "models"):
        Path(settings.app_data_dir, sub).mkdir(parents=True, exist_ok=True)
