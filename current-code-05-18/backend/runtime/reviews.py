"""Runtime 层 — 审核路由

GET  /api/reviews/pending
POST /api/reviews
GET  /api/claims/{claim_id}/reviews
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config.logging import get_logger
from ..repo.impl import (
    SQLClaimLineRepo,
    SQLClaimRepo,
    SQLNotificationRepo,
    SQLPaymentRepo,
    SQLReviewRepo,
    SQLSubmissionRepo,
)
from ..service.notification import send_notification
from ..service.payment import PaymentError, process_payment
from ..service.review import (
    ReviewError,
    find_pending_reviews,
    get_review_history,
    submit_review,
)
from ..types.enums import LineDecision, ReviewBatchResult
from ..types.review import ReviewLineDecision
from . import session as session_store
from .deps import get_current_user, get_db
from .response import error, ok

_log = get_logger(__name__)

router = APIRouter(tags=["审核"])


class LineReviewBody(BaseModel):
    line_id: str
    line_decision: str
    reject_reason: str | None = None
    evidence_note: str | None = None


class SubmitReviewBody(BaseModel):
    claim_id: str
    submission_id: str
    line_reviews: list[LineReviewBody]
    review_note: str | None = None


@router.get("/api/reviews/pending")
def route_pending(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=1000),
    overall_level: str | None = Query(default=None),
    query: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    items, total = find_pending_reviews(
        claim_repo=SQLClaimRepo(db),
        page=page,
        page_size=page_size,
        overall_level=overall_level,
        query=query,
    )
    return ok(
        {
            "items": [item.model_dump(mode="json") for item in items],
            "page": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size,
            },
        }
    )


@router.post("/api/reviews", status_code=201)
def route_submit(
    body: SubmitReviewBody,
    user: session_store.Session = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    decisions = [
        ReviewLineDecision(
            line_id=d.line_id,
            line_decision=LineDecision(d.line_decision),
            reject_reason=d.reject_reason,
            evidence_note=d.evidence_note,
        )
        for d in body.line_reviews
    ]

    try:
        result = submit_review(
            claim_repo=SQLClaimRepo(db),
            submission_repo=SQLSubmissionRepo(db),
            claim_line_repo=SQLClaimLineRepo(db),
            review_repo=SQLReviewRepo(db),
            claim_id=body.claim_id,
            submission_id=body.submission_id,
            reviewer_id=user.account_id,
            decisions=decisions,
            review_note=body.review_note,
        )

        # Runtime 编排：审核通过后触发支付
        payment_warning = None
        if result.review_result in (
            ReviewBatchResult.ALL_APPROVED,
            ReviewBatchResult.PARTIALLY_APPROVED,
        ):
            try:
                process_payment(
                    claim_repo=SQLClaimRepo(db),
                    claim_line_repo=SQLClaimLineRepo(db),
                    payment_repo=SQLPaymentRepo(db),
                    claim_id=body.claim_id,
                    submission_id=body.submission_id,
                )
            except PaymentError as e:
                _log.warning("支付失败 claim_id=%s: %s", body.claim_id, e.message)
                payment_warning = e.message

        # Runtime 编排：发送审核通知
        claim = SQLClaimRepo(db).get(body.claim_id)
        if claim:
            send_notification(
                notification_repo=SQLNotificationRepo(db),
                claim=claim,
                event_type="审核完成",
                detail=f"结果：{result.review_result.value}",
            )

    except ReviewError as e:
        return error(409 if e.code == "NOT_LATEST_SUBMISSION" else 422, e.message)

    response_data = result.model_dump(mode="json")
    if payment_warning:
        response_data["payment_warning"] = payment_warning
    return ok(response_data, message="审核已提交")


@router.get("/api/claims/{claim_id}/reviews")
def route_history(
    claim_id: str,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    reviews = get_review_history(
        review_repo=SQLReviewRepo(db),
        claim_id=claim_id,
    )
    return ok(
        {
            "items": [r.model_dump(mode="json") for r in reviews],
        }
    )
