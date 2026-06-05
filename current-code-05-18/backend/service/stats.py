"""Service 层 — 看板统计"""

from datetime import datetime

from pydantic import BaseModel

from ..repo.impl.dashboard import compute_since
from ..repo.interfaces import (
    ClaimLineRepo,
    ClaimRepo,
    DashboardRepo,
    SubmissionRepo,
)
from ..types.enums import PaymentStatus, ProcessStatus
from ..types.stats import DashboardSummary


class _StatItem(BaseModel):
    """统计分布项——Service 层内部使用的毛细血管数据。"""

    code: str
    label: str
    count: int
    ratio: float = 0.0


def _build_distribution(counts: dict, total: int) -> list[_StatItem]:
    """将 {enum: count} 转为带占比的分布列表。"""
    items = [
        _StatItem(
            code=code.value if hasattr(code, "value") else code,
            label=code.value if hasattr(code, "value") else code,
            count=count,
            ratio=count / total if total > 0 else 0.0,
        )
        for code, count in counts.items()
    ]
    items.sort(key=lambda x: x.count, reverse=True)
    return items


def get_dashboard_summary(
    claim_repo: ClaimRepo,
    submission_repo: SubmissionRepo,
    dashboard_repo: DashboardRepo,
    period: str | None = None,
) -> DashboardSummary:
    """获取管理看板核心指标卡片。"""
    total = claim_repo.count_total()
    status_counts = claim_repo.count_by_status()

    pending_review = status_counts.get(ProcessStatus.PENDING_REVIEW, 0)
    completed = status_counts.get(ProcessStatus.COMPLETED, 0)
    terminated = status_counts.get(ProcessStatus.TERMINATED, 0)

    payment_counts = dashboard_repo.count_by_payment_status()
    paid = payment_counts.get(PaymentStatus.PAID, 0)
    payment_failed = payment_counts.get(PaymentStatus.PAYMENT_FAILED, 0)

    total_payment_attempted = paid + payment_failed

    return DashboardSummary(
        total_claims=total,
        pending_review_claims=pending_review,
        terminated_claims=terminated,
        high_risk_claims=dashboard_repo.count_high_risk_submissions(),
        first_reject_rate=terminated / total if total > 0 else 0.0,
        approval_rate=completed / total if total > 0 else 0.0,
        terminated_rate=terminated / total if total > 0 else 0.0,
        payment_success_rate=(
            paid / total_payment_attempted if total_payment_attempted > 0 else 0.0
        ),
        paid_claims=paid,
        payment_failed_claims=payment_failed,
    )


def get_distributions(
    claim_repo: ClaimRepo,
    submission_repo: SubmissionRepo,
    claim_line_repo: ClaimLineRepo,
    dashboard_repo: DashboardRepo,
) -> dict[str, list[_StatItem]]:
    """获取全部分布统计。"""
    total = claim_repo.count_total()
    line_counts = claim_line_repo.count_by_status()
    risk_counts = submission_repo.count_by_risk_level()

    return {
        "process_status": _build_distribution(claim_repo.count_by_status(), total),
        "line_status": _build_distribution(line_counts, sum(line_counts.values())),
        "risk_level": _build_distribution(risk_counts, sum(risk_counts.values())),
        "payment_status": _build_distribution(
            dashboard_repo.count_by_payment_status(), total
        ),
    }
