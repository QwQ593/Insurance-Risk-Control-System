"""集成测试 — 共享 fixture

提供带完整表结构的 SQLite 内存数据库 + 预置默认管理员。
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.repo.models import Base


@pytest.fixture(scope="function")
def session() -> Session:
    """每个测试函数获得独立的 SQLite 内存数据库（含完整表结构）。"""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    s = sessionmaker(bind=engine)()
    try:
        yield s
    finally:
        s.rollback()
        s.close()
        Base.metadata.drop_all(bind=engine)
