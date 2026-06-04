"""Service 层 — 审核裁决

处理审核人员对提交版本下的明细执行裁决、自动汇总整单结果、
驱动案件状态机。

依赖: Types, Config, Repo
"""

from collections import Counter
from datetime import datetime

from ..config.settings import settings
from ..config.utils import generate_id
from ..repo.interfaces import (
    ClaimLineRepo,
    ClaimRepo,
    ReviewRepo,
    SubmissionRepo,
)
from ..types.claim import Claim
from ..types.enums import (
    DecisionSummary,
    LineDecision,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
    ReviewBatchResult,
)
from ..types.review import ReviewBatch, ReviewLineDecision


class ReviewError(Exception):
    """审核操作中的业务异常。"""

    def __init__(self, message: str, code: str = "REVIEW_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


def _aggregate_result(
    decisions: list[ReviewLineDecision], total_lines: int
) -> ReviewBatchResult:
    """根据全部明细裁决结果汇总审核批次结论。"""
    if len(decisions) != total_lines:
        raise ReviewError(
            f"必须对所有 {total_lines} 条明细做出裁决，当前仅裁决了 {len(decisions)} 条",
            code="INCOMPLETE_REVIEW",
        )

    counts = Counter(d.line_decision for d in decisions)
    ac = counts.get(LineDecision.AC, 0)
    rj = counts.get(LineDecision.RJ, 0)

    if ac == total_lines:
        return ReviewBatchResult.ALL_APPROVED
    if rj == total_lines:
        return ReviewBatchResult.ALL_REJECTED
    return ReviewBatchResult.PARTIALLY_APPROVED


def _drive_state_machine(claim: Claim, result: ReviewBatchResult) -> None:
    """根据审核汇总结果驱动案件状态机。

    ┌──────────────┬──────────────────────────────┐
    │ 审核结果      │ 案件状态变化                   │
    ├──────────────┼──────────────────────────────┤
    │ 全部通过      │ process_status → 已通过        │
    │ 部分通过      │ process_status → 已通过        │
    │ 全部拒付      │ appeal_count < 2 → 待补件      │
    │ 全部拒付      │ appeal_count >= 2 → 已终结     │
    └──────────────┴──────────────────────────────┘
    """
    if result in (ReviewBatchResult.ALL_APPROVED, ReviewBatchResult.PARTIALLY_APPROVED):
        claim.process_status = ProcessStatus.APPROVED
        claim.decision_summary = (
            DecisionSummary.ALL_APPROVED
            if result == ReviewBatchResult.ALL_APPROVED
            else DecisionSummary.PARTIALLY_APPROVED
        )
        claim.payment_status = PaymentStatus.PAYING
    elif result == ReviewBatchResult.ALL_REJECTED:
        claim.decision_summary = DecisionSummary.ALL_REJECTED
        claim.appeal_count += 1
        if claim.appeal_count > settings.max_appeal_count:
            claim.process_status = ProcessStatus.TERMINATED
        else:
            claim.process_status = ProcessStatus.PENDING_RESUBMISSION


def submit_review(
    claim_repo: ClaimRepo,
    submission_repo: SubmissionRepo,
    claim_line_repo: ClaimLineRepo,
    review_repo: ReviewRepo,
    *,
    claim_id: str,
    submission_id: str,
    reviewer_id: str,
    decisions: list[ReviewLineDecision],
    review_note: str | None = None,
) -> ReviewBatch:
    """对指定提交版本执行审核裁决。

    审核页面围绕案件和提交版本展开，真正提交的是一组明细裁决结果。
    系统根据这组裁决自动汇总结果并驱动状态机。

    返回审核批次结果，由 Runtime 层据此编排后续的支付和通知动作。
    """
    claim = claim_repo.get(claim_id)
    if claim is None:
        raise ReviewError(f"案件 {claim_id} 不存在", code="CLAIM_NOT_FOUND")
    if claim.process_status != ProcessStatus.PENDING_REVIEW:
        raise ReviewError(
            f"案件 {claim_id} 当前状态为 {claim.process_status.value}，不可审核",
            code="INVALID_STATUS",
        )

    latest = submission_repo.get_latest_by_claim(claim_id)
    if latest is None or latest.submission_id != submission_id:
        raise ReviewError("只能审核最新提交版本", code="NOT_LATEST_SUBMISSION")

    lines = claim_line_repo.find_by_submission(submission_id)
    line_ids = {line.line_id for line in lines}
    for d in decisions:
        if d.line_id not in line_ids:
            raise ReviewError(
                f"明细 {d.line_id} 不在提交 {submission_id} 中",
                code="LINE_NOT_IN_SUBMISSION",
            )

    result = _aggregate_result(decisions, len(lines))

    review_id = generate_id("R")
    now = datetime.now()
    review = ReviewBatch(
        review_id=review_id,
        claim_id=claim_id,
        submission_id=submission_id,
        reviewer_id=reviewer_id,
        review_result=result,
        review_reason=review_note,
        review_time=now,
        line_reviews=decisions,
    )
    review_repo.save(review, decisions)

    for d in decisions:
        claim_line_repo.update_status(
            d.line_id,
            LineStatus.AC if d.line_decision == LineDecision.AC else LineStatus.RJ,
        )

    _drive_state_machine(claim, result)
    claim_repo.save(claim)

    return review


def find_pending_reviews(
    claim_repo: ClaimRepo,
    *,
    page: int = 1,
    page_size: int = 20,
    overall_level: str | None = None,
    query: str | None = None,
) -> tuple[list[Claim], int]:
    """查询待审核案件列表。"""
    from ..types.enums import RiskLevel
    risk = RiskLevel(overall_level) if overall_level else None
    return claim_repo.find(
        process_status=ProcessStatus.PENDING_REVIEW,
        overall_level=risk,
        query=query,
        page=page,
        page_size=page_size,
    )


def get_review_history(
    review_repo: ReviewRepo,
    *,
    claim_id: str,
) -> list[ReviewBatch]:
    """获取指定案件的审核历史（按时间倒序）。"""
    return review_repo.find_by_claim(claim_id)
