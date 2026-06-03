"""Service 层 — 审核模块单元测试。

覆盖：裁决汇总、状态机、submit_review 核心链路（含 mock 依赖）。
"""

from datetime import datetime
from unittest.mock import Mock

import pytest

from backend.service.review import (
    ReviewError,
    _aggregate_result,
    _drive_state_machine,
    submit_review,
)
from backend.types.claim import ApplicantSummary, Claim
from backend.types.claim_line import ClaimLine
from backend.types.enums import (
    DecisionSummary,
    LineDecision,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
    ReviewBatchResult,
)
from backend.types.review import ReviewLineDecision
from backend.types.submission import Submission


def make_claim(
    claim_id: str = "C_001",
    process_status: ProcessStatus = ProcessStatus.PENDING_REVIEW,
    appeal_count: int = 0,
) -> Claim:
    """快捷构造测试用 Claim。"""
    return Claim(
        claim_id=claim_id,
        claim_no=claim_id,
        applicant=ApplicantSummary(applicant_name="测试申请人"),
        process_status=process_status,
        decision_summary=DecisionSummary.UNDECIDED,
        payment_status=PaymentStatus.NOT_APPLICABLE,
        appeal_count=appeal_count,
    )


def make_decision(line_id: str, decision: LineDecision) -> ReviewLineDecision:
    """快捷构造单条裁决（拒付时附带理由）。"""
    return ReviewLineDecision(
        line_id=line_id,
        line_decision=decision,
        reject_reason="拒付理由" if decision == LineDecision.RJ else None,
    )


def make_submission(
    submission_id: str = "S_001",
    claim_id: str = "C_001",
    submission_no: int = 1,
) -> Submission:
    """快捷构造测试用 Submission。"""
    return Submission(
        submission_id=submission_id,
        claim_id=claim_id,
        submission_no=submission_no,
        created_at=datetime.now(),
        line_count=0,
        lines=[],
    )


def make_line(line_id: str, sub_amt: float = 100.0) -> ClaimLine:
    """快捷构造测试用 ClaimLine。"""
    return ClaimLine(
        line_id=line_id,
        sub_amt=sub_amt,
        line_status=LineStatus.PD,
    )


def _build_repos(claim, submission, lines):
    """构造 submit_review 所需的最小 mock 依赖集。"""
    line_map = {line.line_id: line for line in lines}

    def _update_status(line_id, status):
        line_map[line_id].line_status = status
        return line_map[line_id]

    return {
        "claim_repo": Mock(get=Mock(return_value=claim), save=Mock()),
        "submission_repo": Mock(get_latest_by_claim=Mock(return_value=submission)),
        "claim_line_repo": Mock(
            find_by_submission=Mock(return_value=lines),
            update_status=Mock(side_effect=_update_status),
        ),
        "review_repo": Mock(save=Mock()),
    }


# ── 纯函数测试：裁决汇总 _aggregate_result ──────────────


class TestAggregateResult:
    def test_all_approved(self):
        decisions = [
            make_decision("L1", LineDecision.AC),
            make_decision("L2", LineDecision.AC),
            make_decision("L3", LineDecision.AC),
        ]
        assert _aggregate_result(decisions, 3) == ReviewBatchResult.ALL_APPROVED

    def test_all_rejected(self):
        decisions = [
            make_decision("L1", LineDecision.RJ),
            make_decision("L2", LineDecision.RJ),
        ]
        assert _aggregate_result(decisions, 2) == ReviewBatchResult.ALL_REJECTED

    def test_partially_approved(self):
        decisions = [
            make_decision("L1", LineDecision.AC),
            make_decision("L2", LineDecision.RJ),
        ]
        assert _aggregate_result(decisions, 2) == ReviewBatchResult.PARTIALLY_APPROVED

    def test_incomplete_review_raises_error(self):
        decisions = [make_decision("L1", LineDecision.AC)]
        with pytest.raises(ReviewError, match="必须对所有"):
            _aggregate_result(decisions, 3)


# ── 纯函数测试：状态机 _drive_state_machine ──────────────


class TestDriveStateMachine:
    def test_all_approved(self):
        claim = make_claim()
        _drive_state_machine(claim, ReviewBatchResult.ALL_APPROVED)
        assert claim.process_status == ProcessStatus.APPROVED
        assert claim.decision_summary == DecisionSummary.ALL_APPROVED
        assert claim.payment_status == PaymentStatus.PAYING

    def test_partially_approved(self):
        claim = make_claim()
        _drive_state_machine(claim, ReviewBatchResult.PARTIALLY_APPROVED)
        assert claim.process_status == ProcessStatus.APPROVED
        assert claim.decision_summary == DecisionSummary.PARTIALLY_APPROVED

    def test_all_rejected_with_remaining_appeals(self):
        claim = make_claim(appeal_count=1)
        _drive_state_machine(claim, ReviewBatchResult.ALL_REJECTED)
        assert claim.process_status == ProcessStatus.PENDING_RESUBMISSION
        assert claim.decision_summary == DecisionSummary.ALL_REJECTED
        assert claim.appeal_count == 2

    def test_all_rejected_at_limit_triggers_termination(self):
        claim = make_claim(appeal_count=2)
        _drive_state_machine(claim, ReviewBatchResult.ALL_REJECTED)
        assert claim.process_status == ProcessStatus.TERMINATED
        assert claim.appeal_count == 3


# ── 集成测试：submit_review 核心链路（mock 依赖）─────────


class TestSubmitReview:
    def test_approval_triggers_payment(self):
        """全部通过 → 状态机推进，返回审核结果由 Runtime 编排支付。"""
        claim = make_claim()
        submission = make_submission()
        lines = [make_line("L1"), make_line("L2")]
        decisions = [
            make_decision("L1", LineDecision.AC),
            make_decision("L2", LineDecision.AC),
        ]
        repos = _build_repos(claim, submission, lines)

        result = submit_review(
            claim_id="C_001",
            submission_id="S_001",
            reviewer_id="R001",
            decisions=decisions,
            **repos,
        )

        assert result.review_result == ReviewBatchResult.ALL_APPROVED
        assert claim.process_status == ProcessStatus.APPROVED
        assert claim.payment_status == PaymentStatus.PAYING

    def test_rejected_first_time_enters_resubmission(self):
        """首次全部拒付 → 待补件，不进入支付流程。"""
        claim = make_claim()
        submission = make_submission()
        lines = [make_line("L1")]
        decisions = [make_decision("L1", LineDecision.RJ)]
        repos = _build_repos(claim, submission, lines)

        submit_review(
            claim_id="C_001",
            submission_id="S_001",
            reviewer_id="R001",
            decisions=decisions,
            **repos,
        )

        assert claim.process_status == ProcessStatus.PENDING_RESUBMISSION

    def test_rejected_second_time_triggers_termination(self):
        """已达上限后再全部拒付 → 终结。"""
        claim = make_claim(appeal_count=2)
        submission = make_submission(submission_id="S_002", submission_no=2)
        lines = [make_line("L1")]
        decisions = [make_decision("L1", LineDecision.RJ)]
        repos = _build_repos(claim, submission, lines)

        submit_review(
            claim_id="C_001",
            submission_id="S_002",
            reviewer_id="R001",
            decisions=decisions,
            **repos,
        )

        assert claim.process_status == ProcessStatus.TERMINATED

    def test_not_pending_review_raises_error(self):
        """非待审核状态拒绝审核。"""
        claim = make_claim(process_status=ProcessStatus.COMPLETED)
        repos = _build_repos(claim, None, [])

        with pytest.raises(ReviewError, match="不可审核"):
            submit_review(
                claim_id="C_001",
                submission_id="S_001",
                reviewer_id="R001",
                decisions=[],
                **repos,
            )

    def test_reject_without_reason_raises_error(self):
        """拒付但未填理由时 Pydantic model_validator 校验失败。"""
        with pytest.raises(ValueError):
            ReviewLineDecision(line_id="L1", line_decision=LineDecision.RJ)
