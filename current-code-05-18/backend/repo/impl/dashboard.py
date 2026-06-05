"""Repo 实现 — 看板统计聚合查询（SQLAlchemy）"""

from datetime import datetime, timedelta
from typing import cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...types.enums import PaymentStatus, ProcessStatus, RiskLevel
from .. import models as m


def _time_filter(stmt, since: datetime | None):
    """给查询添加 created_at >= since 的条件。"""
    if since is not None:
        stmt = stmt.where(m.ClaimModel.created_at >= since)
    return stmt


def compute_since(period: str | None) -> datetime | None:
    """将前端传入的时间范围标识转为 datetime 下界。"""
    if period == "today":
        now = datetime.now()
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "week":
        now = datetime.now()
        return (now - timedelta(days=now.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
    if period == "month":
        now = datetime.now()
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    # "all" 或 None → 不过滤
    return None


class SQLDashboardRepo:
    def __init__(self, session: Session, since: datetime | None = None) -> None:
        super().__init__()
        self._s = session
        self._since = since

    def count_by_payment_status(self) -> dict[PaymentStatus, int]:
        stmt = select(m.ClaimModel.payment_status, func.count()).group_by(
            m.ClaimModel.payment_status
        )
        stmt = _time_filter(stmt, self._since)
        rows = self._s.execute(stmt).all()
        return {cast(PaymentStatus, row[0]): row[1] for row in rows}

    def count_pending_resubmission(self) -> int:
        stmt = select(func.count()).where(
            m.ClaimModel.process_status == ProcessStatus.PENDING_RESUBMISSION.value
        )
        stmt = _time_filter(stmt, self._since)
        return self._s.execute(stmt).scalar_one()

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
        stmt = select(func.count()).where(subq.isnot(None))
        stmt = _time_filter(stmt, self._since)
        return self._s.execute(stmt).scalar_one()

    # ------------------------------------------------------------------
    # 理赔率趋势
    # ------------------------------------------------------------------

    def claim_rate_trend(self, days: int = 7) -> list[dict]:
        """按天统计近 N 天的理赔率趋势数据。

        返回 [{"date": "06-01", "total": 10, "completed": 6, "paid_amount": 50000.0}, ...]
        """
        now = datetime.now()
        results: list[dict] = []
        for i in range(days - 1, -1, -1):
            day = (now - timedelta(days=i)).date()
            day_start = datetime.combine(day, datetime.min.time())
            day_end = datetime.combine(day + timedelta(days=1), datetime.min.time())

            # 当天新建案件数
            total_stmt = select(func.count()).where(
                m.ClaimModel.created_at >= day_start,
                m.ClaimModel.created_at < day_end,
            )
            total = self._s.execute(total_stmt).scalar_one()

            # 当天已完成案件数
            completed_stmt = select(func.count()).where(
                m.ClaimModel.created_at >= day_start,
                m.ClaimModel.created_at < day_end,
                m.ClaimModel.process_status == ProcessStatus.COMPLETED.value,
            )
            completed = self._s.execute(completed_stmt).scalar_one()

            # 当天已支付金额
            paid_stmt = select(func.coalesce(func.sum(m.PaymentModel.payment_amount), 0)).where(
                m.PaymentModel.processed_at.isnot(None),
            )
            # PaymentModel.processed_at 是 String 类型，需要按日期过滤
            paid_stmt = paid_stmt.where(
                m.PaymentModel.processed_at >= day_start.isoformat(),
                m.PaymentModel.processed_at < day_end.isoformat(),
            )
            paid_amount = float(self._s.execute(paid_stmt).scalar_one())

            results.append({
                "date": day.strftime("%m-%d"),
                "total": total,
                "completed": completed,
                "paid_amount": paid_amount,
                "claim_rate": round(completed / total * 100, 1) if total > 0 else 0.0,
            })
        return results

    # ------------------------------------------------------------------
    # 规则命中 Top 5
    # ------------------------------------------------------------------

    def rule_hit_top5(self) -> list[dict]:
        """统计命中次数最多的前 5 条规则。

        从 SubmissionModel.risk_result JSON 中提取 hit_rules，
        在 Python 侧聚合统计。
        """
        from collections import Counter

        stmt = select(m.SubmissionModel.risk_result).where(
            m.SubmissionModel.risk_result.isnot(None)
        )
        if self._since is not None:
            stmt = stmt.where(m.SubmissionModel.created_at >= self._since)

        rows = self._s.execute(stmt).scalars().all()

        counter: Counter[str] = Counter()
        rule_names: dict[str, str] = {}
        rule_severities: dict[str, str] = {}

        for risk_json in rows:
            if not risk_json or not isinstance(risk_json, dict):
                continue
            hit_rules = risk_json.get("hit_rules", [])
            for hr in hit_rules:
                code = hr.get("rule_code", "")
                if code:
                    counter[code] += 1
                    rule_names[code] = hr.get("rule_name", code)
                    sev = hr.get("severity", "")
                    if sev:
                        rule_severities[code] = sev

        top5 = counter.most_common(5)
        return [
            {
                "rule_code": code,
                "rule_name": rule_names.get(code, code),
                "hit_count": count,
                "severity": rule_severities.get(code, "提示"),
            }
            for code, count in top5
        ]

    # ------------------------------------------------------------------
    # 风险预警信号
    # ------------------------------------------------------------------

    def risk_alerts(self, limit: int = 5) -> list[dict]:
        """获取最近的风险预警信号。

        从高风险提交中提取最新 N 条，返回案件编号、触发规则、时间等。
        """
        stmt = (
            select(
                m.ClaimModel.id,
                m.ClaimModel.claim_no,
                m.SubmissionModel.created_at,
                m.SubmissionModel.risk_result,
                m.SubmissionModel.overall_level,
            )
            .join(m.SubmissionModel, m.SubmissionModel.claim_id == m.ClaimModel.id)
            .where(m.SubmissionModel.overall_level == RiskLevel.HIGH.value)
            .order_by(m.SubmissionModel.created_at.desc())
            .limit(limit * 3)  # 多取一些，因为可能有些 risk_result 为空
        )
        if self._since is not None:
            stmt = stmt.where(m.ClaimModel.created_at >= self._since)

        rows = self._s.execute(stmt).all()

        alerts: list[dict] = []
        for row in rows:
            claim_id, claim_no, created_at, risk_result, overall_level = row
            if not risk_result or not isinstance(risk_result, dict):
                continue

            hit_rules = risk_result.get("hit_rules", [])
            top_rule = hit_rules[0] if hit_rules else None

            severity = "高风险"
            if top_rule:
                sev = top_rule.get("severity", "")
                if sev in ("高风险", "关注", "提示"):
                    severity = sev

            alerts.append({
                "claim_id": claim_id,
                "claim_no": claim_no,
                "alert_time": created_at.isoformat() if created_at else "",
                "severity": severity,
                "rule_name": top_rule.get("rule_name", "未知规则") if top_rule else "未知规则",
                "rule_code": top_rule.get("rule_code", "") if top_rule else "",
                "overall_level": overall_level or "",
            })
            if len(alerts) >= limit:
                break

        return alerts
