"""Types 层 - 核心数据形态

六层护盾架构的根层。
定义机器可读的 Schema (Pydantic)，是系统所有数据的"绝对真理"。

依赖方向：无（根）——不依赖任何其他层。
被依赖方：Config、Repo、Service、Runtime。
"""

from .account import (
    Account,
    AccountWithHash,
    ChangePasswordRequest,
    CreateAccountRequest,
    LoginRequest,
    LoginResponse,
    ResetPasswordRequest,
    UpdateStatusRequest,
)
from .claim import (
    ApplicantSummary,
    Claim,
    ClaimInfoInput,
    CreateClaimRequest,
    ResubmitClaimRequest,
)
from .claim_line import ClaimLine, ClaimLineCreate
from .enums import (
    AccountRole,
    AccountStatus,
    DecisionSummary,
    HitRuleSeverity,
    LineDecision,
    LineStatus,
    ModelResultType,
    NotificationStatus,
    PaymentStatus,
    ProcessStatus,
    ReviewBatchResult,
    ReviewPriority,
    RiskEvalStatus,
    RiskLevel,
    RuleTargetLevel,
)
from .notification import NotificationRecord
from .payment import PaymentInfo
from .review import ReviewBatch, ReviewEvidence, ReviewLineDecision, SubmitReviewRequest
from .risk import FocusLine, HitRule, LineRiskResult, ModelResult, RiskResult
from .risk_input import ClaimLineRiskInput, ClaimRiskInput
from .stats import DashboardSummary
from .submission import Submission, SubmissionHistoryItem, SubmissionSummary

__all__ = [
    # account
    "Account",
    "AccountWithHash",
    "LoginRequest",
    "LoginResponse",
    "CreateAccountRequest",
    "ChangePasswordRequest",
    "ResetPasswordRequest",
    "UpdateStatusRequest",
    # entities
    "Claim",
    "ApplicantSummary",
    "ClaimLine",
    "ClaimLineCreate",
    "ClaimInfoInput",
    "CreateClaimRequest",
    "ResubmitClaimRequest",
    "Submission",
    "SubmissionSummary",
    "SubmissionHistoryItem",
    "ReviewBatch",
    "ReviewLineDecision",
    "ReviewEvidence",
    "SubmitReviewRequest",
    "PaymentInfo",
    "NotificationRecord",
    # risk
    "RiskResult",
    "LineRiskResult",
    "HitRule",
    "FocusLine",
    "ModelResult",
    "ClaimRiskInput",
    "ClaimLineRiskInput",
    "DashboardSummary",
    # enums
    "ProcessStatus",
    "DecisionSummary",
    "PaymentStatus",
    "RiskLevel",
    "ReviewPriority",
    "LineDecision",
    "LineStatus",
    "ReviewBatchResult",
    "NotificationStatus",
    "HitRuleSeverity",
    "ModelResultType",
    "RuleTargetLevel",
    "RiskEvalStatus",
    "AccountRole",
    "AccountStatus",
]
