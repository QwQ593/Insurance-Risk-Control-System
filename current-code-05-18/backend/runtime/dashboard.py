"""Runtime 层 — 看板路由

GET /api/dashboard/summary
GET /api/dashboard/process-status-distribution
GET /api/dashboard/line-status-distribution
GET /api/dashboard/risk-level-distribution
GET /api/dashboard/payment-status-distribution
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..repo.impl import (
    SQLClaimLineRepo,
    SQLClaimRepo,
    SQLDashboardRepo,
    SQLSubmissionRepo,
)
from ..service.stats import get_dashboard_summary, get_distributions
from .deps import get_current_user, get_db
from .response import ok

router = APIRouter(prefix="/api/dashboard", tags=["看板"])


def _serialize_items(dist: dict) -> dict[str, list]:
    """将 dict 中的 _StatItem 列表转为可 JSON 序列化的字典列表。"""
    return {
        key: [item.model_dump() for item in items]
        for key, items in dist.items()
    }


@router.get("/summary")
def route_summary(
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    summary = get_dashboard_summary(
        claim_repo=SQLClaimRepo(db),
        submission_repo=SQLSubmissionRepo(db),
        dashboard_repo=SQLDashboardRepo(db),
    )
    return ok(summary.model_dump())


@router.get("/process-status-distribution")
def route_process_status(
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db),
        dashboard_repo=SQLDashboardRepo(db),
    ))
    return ok({"items": dist["process_status"]})


@router.get("/line-status-distribution")
def route_line_status(
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db),
        dashboard_repo=SQLDashboardRepo(db),
    ))
    return ok({"items": dist["line_status"]})


@router.get("/risk-level-distribution")
def route_risk_level(
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db),
        dashboard_repo=SQLDashboardRepo(db),
    ))
    return ok({"items": dist["risk_level"]})


@router.get("/payment-status-distribution")
def route_payment_status(
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db),
        dashboard_repo=SQLDashboardRepo(db),
    ))
    return ok({"items": dist["payment_status"]})
