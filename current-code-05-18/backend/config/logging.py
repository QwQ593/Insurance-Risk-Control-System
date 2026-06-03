"""Config 层 — 日志与异常捕获基础设施

提供分层 logger 工厂和全局异常持久化 (JSONL)，为 e2e 调试提供追踪能力。
各层通过 get_logger(__name__) 获取专属 logger，自动继承层级命名约定。

依赖: settings
"""

import json
import logging
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from .settings import settings

_loggers: dict[str, logging.Logger] = {}
_file_handler: logging.FileHandler | None = None

_FORMAT = logging.Formatter(
    "[%(asctime)s] %(levelname)-5s %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def _ensure_file_handler() -> logging.FileHandler:
    """获取全局共享的文件 handler，确保目录存在且只创建一次。"""
    global _file_handler
    if _file_handler is not None:
        return _file_handler
    log_dir = Path(settings.app_data_dir, "logger")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "app.log"
    _file_handler = logging.FileHandler(str(log_path), encoding="utf-8")
    _file_handler.setFormatter(_FORMAT)
    _file_handler.setLevel(logging.DEBUG)  # 文件始终记录 DEBUG，stderr 按配置
    return _file_handler


def get_logger(name: str) -> logging.Logger:
    """获取按层命名的 logger，确保只配置一次。

    每个 logger 同时输出到 stderr 和 app_data/logger/app.log 文件。
    stderr 级别由 settings.log_level 控制，文件始终记录 DEBUG。
    """
    if name in _loggers:
        return _loggers[name]

    logger = logging.getLogger(name)
    logger.setLevel(settings.log_level.upper())
    logger.propagate = False

    if not logger.handlers:
        sh = logging.StreamHandler(sys.stderr)
        sh.setFormatter(_FORMAT)
        logger.addHandler(sh)
        logger.addHandler(_ensure_file_handler())

    _loggers[name] = logger
    return logger


def persist_exception(exc: BaseException, context: str = "") -> None:
    """将未预期的异常持久化到 JSONL 文件，用于 e2e 调试追踪。

    文件格式: 每行一条 JSON 记录 {timestamp, type, message, traceback, context}
    """
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "type": type(exc).__name__,
        "message": str(exc),
        "traceback": traceback.format_exc(),
        "context": context,
    }
    try:
        path = settings.exception_log_path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        # 最后的止血日志：写文件失败时输出到 stderr
        print(f"[EXCEPTION_PERSIST_FAILED] {record}", file=sys.stderr)
