"""Repo 实现 — 支付数据访问（SQLAlchemy）"""

from typing import cast

from sqlalchemy.orm import Session

from ...types.enums import PaymentStatus
from ...types.payment import PaymentInfo
from .. import models as m


class SQLPaymentRepo:
    def __init__(self, session: Session) -> None:
        super().__init__()
        self._s = session

    def get_by_claim(self, claim_id: str) -> PaymentInfo | None:
        row = self._s.get(m.PaymentModel, claim_id)
        if row is None:
            return None
        return PaymentInfo(
            claim_id=row.claim_id,
            payment_status=cast(PaymentStatus, row.payment_status),
            payment_amount=row.payment_amount,
            payment_reference=row.payment_reference,
            processed_at=row.processed_at,
            failure_reason=row.failure_reason,
        )

    def save(self, payment: PaymentInfo) -> PaymentInfo:
        row = m.PaymentModel(
            claim_id=payment.claim_id,
            payment_status=payment.payment_status.value,
            payment_amount=payment.payment_amount,
            payment_reference=payment.payment_reference,
            processed_at=payment.processed_at,
            failure_reason=payment.failure_reason,
        )
        merged = self._s.merge(row)
        self._s.flush()
        return PaymentInfo(
            claim_id=merged.claim_id,
            payment_status=cast(PaymentStatus, merged.payment_status),
            payment_amount=merged.payment_amount,
            payment_reference=merged.payment_reference,
            processed_at=merged.processed_at,
            failure_reason=merged.failure_reason,
        )
