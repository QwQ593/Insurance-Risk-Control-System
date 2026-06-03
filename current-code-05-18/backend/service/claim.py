"""Service 层 — 案件生命周期管理

处理案件创建、补件重提、详情查询和列表查询。

依赖: Types, Config, Repo, service.risk, service.notification
"""

from datetime import datetime

from ..config.utils import generate_id
from ..repo.interfaces import ClaimLineRepo, ClaimRepo, ReviewRepo, SubmissionRepo
from ..types.claim import ApplicantSummary, Claim
from ..types.claim_line import ClaimLine, ClaimLineCreate
from ..types.enums import (
    DecisionSummary,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
    RiskLevel,
)
from ..types.risk import RiskLevel as RiskLevelEnum
from ..types.risk import LineRiskResult, RiskResult
from ..types.submission import Submission, SubmissionHistoryItem, SubmissionSummary
from .risk import RiskEvalPort, evaluate_submission_risk


class ClaimError(Exception):
    """案件操作中的业务异常。"""

    def __init__(self, message: str, code: str = "CLAIM_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


def _assemble_claim_lines(
    creates: list[ClaimLineCreate],
) -> list[ClaimLine]:
    """将创建输入转换为完整的 ClaimLine 实体（系统字段赋初始值）。"""
    return [
        ClaimLine(
            line_id=generate_id("L"),
            sub_amt=create.sub_amt,
            line_status=LineStatus.PD,
            invoice_id=create.invoice_id,
            invoice_no=create.invoice_no,
            diag_code=create.diag_code,
            diag_desc=create.diag_desc,
            prov_code=create.prov_code,
            prov_name=create.prov_name,
            prov_level=create.prov_level,
            prov_dept=create.prov_dept,
            ben_type=create.ben_type,
            ben_head=create.ben_head,
            ben_head_type=create.ben_head_type,
            kind_code=create.kind_code,
            scma_oid_prod_type=create.scma_oid_prod_type,
            scma_oid_country_treatment=create.scma_oid_country_treatment,
            incur_date_from=create.incur_date_from,
            incur_date_to=create.incur_date_to,
            owner_pay_amt=create.owner_pay_amt,
            social_pay_amt=create.social_pay_amt,
            third_party_pay_amt=create.third_party_pay_amt,
            rule_codes=create.rule_codes,
        )
        for create in creates
    ]


def _fill_risk_results(
    lines: list[ClaimLine],
    risk_result: tuple[RiskResult, list[LineRiskResult]] | None,
) -> None:
    """将风险模块返回的结果回填到 ClaimLine 实体上。"""
    if risk_result is None:
        return
    _, line_results = risk_result
    for line, lr in zip(lines, line_results):
        line.line_risk_result = lr
        if lr.line_level == RiskLevelEnum.HIGH:
            line.is_focus_line = True
            line.focus_reason = lr.reason_summary


def create_claim(
    claim_repo: ClaimRepo,
    submission_repo: SubmissionRepo,
    claim_line_repo: ClaimLineRepo,
    risk: RiskEvalPort,
    *,
    applicant: ApplicantSummary,
    source_claim_no: str | None,
    created_by: str,
    created_by_name: str | None = None,
    lines: list[ClaimLineCreate],
) -> Claim:
    """创建案件和首次提交，调用风险模块并回填结果。

    一个原子业务流程内完成：Claim 创建 → Submission 创建 → 明细批量写入 → 风险评估 → 结果回填。
    """
    if not lines:
        raise ClaimError("至少需要一条费用明细", code="NO_LINES")

    claim_id = generate_id("C")
    submission_id = generate_id("S")
    now = datetime.now()

    claim = Claim(
        claim_id=claim_id,
        claim_no=claim_id,
        source_claim_no=source_claim_no,
        applicant=applicant,
        created_by=created_by,
        created_by_name=created_by_name,
        process_status=ProcessStatus.PENDING_REVIEW,
        decision_summary=DecisionSummary.UNDECIDED,
        payment_status=PaymentStatus.NOT_APPLICABLE,
        appeal_count=0,
    )

    claim_lines = _assemble_claim_lines(lines)

    submission = Submission(
        submission_id=submission_id,
        claim_id=claim_id,
        submission_no=1,
        created_at=now,
        created_by=created_by,
        created_by_name=created_by_name,
        line_count=len(claim_lines),
        lines=claim_lines,
    )

    risk_result = evaluate_submission_risk(
        risk, claim=claim, submission=submission, lines=claim_lines
    )
    submission.risk_result = risk_result[0]
    submission.overall_score = risk_result[0].overall_score
    submission.overall_level = risk_result[0].overall_level
    submission.summary = risk_result[0].summary
    _fill_risk_results(claim_lines, risk_result)

    claim_repo.save(claim)
    submission_repo.save(submission)
    for cl in claim_lines:
        cl.submission_id = submission_id
    claim_line_repo.save_batch(claim_lines)

    claim.latest_submission = SubmissionSummary(
        submission_id=submission_id,
        submission_no=1,
        created_at=now,
        created_by=created_by,
        created_by_name=created_by_name,
        line_count=len(claim_lines),
        overall_score=submission.risk_result.overall_score if submission.risk_result else None,
        overall_level=submission.risk_result.overall_level if submission.risk_result else None,
        summary=submission.risk_result.summary if submission.risk_result else None,
        review_priority=submission.risk_result.review_priority if submission.risk_result else None,
    )

    return claim


def resubmit_claim(
    claim_repo: ClaimRepo,
    submission_repo: SubmissionRepo,
    claim_line_repo: ClaimLineRepo,
    risk: RiskEvalPort,
    *,
    claim_id: str,
    created_by: str,
    created_by_name: str | None = None,
    lines: list[ClaimLineCreate],
) -> Submission:
    """对待补件案件创建新提交版本。

    生成新的 Submission 和新 ClaimLine，执行风险评估，增加补件计数。
    """
    claim = claim_repo.get(claim_id)
    if claim is None:
        raise ClaimError(f"案件 {claim_id} 不存在", code="CLAIM_NOT_FOUND")
    if claim.process_status != ProcessStatus.PENDING_RESUBMISSION:
        raise ClaimError(f"案件 {claim_id} 当前状态不允许补件", code="INVALID_STATUS")

    if not lines:
        raise ClaimError("至少需要一条费用明细", code="NO_LINES")

    submission_id = generate_id("S")
    now = datetime.now()
    existing = submission_repo.find_by_claim(claim_id)
    new_submission_no = len(existing) + 1

    claim_lines = _assemble_claim_lines(lines)
    submission = Submission(
        submission_id=submission_id,
        claim_id=claim_id,
        submission_no=new_submission_no,
        created_at=now,
        created_by=created_by,
        created_by_name=created_by_name,
        line_count=len(claim_lines),
        lines=claim_lines,
    )

    risk_result = evaluate_submission_risk(
        risk, claim=claim, submission=submission, lines=claim_lines
    )
    submission.risk_result = risk_result[0]
    submission.overall_score = risk_result[0].overall_score
    submission.overall_level = risk_result[0].overall_level
    submission.summary = risk_result[0].summary
    _fill_risk_results(claim_lines, risk_result)

    claim.process_status = ProcessStatus.PENDING_REVIEW
    claim.decision_summary = DecisionSummary.UNDECIDED

    claim_repo.save(claim)
    submission_repo.save(submission)
    for cl in claim_lines:
        cl.submission_id = submission_id
    claim_line_repo.save_batch(claim_lines)

    claim.latest_submission = SubmissionSummary(
        submission_id=submission_id,
        submission_no=new_submission_no,
        created_at=now,
        created_by=created_by,
        created_by_name=created_by_name,
        line_count=len(claim_lines),
        overall_score=submission.risk_result.overall_score,
        overall_level=submission.risk_result.overall_level,
        summary=submission.risk_result.summary,
        review_priority=submission.risk_result.review_priority,
    )

    return submission


def get_claim_detail(
    claim_repo: ClaimRepo,
    submission_repo: SubmissionRepo,
    review_repo: ReviewRepo,
    *,
    claim_id: str,
) -> Claim:
    """获取案件完整详情，包含提交历史、审核记录。"""
    claim = claim_repo.get(claim_id)
    if claim is None:
        raise ClaimError(f"案件 {claim_id} 不存在", code="CLAIM_NOT_FOUND")

    submissions = submission_repo.find_by_claim(claim_id)
    reviews = review_repo.find_by_claim(claim_id)

    reviews_by_submission: dict[str, list] = {}
    for r in reviews:
        reviews_by_submission.setdefault(r.submission_id, []).append(r)

    claim.submission_history = []
    for s in submissions:
        related_reviews = reviews_by_submission.get(s.submission_id, [])
        latest_review = related_reviews[-1] if related_reviews else None

        claim.submission_history.append(
            SubmissionHistoryItem(
                submission_id=s.submission_id,
                submission_no=s.submission_no,
                created_at=s.created_at,
                created_by=s.created_by,
                created_by_name=s.created_by_name,
                line_count=s.line_count,
                overall_score=s.overall_score,
                overall_level=s.overall_level,
                summary=s.summary,
                decision_summary=s.decision_summary,
                process_status_at_submission=(
                    ProcessStatus.COMPLETED
                    if latest_review
                    else ProcessStatus.PENDING_REVIEW
                ),
                review_result=latest_review.review_result if latest_review else None,
                review_reason=latest_review.review_reason if latest_review else None,
            )
        )

    if submissions:
        latest = submissions[-1]
        claim.latest_submission = SubmissionSummary(
            submission_id=latest.submission_id,
            submission_no=latest.submission_no,
            created_at=latest.created_at,
            created_by=latest.created_by,
            created_by_name=latest.created_by_name,
            line_count=latest.line_count,
            overall_score=latest.overall_score,
            overall_level=latest.overall_level,
            summary=latest.summary,
            review_priority=latest.risk_result.review_priority if latest.risk_result else None,
            decision_summary=latest.decision_summary,
        )

    return claim


def find_claims(
    claim_repo: ClaimRepo,
    *,
    process_status: ProcessStatus | None = None,
    overall_level: RiskLevel | None = None,
    payment_status: PaymentStatus | None = None,
    query: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Claim], int]:
    """分页查询案件列表。"""
    return claim_repo.find(
        process_status=process_status,
        overall_level=overall_level,
        payment_status=payment_status,
        query=query,
        page=page,
        page_size=page_size,
    )
