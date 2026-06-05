"""Repo 层 — 数据库引擎与会话工厂

使用 SQLAlchemy 2.0 同步引擎。
数据库 URL 来自 Config 层的 settings.database_url。
SQLite 文件统一存放在项目根目录下的 data/ 目录。

依赖: Config
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from ..config.settings import settings
from .password import hash_password

_engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False}
    if "sqlite" in settings.database_url
    else {},
)

SessionLocal = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


def get_session() -> Session:
    """获取一个新的数据库会话。

    调用方负责在操作完成后关闭会话（通常通过 context manager 或 finally 块）。
    """
    return SessionLocal()


def create_all() -> None:
    """根据 ORM 模型创建所有数据库表（仅用于开发/测试初始化）。

    对于已存在的表，自动添加 ORM 中定义但数据库中缺失的列（仅限 SQLite）。
    """
    from . import models  # noqa: F401

    models.Base.metadata.create_all(bind=_engine)
    _migrate_missing_columns(models)


def drop_all() -> None:
    """删除所有数据库表（仅用于测试清理）。"""
    from . import models  # noqa: F401

    models.Base.metadata.drop_all(bind=_engine)


def seed_default_admin() -> None:
    """系统首次启动时自动创建默认管理员账户。

    如果 accounts 表中尚不存在管理员账户，则使用 settings 中的
    default_admin_username / default_admin_password 创建一个。
    密码使用 bcrypt 哈希存储。
    """
    from . import models  # noqa: F401
    from sqlalchemy import select

    models.Base.metadata.create_all(bind=_engine)

    session = SessionLocal()
    try:
        existing = session.execute(
            select(models.AccountModel).where(models.AccountModel.role == "manager")
        ).scalar_one_or_none()

        if existing is None:
            password_hash = hash_password(settings.default_admin_password)
            session.add(
                models.AccountModel(
                    id="U_ADMIN",
                    username=settings.default_admin_username,
                    password_hash=password_hash,
                    display_name="系统管理员",
                    role="manager",
                    status="启用",
                )
            )
            session.commit()
    finally:
        session.close()


def _migrate_missing_columns(models) -> None:
    """自动为已存在的 SQLite 表添加 ORM 中定义但数据库中缺失的列。

    仅处理 nullable 或有默认值的列，避免破坏现有数据。
    """
    if "sqlite" not in settings.database_url:
        return

    inspector = __import__("sqlalchemy").inspect(_engine)
    session = SessionLocal()

    try:
        for table_cls in models.Base.__subclasses__():
            table_name = table_cls.__tablename__
            if not inspector.has_table(table_name):
                continue

            existing_cols = {
                col["name"] for col in inspector.get_columns(table_name)
            }

            for col in table_cls.__table__.columns:
                if col.name not in existing_cols:
                    col_type = str(col.type).upper()
                    default_clause = ""
                    has_callable_default = False
                    if col.default is not None:
                        arg = col.default.arg
                        if callable(arg):
                            # SQLite 不允许 ALTER ADD COLUMN 带 CURRENT_TIMESTAMP 等非常量默认
                            # 先不加默认值，后面回填
                            has_callable_default = True
                        else:
                            default_clause = f" DEFAULT {arg!r}"
                    elif col.nullable:
                        default_clause = " DEFAULT NULL"

                    session.execute(
                        __import__("sqlalchemy").text(
                            f"ALTER TABLE {table_name} ADD COLUMN {col.name} {col_type}{default_clause}"
                        )
                    )

                    # 对 callable default 列，回填现有行后再设默认值
                    if has_callable_default:
                        from datetime import datetime
                        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        session.execute(
                            __import__("sqlalchemy").text(
                                f"UPDATE {table_name} SET {col.name} = :now WHERE {col.name} IS NULL"
                            ),
                            {"now": now_str},
                        )
    finally:
        session.commit()
        session.close()
