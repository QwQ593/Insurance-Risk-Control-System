"""Repo 层 — 数据持久化

六层护盾架构第三层。
定义数据访问的抽象接口 (Protocol) 和 SQLAlchemy 具体实现。
禁止在此层之外直接导入 sqlalchemy 或底层数据库驱动。

依赖: Types, Config
"""

from .database import (
    SessionLocal,
    create_all,
    drop_all,
    get_session,
    seed_default_admin,
)
from .impl import (
    SQLAccountRepo,
    SQLClaimLineRepo,
    SQLClaimRepo,
    SQLDashboardRepo,
    SQLNotificationRepo,
    SQLPaymentRepo,
    SQLReviewRepo,
    SQLSubmissionRepo,
)
from .interfaces import (
    AccountRepo,
    ClaimLineRepo,
    ClaimRepo,
    DashboardRepo,
    NotificationRepo,
    PaymentRepo,
    ReviewRepo,
    SubmissionRepo,
)

__all__ = [
    # interfaces
    "AccountRepo",
    "ClaimRepo",
    "SubmissionRepo",
    "ClaimLineRepo",
    "ReviewRepo",
    "PaymentRepo",
    "NotificationRepo",
    "DashboardRepo",
    # implementations
    "SQLAccountRepo",
    "SQLClaimRepo",
    "SQLSubmissionRepo",
    "SQLClaimLineRepo",
    "SQLReviewRepo",
    "SQLPaymentRepo",
    "SQLNotificationRepo",
    "SQLDashboardRepo",
    # database
    "get_session",
    "SessionLocal",
    "create_all",
    "drop_all",
    "seed_default_admin",
]
