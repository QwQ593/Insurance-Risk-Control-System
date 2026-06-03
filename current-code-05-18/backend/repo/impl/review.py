"""Repo 实现 — 审核数据访问（SQLAlchemy）"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ...types.review import ReviewBatch, ReviewLineDecision
from .. import models as m
from ._convert import review_batch_from_row, review_line_decision_from_row


class SQLReviewRepo:
    def __init__(self, session: Session) -> None:
        super().__init__()
        self._s = session

    def find_by_claim(self, claim_id: str) -> list[ReviewBatch]:
        rows = (
            self._s.execute(
                select(m.ReviewBatchModel)
                .where(m.ReviewBatchModel.claim_id == claim_id)
                .order_by(m.ReviewBatchModel.review_time.desc())
            )
            .scalars()
            .all()
        )

        result: list[ReviewBatch] = []
        for row in rows:
            batch = review_batch_from_row(row)
            decisions = (
                self._s.execute(
                    select(m.ReviewLineDecisionModel).where(
                        m.ReviewLineDecisionModel.review_id == row.id
                    )
                )
                .scalars()
                .all()
            )
            batch.line_reviews = [review_line_decision_from_row(d) for d in decisions]
            result.append(batch)
        return result

    def save(
        self, review: ReviewBatch, decisions: list[ReviewLineDecision]
    ) -> ReviewBatch:
        batch_row = m.ReviewBatchModel(
            id=review.review_id,
            claim_id=review.claim_id,
            submission_id=review.submission_id,
            reviewer_id=review.reviewer_id,
            review_result=review.review_result.value,
            review_reason=review.review_reason,
            review_time=review.review_time,
            evidence=review.evidence.model_dump() if review.evidence else None,
        )
        self._s.add(batch_row)

        for i, d in enumerate(decisions):
            dec_row = m.ReviewLineDecisionModel(
                id=f"{review.review_id}_{i}",
                review_id=review.review_id,
                claim_line_id=d.line_id,
                line_decision=d.line_decision.value,
                reject_reason=d.reject_reason,
                evidence_note=d.evidence_note,
            )
            self._s.add(dec_row)

        self._s.flush()
        return review_batch_from_row(batch_row)
