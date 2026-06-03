"""Repo 层 — ORM ↔ Pydantic 双向转换辅助函数

所有 SQL Repo 的内部共享工具，不对外暴露。
"""

from typing import cast

from ...types.account import Account, AccountWithHash
from ...types.claim import ApplicantSummary, Claim
from ...types.claim_line import ClaimLine
from ...types.enums import (
    AccountRole,
    AccountStatus,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
    RiskLevel,
)
from ...types.review import ReviewBatch, ReviewLineDecision, ReviewEvidence
from ...types.risk import FocusLine, HitRule, LineRiskResult, ModelResult, RiskResult
from ...types.submission import SubmissionSummary
from .. import models as m


def account_from_row(row: m.AccountModel) -> Account:
    return Account(
        account_id=row.id,
        username=row.username,
        display_name=row.display_name,
        role=cast(AccountRole, row.role),
        status=cast(AccountStatus, row.status),
    )


def account_with_hash_from_row(row: m.AccountModel) -> AccountWithHash:
    return AccountWithHash(
        account_id=row.id,
        username=row.username,
        display_name=row.display_name,
        role=cast(AccountRole, row.role),
        status=cast(AccountStatus, row.status),
        password_hash=row.password_hash,
        created_by=row.created_by,
    )


def applicant_from_row(row: m.ApplicantModel) -> ApplicantSummary:
    return ApplicantSummary(
        applicant_id=row.id,
        applicant_name=row.applicant_name,
        contact_phone=row.contact_phone,
        member_type=row.member_type,
    )


def risk_result_from_dict(data: dict | None) -> RiskResult | None:
    if data is None:
        return None
    return RiskResult(
        overall_score=data.get("overall_score", 0),
        overall_level=data.get("overall_level", "低"),
        review_priority=data.get("review_priority", "普通"),
        summary=data.get("summary", ""),
        model_results=[ModelResult(**mr) for mr in data.get("model_results", [])],
        hit_rules=[HitRule(**hr) for hr in data.get("hit_rules", [])],
        focus_lines=[FocusLine(**fl) for fl in data.get("focus_lines", [])],
    )


def risk_result_to_dict(result: RiskResult | None) -> dict | None:
    if result is None:
        return None
    return result.model_dump()


def line_risk_result_from_dict(data: dict | None) -> LineRiskResult | None:
    if data is None:
        return None
    result = LineRiskResult(
        line_score=data.get("line_score", 0),
        line_level=data.get("line_level", "低"),
        reason_summary=data.get("reason_summary", ""),
    )
    if "classifier_score" in data:
        result.classifier_score = data["classifier_score"]
    if "classifier_level" in data:
        result.classifier_level = data["classifier_level"]
    if "hit_rules" in data:
        result.hit_rules = [HitRule(**hr) for hr in data["hit_rules"]]
    return result


def line_risk_result_to_dict(result: LineRiskResult | None) -> dict | None:
    if result is None:
        return None
    return result.model_dump()


def claim_line_from_row(row: m.ClaimLineModel) -> ClaimLine:
    return ClaimLine(
        line_id=row.id,
        submission_id=row.submission_id,
        sub_amt=row.sub_amt,
        line_status=cast(LineStatus, row.line_status),
        invoice_id=row.invoice_id,
        invoice_no=row.invoice_no,
        diag_code=row.diag_code,
        diag_desc=row.diag_desc,
        prov_code=row.prov_code,
        prov_name=row.prov_name,
        prov_level=row.prov_level,
        prov_dept=row.prov_dept,
        ben_type=row.ben_type,
        ben_head=row.ben_head,
        ben_head_type=row.ben_head_type,
        kind_code=row.kind_code,
        scma_oid_prod_type=row.scma_oid_prod_type,
        scma_oid_country_treatment=row.scma_oid_country_treatment,
        incur_date_from=row.incur_date_from,
        incur_date_to=row.incur_date_to,
        owner_pay_amt=row.owner_pay_amt,
        social_pay_amt=row.social_pay_amt,
        third_party_pay_amt=row.third_party_pay_amt,
        rule_codes=list(row.rule_codes) if row.rule_codes else [],
        is_focus_line=row.is_focus_line,
        focus_reason=row.focus_reason,
        line_risk_result=line_risk_result_from_dict(row.line_risk_result),
    )


def submission_summary_from_row(
    row: m.SubmissionModel,
    account_name_map: dict[str, str] | None = None,
    session=None,
) -> SubmissionSummary:
    # 计算该提交版本的申报总金额
    total_amount = None
    if session is not None:
        from sqlalchemy import func as sa_func, select as sa_select
        result = session.execute(
            sa_select(sa_func.sum(m.ClaimLineModel.sub_amt)).where(
                m.ClaimLineModel.submission_id == row.id
            )
        ).scalar()
        total_amount = float(result) if result else None

    return SubmissionSummary(
        submission_id=row.id,
        submission_no=row.submission_no,
        created_at=row.created_at,
        created_by=row.created_by,
        created_by_name=(
            account_name_map.get(row.created_by)
            if account_name_map and row.created_by
            else None
        ),
        line_count=row.line_count,
        total_amount=total_amount,
        overall_score=row.overall_score,
        overall_level=cast(RiskLevel, row.overall_level) if row.overall_level else None,
        summary=row.summary,
        decision_summary=row.decision_summary,  # type: ignore[arg-type]
    )


def claim_from_row(
    row: m.ClaimModel,
    account_name_map: dict[str, str] | None = None,
) -> Claim:
    return Claim(
        claim_id=row.id,
        claim_no=row.claim_no,
        source_claim_no=row.source_claim_no,
        applicant=applicant_from_row(row.applicant),
        created_by=row.created_by,
        created_by_name=(
            account_name_map.get(row.created_by)
            if account_name_map and row.created_by
            else None
        ),
        process_status=cast(ProcessStatus, row.process_status),
        decision_summary=row.decision_summary,  # type: ignore[arg-type]
        payment_status=cast(PaymentStatus, row.payment_status),
        appeal_count=row.appeal_count,
        latest_submission=None,
        submission_history=[],
    )


def review_line_decision_from_row(row: m.ReviewLineDecisionModel) -> ReviewLineDecision:
    return ReviewLineDecision(
        line_id=row.claim_line_id,
        line_decision=row.line_decision,  # type: ignore[arg-type]
        reject_reason=row.reject_reason,
        evidence_note=row.evidence_note,
    )


def review_batch_from_row(row: m.ReviewBatchModel) -> ReviewBatch:
    return ReviewBatch(
        review_id=row.id,
        claim_id=row.claim_id,
        submission_id=row.submission_id,
        reviewer_id=row.reviewer_id,
        reviewer_name=row.reviewer.display_name if row.reviewer else None,
        review_result=row.review_result,  # type: ignore[arg-type]
        review_reason=row.review_reason,
        review_time=row.review_time,
        evidence=ReviewEvidence(**row.evidence) if row.evidence else None,
        line_reviews=[],
    )
