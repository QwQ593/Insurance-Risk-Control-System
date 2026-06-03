"""Runtime 层 — 依赖注入

提供 FastAPI dependency：数据库会话、当前登录用户、管理员校验。
"""

from collections.abc import Generator

from fastapi import Cookie, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from ..repo.database import SessionLocal
from . import session as session_store


def get_db() -> Generator[Session, None, None]:
    """获取数据库会话，请求结束后自动提交或回滚。"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_current_user(
    session_token: str | None = Cookie(default=None),
    authorization: str | None = Header(default=None),
) -> session_store.Session:
    """从 cookie 或 Authorization header 提取 session，校验有效性，返回当前用户信息。"""
    token = session_token
    if token is None and authorization:
        if authorization.startswith("Bearer "):
            token = authorization[7:]
    if token is None:
        raise HTTPException(status_code=401, detail="未登录")
    s = session_store.get(token)
    if s is None:
        raise HTTPException(status_code=401, detail="登录已过期")
    return s


def get_admin(
    current_user: session_store.Session = Depends(get_current_user),
) -> session_store.Session:
    """校验当前用户为管理员。"""
    if current_user.role != "manager":
        raise HTTPException(status_code=403, detail="无管理员权限")
    return current_user
