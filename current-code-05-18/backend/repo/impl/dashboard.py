"""Repo 实现 — 看板统计聚合查询（SQLAlchemy）"""

from typing import cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...types.enums import PaymentStatus, ProcessStatus, RiskLevel
from .. import models as m


class SQLDashboardRepo:
    def __init__(self, session: Session) -> None:
        super().__init__()
        self._s = session

    def count_by_payment_status(self) -> dict[PaymentStatus, int]:
        rows = self._s.execute(
            select(m.ClaimModel.payment_status, func.count()).group_by(
                m.ClaimModel.payment_status
            )
        ).all()
        return {cast(PaymentStatus, row[0]): row[1] for row in rows}

    def count_pending_resubmission(self) -> int:
        return self._s.execute(
            select(func.count()).where(
                m.ClaimModel.process_status == ProcessStatus.PENDING_RESUBMISSION.value
            )
        ).scalar_one()

    def count_high_risk_submissions(self) -> int:
        subq = (
            select(func.max(m.SubmissionModel.submission_no).label("max_no"))
            .where(
                m.SubmissionModel.overall_level == RiskLevel.HIGH.value,
                m.SubmissionModel.claim_id == m.ClaimModel.id,
            )
            .group_by(m.SubmissionModel.claim_id)
            .correlate(m.ClaimModel)
            .scalar_subquery()
        )
        return self._s.execute(
            select(func.count()).where(subq.isnot(None))
        ).scalar_one()
