"""Repo 层 — 集成测试基础设施

为所有 repo 测试提供 SQLite 内存数据库的 fixture。
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.repo.models import Base


@pytest.fixture(scope="function")
def session() -> Session:
    """每个测试函数获得一个独立的 SQLite 内存数据库会话。"""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    s = SessionLocal()
    try:
        yield s
    finally:
        s.rollback()
        s.close()
        Base.metadata.drop_all(bind=engine)
