"""Repo 层 — 数据访问抽象接口

使用 typing.Protocol 定义，Service 层仅依赖这些接口签名，
与具体数据库实现解耦。
"""

from typing import Protocol

from ..types.account import Account, AccountWithHash
from ..types.claim import Claim
from ..types.claim_line import ClaimLine
from ..types.enums import (
    AccountRole,
    AccountStatus,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
    RiskLevel,
)
from ..types.notification import NotificationRecord
from ..types.payment import PaymentInfo
from ..types.review import ReviewBatch, ReviewLineDecision
from ..types.submission import Submission


class AccountRepo(Protocol):
    """账户数据访问接口。"""

    def get(self, account_id: str) -> Account | None:
        """按主键获取账户（不含密码哈希）。"""
        ...

    def find_by_username(self, username: str) -> AccountWithHash | None:
        """按用户名查询完整记录（含密码哈希），用于登录校验。"""
        ...

    def find(
        self,
        *,
        role: AccountRole | None = None,
        status: AccountStatus | None = None,
        query: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Account], int]:
        """分页查询账户列表，支持按角色/状态过滤和关键词搜索。"""
        ...

    def save(self, account: AccountWithHash) -> Account:
        """保存或更新账户。"""
        ...

    def delete(self, account_id: str) -> None:
        """删除账户，同时将外键引用置空。"""
        ...

    def update_password_hash(self, account_id: str, password_hash: str) -> None:
        """更新密码哈希。"""
        ...

    def update_status(self, account_id: str, status: AccountStatus) -> None:
        """切换账户启用/禁用状态。"""
        ...

    def count_by_role(self, role: AccountRole) -> int:
        """按角色统计账户数量（用于确保管理员唯一）。"""
        ...


class ClaimRepo(Protocol):
    """案件数据访问接口。"""

    def get(self, claim_id: str) -> Claim | None:
        """按主键获取案件。"""
        ...

    def find(
        self,
        *,
        process_status: ProcessStatus | None = None,
        overall_level: RiskLevel | None = None,
        payment_status: PaymentStatus | None = None,
        query: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Claim], int]:
        """分页查询案件列表，支持按状态/风险/支付过滤和关键词模糊搜索。"""
        ...

    def find_by_process_status(self, status: ProcessStatus) -> list[Claim]:
        """按流程状态查询案件（用于审核列表等场景）。"""
        ...

    def save(self, claim: Claim) -> Claim:
        """保存或更新案件。"""
        ...

    def count_by_status(self) -> dict[ProcessStatus, int]:
        """按流程状态统计案件数量。"""
        ...

    def count_total(self) -> int:
        """案件总数。"""
        ...


class SubmissionRepo(Protocol):
    """提交版本数据访问接口。"""

    def get(self, submission_id: str) -> Submission | None:
        """按主键获取提交版本。"""
        ...

    def get_latest_by_claim(self, claim_id: str) -> Submission | None:
        """获取指定案件的最新提交版本。"""
        ...

    def find_by_claim(self, claim_id: str) -> list[Submission]:
        """获取指定案件的全部提交版本（按时间升序）。"""
        ...

    def save(self, submission: Submission) -> Submission:
        """保存提交版本（含内嵌的明细和风险结果）。"""
        ...

    def count_by_risk_level(self) -> dict[RiskLevel, int]:
        """按综合风险等级统计最新提交数量。"""
        ...


class ClaimLineRepo(Protocol):
    """费用明细数据访问接口。"""

    def find_by_submission(self, submission_id: str) -> list[ClaimLine]:
        """获取指定提交版本下的全部明细。"""
        ...

    def save_batch(self, lines: list[ClaimLine]) -> list[ClaimLine]:
        """批量保存明细。"""
        ...

    def update_status(self, line_id: str, status: LineStatus) -> ClaimLine:
        """更新单条明细的裁决状态（审核后回写）。"""
        ...

    def count_by_status(self) -> dict[LineStatus, int]:
        """按明细状态统计数量。"""
        ...


class ReviewRepo(Protocol):
    """审核数据访问接口。"""

    def find_by_claim(self, claim_id: str) -> list[ReviewBatch]:
        """获取指定案件的全部审核记录（按时间倒序）。"""
        ...

    def save(
        self, review: ReviewBatch, decisions: list[ReviewLineDecision]
    ) -> ReviewBatch:
        """保存审核批次及其明细裁决结果。"""
        ...


class PaymentRepo(Protocol):
    """支付数据访问接口。"""

    def get_by_claim(self, claim_id: str) -> PaymentInfo | None:
        """获取指定案件的支付结果。"""
        ...

    def save(self, payment: PaymentInfo) -> PaymentInfo:
        """保存支付结果。"""
        ...


class NotificationRepo(Protocol):
    """通知数据访问接口。"""

    def find_by_claim(self, claim_id: str) -> list[NotificationRecord]:
        """获取指定案件的通知记录（按时间倒序）。"""
        ...

    def save(self, notification: NotificationRecord) -> NotificationRecord:
        """保存通知记录。"""
        ...


class DashboardRepo(Protocol):
    """看板统计所需的聚合查询接口。"""

    def count_by_payment_status(self) -> dict[PaymentStatus, int]:
        """按支付状态统计案件数量。"""
        ...

    def count_pending_resubmission(self) -> int:
        """待补件案件数。"""
        ...

    def count_high_risk_submissions(self) -> int:
        """最新提交为高风险的案件数。"""
        ...
