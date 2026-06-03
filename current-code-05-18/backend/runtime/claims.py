"""Runtime 层 — 案件路由

GET  /api/claims
POST /api/claims
GET  /api/claims/{claim_id}
GET  /api/claims/{claim_id}/payment
GET  /api/claims/{claim_id}/notifications
GET  /api/claims/{claim_id}/lines
POST /api/claims/{claim_id}/resubmissions
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..repo.impl import (
    SQLClaimLineRepo,
    SQLClaimRepo,
    SQLNotificationRepo,
    SQLPaymentRepo,
    SQLReviewRepo,
    SQLSubmissionRepo,
)
from ..service.claim import (
    ClaimError,
    create_claim,
    find_claims,
    get_claim_detail,
    resubmit_claim,
)
from ..service.risk import RiskEvalPort, evaluate_submission_risk
from ..service.risk_impl import RealRiskPort
from ..types.claim import ApplicantSummary
from ..types.claim_line import ClaimLineCreate
from ..types.enums import PaymentStatus, ProcessStatus, RiskLevel
from . import session as session_store
from .deps import get_current_user, get_db
from .response import error, ok

router = APIRouter(prefix="/api/claims", tags=["案件"])

_risk_port: RiskEvalPort | None = None


def _get_risk_port() -> RiskEvalPort:
    """获取风险评估端口实例——优先使用 RealRiskPort，模型不可用时降级为 NullRiskPort。"""
    global _risk_port
    if _risk_port is not None:
        return _risk_port
    try:
        _risk_port = RealRiskPort()
    except (FileNotFoundError, RuntimeError):
        from ..service.risk_adapter import NullRiskPort

        _risk_port = NullRiskPort()
    return _risk_port


class LineCreateBody(BaseModel):
    sub_amt: float
    invoice_id: str | None = None
    invoice_no: str | None = None
    diag_code: str | None = None
    diag_desc: str | None = None
    prov_code: str | None = None
    prov_name: str | None = None
    prov_level: str | None = None
    prov_dept: str | None = None
    ben_type: str | None = None
    ben_head: str | None = None
    ben_head_type: str | None = None
    kind_code: str | None = None
    scma_oid_prod_type: str | None = None
    scma_oid_country_treatment: str | None = None
    incur_date_from: str | None = None
    incur_date_to: str | None = None
    owner_pay_amt: float | None = None
    social_pay_amt: float | None = None
    third_party_pay_amt: float | None = None
    rule_codes: list[str] = Field(default_factory=list)


class ClaimCreateBody(BaseModel):
    applicant_name: str
    contact_phone: str | None = None
    member_type: str | None = None
    source_claim_no: str | None = None
    incident_desc: str | None = None
    lines: list[LineCreateBody]


class ResubmitBody(BaseModel):
    lines: list[LineCreateBody]
    resubmission_reason: str | None = None


@router.get("")
def route_list(
    process_status: str | None = Query(default=None),
    overall_level: str | None = Query(default=None),
    payment_status: str | None = Query(default=None),
    query: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=1000),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    ps = ProcessStatus(process_status) if process_status else None
    rl = RiskLevel(overall_level) if overall_level else None
    pat = PaymentStatus(payment_status) if payment_status else None

    items, total = find_claims(
        claim_repo=SQLClaimRepo(db),
        process_status=ps,
        overall_level=rl,
        payment_status=pat,
        query=query,
        page=page,
        page_size=page_size,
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


@router.post("", status_code=201)
def route_create(
    body: ClaimCreateBody,
    user: session_store.Session = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "entry_clerk":
        return error(403, "无案件录入权限，仅录入人员可创建案件")
    
    try:
        result = create_claim(
            claim_repo=SQLClaimRepo(db),
            submission_repo=SQLSubmissionRepo(db),
            claim_line_repo=SQLClaimLineRepo(db),
            risk=_get_risk_port(),
            applicant=ApplicantSummary(
                applicant_name=body.applicant_name,
                contact_phone=body.contact_phone,
                member_type=body.member_type,
            ),
            source_claim_no=body.source_claim_no,
            created_by=user.account_id,
            created_by_name=user.display_name,
            lines=[
                ClaimLineCreate(
                    sub_amt=ln.sub_amt,
                    invoice_id=ln.invoice_id,
                    invoice_no=ln.invoice_no,
                    diag_code=ln.diag_code,
                    diag_desc=ln.diag_desc,
                    prov_code=ln.prov_code,
                    prov_name=ln.prov_name,
                    prov_level=ln.prov_level,
                    prov_dept=ln.prov_dept,
                    ben_type=ln.ben_type,
                    ben_head=ln.ben_head,
                    ben_head_type=ln.ben_head_type,
                    kind_code=ln.kind_code,
                    scma_oid_prod_type=ln.scma_oid_prod_type,
                    scma_oid_country_treatment=ln.scma_oid_country_treatment,
                    incur_date_from=ln.incur_date_from,
                    incur_date_to=ln.incur_date_to,
                    owner_pay_amt=ln.owner_pay_amt,
                    social_pay_amt=ln.social_pay_amt,
                    third_party_pay_amt=ln.third_party_pay_amt,
                    rule_codes=ln.rule_codes,
                )
                for ln in body.lines
            ],
        )
    except ClaimError as e:
        return error(422, e.message)
    return ok(result.model_dump(mode="json"), message="案件已创建")


@router.get("/{claim_id}")
def route_detail(
    claim_id: str,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    try:
        claim = get_claim_detail(
            claim_repo=SQLClaimRepo(db),
            submission_repo=SQLSubmissionRepo(db),
            review_repo=SQLReviewRepo(db),
            claim_id=claim_id,
        )
    except ClaimError as e:
        return error(
            404 if e.code == "CLAIM_NOT_FOUND" else 422,
            e.message,
            http_status=404 if e.code == "CLAIM_NOT_FOUND" else 422,
        )
    return ok(claim.model_dump(mode="json"))


@router.get("/{claim_id}/payment")
def route_payment(
    claim_id: str,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    payment = SQLPaymentRepo(db).get_by_claim(claim_id)
    if payment is None:
        return error(404, "支付记录不存在", http_status=404)
    return ok(payment.model_dump())


@router.get("/{claim_id}/notifications")
def route_notifications(
    claim_id: str,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    notifications = SQLNotificationRepo(db).find_by_claim(claim_id)
    return ok(
        {
            "items": [n.model_dump() for n in notifications],
        }
    )


@router.get("/{claim_id}/lines")
def route_lines(
    claim_id: str,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    """获取案件最新提交版本的全部明细，供审核页面渲染裁决表单。"""
    submission = SQLSubmissionRepo(db).get_latest_by_claim(claim_id)
    if submission is None:
        return error(404, "案件无提交版本", http_status=404)
    lines = SQLClaimLineRepo(db).find_by_submission(submission.submission_id)
    return ok(
        {
            "submission_id": submission.submission_id,
            "items": [line.model_dump(mode="json") for line in lines],
        }
    )


@router.post("/{claim_id}/resubmissions", status_code=201)
def route_resubmit(
    claim_id: str,
    body: ResubmitBody,
    user: session_store.Session = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        submission = resubmit_claim(
            claim_repo=SQLClaimRepo(db),
            submission_repo=SQLSubmissionRepo(db),
            claim_line_repo=SQLClaimLineRepo(db),
            risk=_get_risk_port(),
            claim_id=claim_id,
            created_by=user.account_id,
            created_by_name=user.display_name,
            lines=[
                ClaimLineCreate(
                    sub_amt=ln.sub_amt,
                    invoice_id=ln.invoice_id,
                    invoice_no=ln.invoice_no,
                    diag_code=ln.diag_code,
                    diag_desc=ln.diag_desc,
                    prov_code=ln.prov_code,
                    prov_name=ln.prov_name,
                    prov_level=ln.prov_level,
                    prov_dept=ln.prov_dept,
                    ben_type=ln.ben_type,
                    ben_head=ln.ben_head,
                    ben_head_type=ln.ben_head_type,
                    kind_code=ln.kind_code,
                    scma_oid_prod_type=ln.scma_oid_prod_type,
                    scma_oid_country_treatment=ln.scma_oid_country_treatment,
                    incur_date_from=ln.incur_date_from,
                    incur_date_to=ln.incur_date_to,
                    owner_pay_amt=ln.owner_pay_amt,
                    social_pay_amt=ln.social_pay_amt,
                    third_party_pay_amt=ln.third_party_pay_amt,
                    rule_codes=ln.rule_codes,
                )
                for ln in body.lines
            ],
        )
    except ClaimError as e:
        return error(422, e.message)
    return ok(submission.model_dump(mode="json"), message="补件已提交")
