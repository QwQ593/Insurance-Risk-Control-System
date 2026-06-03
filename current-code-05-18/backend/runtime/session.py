"""Runtime 层 — Session 管理

单线程演示模式下的简易 session 存储。
使用 UUID 作为 token，内存字典存储。
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class Session:
    token: str
    account_id: str
    role: str
    display_name: str
    created_at: datetime = field(default_factory=datetime.now)


_session_store: dict[str, Session] = {}
SESSION_TTL = timedelta(days=365 * 100)


def create(account_id: str, role: str, display_name: str) -> str:
    """创建新 session，返回 token。"""
    token = uuid.uuid4().hex
    _session_store[token] = Session(
        token=token,
        account_id=account_id,
        role=role,
        display_name=display_name,
    )
    return token


def get(token: str) -> Session | None:
    """按 token 获取 session，过期返回 None。"""
    s = _session_store.get(token)
    if s is None:
        return None
    if datetime.now() - s.created_at > SESSION_TTL:
        del _session_store[token]
        return None
    return s


def destroy(token: str) -> None:
    """销毁 session。"""
    _session_store.pop(token, None)
