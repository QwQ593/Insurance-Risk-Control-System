"""Repo 实现 — 案件 / 提交 / 明细数据访问（SQLAlchemy）"""

from typing import cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...types.claim import Claim
from ...types.claim_line import ClaimLine
from ...types.enums import LineStatus, PaymentStatus, ProcessStatus, RiskLevel
from ...types.submission import Submission
from .. import models as m
from ._convert import (
    claim_from_row,
    claim_line_from_row,
    line_risk_result_to_dict,
    risk_result_from_dict,
    risk_result_to_dict,
    submission_summary_from_row,
)


class SQLClaimRepo:
    def __init__(self, session: Session, since=None) -> None:
        super().__init__()
        self._s = session
        self._since = since  # datetime | None，用于看板时间筛选

    def _get_account_name_map(self, account_ids: set[str]) -> dict[str, str]:
        if not account_ids:
            return {}
        rows = self._s.execute(
            select(m.AccountModel.id, m.AccountModel.display_name).where(
                m.AccountModel.id.in_(account_ids)
            )
        ).all()
        return {row[0]: row[1] for row in rows}

    def get(self, claim_id: str) -> Claim | None:
        row = self._s.get(m.ClaimModel, claim_id)
        if not row:
            return None
        name_map = self._get_account_name_map(
            {row.created_by} if row.created_by else set()
        )
        return claim_from_row(row, account_name_map=name_map)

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
        stmt = select(m.ClaimModel)
        if process_status is not None:
            stmt = stmt.where(m.ClaimModel.process_status == process_status.value)
        if payment_status is not None:
            stmt = stmt.where(m.ClaimModel.payment_status == payment_status.value)
        if query:
            pattern = f"%{query}%"
            stmt = stmt.where(
                (m.ClaimModel.claim_no.like(pattern))
                | (m.ClaimModel.source_claim_no.like(pattern))
            )

        # 在 SQL 层面按最新提交的风险等级筛选，避免分页后内存过滤丢失数据
        if overall_level is not None:
            max_sub_sq = (
                select(
                    m.SubmissionModel.claim_id,
                    func.max(m.SubmissionModel.submission_no).label("max_no"),
                )
                .group_by(m.SubmissionModel.claim_id)
                .subquery()
            )
            latest_sub_sq = (
                select(m.SubmissionModel.id)
                .join(
                    max_sub_sq,
                    (m.SubmissionModel.claim_id == max_sub_sq.c.claim_id)
                    & (m.SubmissionModel.submission_no == max_sub_sq.c.max_no),
                )
                .where(m.SubmissionModel.overall_level == overall_level.value)
                .subquery()
            )
            stmt = stmt.where(
                m.ClaimModel.id.in_(
                    select(m.SubmissionModel.claim_id).where(
                        m.SubmissionModel.id.in_(select(latest_sub_sq.c.id))
                    )
                )
            )

        total = self._s.execute(
            select(func.count()).select_from(stmt.subquery())
        ).scalar_one()

        rows = (
            self._s.execute(stmt.offset((page - 1) * page_size).limit(page_size))
            .scalars()
            .all()
        )

        if not rows:
            return [], total

        claim_ids = [r.id for r in rows]
        creator_ids: set[str] = {r.created_by for r in rows if r.created_by}

        # 批量加载最新提交：一次 JOIN 查询替代 N 次单独 SELECT
        max_sub = (
            select(
                m.SubmissionModel.claim_id,
                func.max(m.SubmissionModel.submission_no).label("max_no"),
            )
            .where(m.SubmissionModel.claim_id.in_(claim_ids))
            .group_by(m.SubmissionModel.claim_id)
            .subquery()
        )
        latest_rows = (
            self._s.execute(
                select(m.SubmissionModel).join(
                    max_sub,
                    (m.SubmissionModel.claim_id == max_sub.c.claim_id)
                    & (m.SubmissionModel.submission_no == max_sub.c.max_no),
                )
            )
            .scalars()
            .all()
        )

        for r in latest_rows:
            if r.created_by:
                creator_ids.add(r.created_by)

        name_map = self._get_account_name_map(creator_ids)

        claims = [claim_from_row(r, account_name_map=name_map) for r in rows]

        latest_map = {
            row.claim_id: submission_summary_from_row(row, account_name_map=name_map, session=self._s)
            for row in latest_rows
        }

        for c in claims:
            latest_sub = latest_map.get(c.claim_id)
            if latest_sub:
                c.latest_submission = latest_sub

        return claims, total

    def find_by_process_status(self, status: ProcessStatus) -> list[Claim]:
        rows = (
            self._s.execute(
                select(m.ClaimModel).where(m.ClaimModel.process_status == status.value)
            )
            .scalars()
            .all()
        )
        creator_ids = {r.created_by for r in rows if r.created_by}
        name_map = self._get_account_name_map(creator_ids)
        return [claim_from_row(r, account_name_map=name_map) for r in rows]

    def save(self, claim: Claim) -> Claim:
        row = m.ClaimModel(
            id=claim.claim_id,
            claim_no=claim.claim_no,
            source_claim_no=claim.source_claim_no,
            applicant_id=claim.applicant.applicant_id or claim.applicant.applicant_name,
            created_by=claim.created_by,
            process_status=claim.process_status.value,
            decision_summary=claim.decision_summary.value,
            payment_status=claim.payment_status.value,
            appeal_count=claim.appeal_count,
        )

        existing = self._s.get(m.ApplicantModel, row.applicant_id)
        if not existing:
            self._s.merge(
                m.ApplicantModel(
                    id=claim.applicant.applicant_id or claim.applicant.applicant_name,
                    applicant_name=claim.applicant.applicant_name,
                    contact_phone=claim.applicant.contact_phone,
                    member_type=claim.applicant.member_type,
                )
            )

        merged = self._s.merge(row)
        self._s.flush()
        self._s.refresh(merged)
        name_map = self._get_account_name_map(
            {merged.created_by} if merged.created_by else set()
        )
        return claim_from_row(merged, account_name_map=name_map)

    def count_by_status(self) -> dict[ProcessStatus, int]:
        stmt = select(m.ClaimModel.process_status, func.count()).group_by(
            m.ClaimModel.process_status
        )
        if self._since is not None:
            stmt = stmt.where(m.ClaimModel.created_at >= self._since)
        rows = self._s.execute(stmt).all()
        return {cast(ProcessStatus, row[0]): row[1] for row in rows}

    def count_total(self) -> int:
        stmt = select(func.count()).select_from(m.ClaimModel)
        if self._since is not None:
            stmt = stmt.where(m.ClaimModel.created_at >= self._since)
        return self._s.execute(stmt).scalar_one()


class SQLSubmissionRepo:
    def __init__(self, session: Session, since=None) -> None:
        super().__init__()
        self._s = session
        self._since = since  # datetime | None，用于看板时间筛选

    def _get_account_name_map(self, account_ids: set[str]) -> dict[str, str]:
        if not account_ids:
            return {}
        rows = self._s.execute(
            select(m.AccountModel.id, m.AccountModel.display_name).where(
                m.AccountModel.id.in_(account_ids)
            )
        ).all()
        return {row[0]: row[1] for row in rows}

    def get(self, submission_id: str) -> Submission | None:
        row = self._s.get(m.SubmissionModel, submission_id)
        if not row:
            return None
        name_map = self._get_account_name_map(
            {row.created_by} if row.created_by else set()
        )
        return self._build_submission(row, account_name_map=name_map)

    def get_latest_by_claim(self, claim_id: str) -> Submission | None:
        row = self._s.execute(
            select(m.SubmissionModel)
            .where(m.SubmissionModel.claim_id == claim_id)
            .order_by(m.SubmissionModel.submission_no.desc())
            .limit(1)
        ).scalar_one_or_none()
        if not row:
            return None
        name_map = self._get_account_name_map(
            {row.created_by} if row.created_by else set()
        )
        return self._build_submission(row, account_name_map=name_map)

    def find_by_claim(self, claim_id: str) -> list[Submission]:
        rows = (
            self._s.execute(
                select(m.SubmissionModel)
                .where(m.SubmissionModel.claim_id == claim_id)
                .order_by(m.SubmissionModel.submission_no.asc())
            )
            .scalars()
            .all()
        )
        account_ids = {row.created_by for row in rows if row.created_by}
        name_map = self._get_account_name_map(account_ids)
        return [self._build_submission(r, account_name_map=name_map) for r in rows]

    def save(self, submission: Submission) -> Submission:
        row = m.SubmissionModel(
            id=submission.submission_id,
            claim_id=submission.claim_id,
            submission_no=submission.submission_no,
            created_at=submission.created_at,
            created_by=submission.created_by,
            line_count=submission.line_count,
            overall_score=submission.overall_score,
            overall_level=(
                submission.overall_level.value if submission.overall_level else None
            ),
            decision_summary=(
                submission.decision_summary.value
                if submission.decision_summary
                else None
            ),
            summary=submission.summary,
            risk_result=risk_result_to_dict(submission.risk_result),
        )
        self._s.merge(row)
        self._s.flush()
        name_map = self._get_account_name_map(
            {submission.created_by} if submission.created_by else set()
        )
        return self._build_submission(row, account_name_map=name_map)

    def count_by_risk_level(self) -> dict[RiskLevel, int]:
        subq = (
            select(
                m.SubmissionModel.claim_id,
                func.max(m.SubmissionModel.submission_no).label("max_no"),
            )
            .group_by(m.SubmissionModel.claim_id)
            .subquery()
        )
        stmt = (
            select(m.SubmissionModel.overall_level, func.count())
            .join(
                subq,
                (m.SubmissionModel.claim_id == subq.c.claim_id)
                & (m.SubmissionModel.submission_no == subq.c.max_no),
            )
            .where(m.SubmissionModel.overall_level.isnot(None))
            .group_by(m.SubmissionModel.overall_level)
        )
        if self._since is not None:
            stmt = stmt.join(
                m.ClaimModel,
                m.SubmissionModel.claim_id == m.ClaimModel.id,
            ).where(m.ClaimModel.created_at >= self._since)
        rows = self._s.execute(stmt).all()
        return {cast(RiskLevel, row[0]): row[1] for row in rows}

    def _build_submission(
        self,
        row: m.SubmissionModel,
        account_name_map: dict[str, str] | None = None,
    ) -> Submission:
        lines = (
            self._s.execute(
                select(m.ClaimLineModel).where(m.ClaimLineModel.submission_id == row.id)
            )
            .scalars()
            .all()
        )
        return Submission(
            submission_id=row.id,
            claim_id=row.claim_id,
            submission_no=row.submission_no,
            created_at=row.created_at,
            created_by=row.created_by,
            created_by_name=(
                account_name_map.get(row.created_by)
                if account_name_map and row.created_by
                else None
            ),
            line_count=row.line_count,
            overall_score=row.overall_score,
            overall_level=(
                cast(RiskLevel, row.overall_level) if row.overall_level else None
            ),
            decision_summary=row.decision_summary,  # type: ignore[arg-type]
            summary=row.summary,
            lines=[claim_line_from_row(line) for line in lines],
            risk_result=risk_result_from_dict(row.risk_result),
        )


class SQLClaimLineRepo:
    def __init__(self, session: Session) -> None:
        super().__init__()
        self._s = session

    def find_by_submission(self, submission_id: str) -> list[ClaimLine]:
        rows = (
            self._s.execute(
                select(m.ClaimLineModel).where(
                    m.ClaimLineModel.submission_id == submission_id
                )
            )
            .scalars()
            .all()
        )
        return [claim_line_from_row(r) for r in rows]

    def save_batch(self, lines: list[ClaimLine]) -> list[ClaimLine]:
        for line in lines:
            row = m.ClaimLineModel(
                id=line.line_id,
                submission_id=line.submission_id or "",
                sub_amt=line.sub_amt,
                line_status=line.line_status.value,
                invoice_id=line.invoice_id,
                invoice_no=line.invoice_no,
                diag_code=line.diag_code,
                diag_desc=line.diag_desc,
                prov_code=line.prov_code,
                prov_name=line.prov_name,
                prov_level=line.prov_level,
                prov_dept=line.prov_dept,
                ben_type=line.ben_type,
                ben_head=line.ben_head,
                ben_head_type=line.ben_head_type,
                kind_code=line.kind_code,
                scma_oid_prod_type=line.scma_oid_prod_type,
                scma_oid_country_treatment=line.scma_oid_country_treatment,
                incur_date_from=line.incur_date_from,
                incur_date_to=line.incur_date_to,
                owner_pay_amt=line.owner_pay_amt,
                social_pay_amt=line.social_pay_amt,
                third_party_pay_amt=line.third_party_pay_amt,
                rule_codes=line.rule_codes,
                is_focus_line=line.is_focus_line,
                focus_reason=line.focus_reason,
                line_risk_result=line_risk_result_to_dict(line.line_risk_result),
            )
            self._s.add(row)
        self._s.flush()
        return lines

    def update_status(self, line_id: str, status: LineStatus) -> ClaimLine:
        row = self._s.get(m.ClaimLineModel, line_id)
        if row:
            row.line_status = status.value
            self._s.flush()
            return claim_line_from_row(row)
        raise ValueError(f"明细 {line_id} 不存在")

    def count_by_status(self) -> dict[LineStatus, int]:
        rows = self._s.execute(
            select(m.ClaimLineModel.line_status, func.count()).group_by(
                m.ClaimLineModel.line_status
            )
        ).all()
        return {cast(LineStatus, row[0]): row[1] for row in rows}
