"""Runtime 层 — 看板路由

GET /api/dashboard/summary
GET /api/dashboard/process-status-distribution
GET /api/dashboard/line-status-distribution
GET /api/dashboard/risk-level-distribution
GET /api/dashboard/payment-status-distribution
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..repo.impl import (
    SQLClaimLineRepo,
    SQLClaimRepo,
    SQLDashboardRepo,
    SQLSubmissionRepo,
)
from ..repo.impl.dashboard import compute_since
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
    period: str | None = Query(default=None, description="时间范围: today/week/month/all"),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    since = compute_since(period)
    summary = get_dashboard_summary(
        claim_repo=SQLClaimRepo(db, since=since),
        submission_repo=SQLSubmissionRepo(db, since=since),
        dashboard_repo=SQLDashboardRepo(db, since=since),
        period=period,
    )
    return ok(summary.model_dump())


@router.get("/process-status-distribution")
def route_process_status(
    period: str | None = Query(default=None, description="时间范围: today/week/month/all"),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    since = compute_since(period)
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db, since=since),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db, since=since),
        dashboard_repo=SQLDashboardRepo(db, since=since),
    ))
    return ok({"items": dist["process_status"]})


@router.get("/line-status-distribution")
def route_line_status(
    period: str | None = Query(default=None, description="时间范围: today/week/month/all"),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    since = compute_since(period)
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db, since=since),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db, since=since),
        dashboard_repo=SQLDashboardRepo(db, since=since),
    ))
    return ok({"items": dist["line_status"]})


@router.get("/risk-level-distribution")
def route_risk_level(
    period: str | None = Query(default=None, description="时间范围: today/week/month/all"),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    since = compute_since(period)
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db, since=since),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db, since=since),
        dashboard_repo=SQLDashboardRepo(db, since=since),
    ))
    return ok({"items": dist["risk_level"]})


@router.get("/payment-status-distribution")
def route_payment_status(
    period: str | None = Query(default=None, description="时间范围: today/week/month/all"),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    since = compute_since(period)
    dist = _serialize_items(get_distributions(
        claim_repo=SQLClaimRepo(db, since=since),
        claim_line_repo=SQLClaimLineRepo(db),
        submission_repo=SQLSubmissionRepo(db, since=since),
        dashboard_repo=SQLDashboardRepo(db, since=since),
    ))
    return ok({"items": dist["payment_status"]})


@router.get("/claim-rate-trend")
def route_claim_rate_trend(
    days: int = Query(default=7, ge=1, le=30, description="统计天数"),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    repo = SQLDashboardRepo(db)
    return ok({"items": repo.claim_rate_trend(days)})


@router.get("/rule-hit-top5")
def route_rule_hit_top5(
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    repo = SQLDashboardRepo(db)
    return ok({"items": repo.rule_hit_top5()})


@router.get("/risk-alerts")
def route_risk_alerts(
    limit: int = Query(default=5, ge=1, le=20, description="返回条数"),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    repo = SQLDashboardRepo(db)
    return ok({"items": repo.risk_alerts(limit)})
