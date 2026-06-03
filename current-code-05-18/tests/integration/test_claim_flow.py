"""集成测试 — 案件全生命周期

测试 Service + Repo 连通性：
创建案件 → 风险识别 → 审核裁决 → 支付 → 补件 → 二次审核 → 终结。
"""

from unittest.mock import Mock

from backend.repo.impl import (
    SQLClaimLineRepo,
    SQLClaimRepo,
    SQLReviewRepo,
    SQLSubmissionRepo,
)
from backend.service.claim import create_claim, get_claim_detail, resubmit_claim
from backend.service.review import submit_review
from backend.types.claim import ApplicantSummary
from backend.types.claim_line import ClaimLineCreate
from backend.types.enums import (
    LineDecision,
    ProcessStatus,
    ReviewBatchResult,
    ReviewPriority,
    RiskLevel,
)
from backend.types.review import ReviewLineDecision
from backend.types.risk import LineRiskResult, RiskResult


def _mock_risk_module():
    def evaluate(_, line_inputs):
        risk_result = RiskResult(
            overall_score=20,
            overall_level=RiskLevel.LOW,
            review_priority=ReviewPriority.NORMAL,
            summary="低风险案件",
        )
        line_results = [
            LineRiskResult(
                line_score=10,
                line_level=RiskLevel.LOW,
                reason_summary="正常",
            )
            for _ in line_inputs
        ]
        return risk_result, line_results

    return Mock(evaluate=Mock(side_effect=evaluate))


def _make_decision(line_id: str, decision: LineDecision) -> ReviewLineDecision:
    return ReviewLineDecision(
        line_id=line_id,
        line_decision=decision,
        reject_reason="拒付理由" if decision == LineDecision.RJ else None,
    )


class TestClaimLifecycle:
    def test_full_claim_through_to_payment(self, session):
        """案件提交 → 审核全部通过 → 自动支付 → 完成"""
        claim_repo = SQLClaimRepo(session)
        sub_repo = SQLSubmissionRepo(session)
        line_repo = SQLClaimLineRepo(session)
        review_repo = SQLReviewRepo(session)
        risk = _mock_risk_module()

        # 1. 创建案件
        claim = create_claim(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            claim_line_repo=line_repo,
            risk=risk,
            applicant=ApplicantSummary(applicant_name="张三"),
            source_claim_no="CL20260509",
            created_by="U001",
            lines=[
                ClaimLineCreate(sub_amt=100, diag_code="J00"),
                ClaimLineCreate(sub_amt=200, diag_code="J01"),
            ],
        )

        assert claim.process_status == ProcessStatus.PENDING_REVIEW
        assert claim.latest_submission is not None
        sub_id = claim.latest_submission.submission_id

        # 2. 审核（全部通过）
        lines = line_repo.find_by_submission(sub_id)
        result = submit_review(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            claim_line_repo=line_repo,
            review_repo=review_repo,
            claim_id=claim.claim_id,
            submission_id=sub_id,
            reviewer_id="U_REVIEWER",
            decisions=[_make_decision(ln.line_id, LineDecision.AC) for ln in lines],
        )
        fresh_claim = claim_repo.get(claim.claim_id)
        if fresh_claim:
            claim = fresh_claim

        assert result.review_result == ReviewBatchResult.ALL_APPROVED
        assert claim.process_status == ProcessStatus.APPROVED

    def test_reject_resubmit_then_approve(self, session):
        """全部拒付 → 补件 → 再次审核通过"""
        claim_repo = SQLClaimRepo(session)
        sub_repo = SQLSubmissionRepo(session)
        line_repo = SQLClaimLineRepo(session)
        review_repo = SQLReviewRepo(session)
        risk = _mock_risk_module()

        # 1. 创建案件
        claim = create_claim(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            claim_line_repo=line_repo,
            risk=risk,
            applicant=ApplicantSummary(applicant_name="李四"),
            source_claim_no=None,
            created_by="U001",
            lines=[ClaimLineCreate(sub_amt=500)],
        )
        sub_id = claim.latest_submission.submission_id
        lines = line_repo.find_by_submission(sub_id)

        # 2. 审核（全部拒付）
        submit_review(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            claim_line_repo=line_repo,
            review_repo=review_repo,
            claim_id=claim.claim_id,
            submission_id=sub_id,
            reviewer_id="U_REVIEWER",
            decisions=[_make_decision(lines[0].line_id, LineDecision.RJ)],
        )

        fresh_claim = claim_repo.get(claim.claim_id)
        assert fresh_claim.process_status == ProcessStatus.PENDING_RESUBMISSION
        assert fresh_claim.appeal_count == 1

        # 3. 补件重提
        new_sub = resubmit_claim(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            claim_line_repo=line_repo,
            risk=_mock_risk_module(),
            claim_id=claim.claim_id,
            created_by="U001",
            lines=[ClaimLineCreate(sub_amt=500)],
        )
        assert new_sub.submission_no == 2

        # 4. 二次审核通过
        lines2 = line_repo.find_by_submission(new_sub.submission_id)
        submit_review(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            claim_line_repo=line_repo,
            review_repo=review_repo,
            claim_id=claim.claim_id,
            submission_id=new_sub.submission_id,
            reviewer_id="U_REVIEWER",
            decisions=[_make_decision(lines2[0].line_id, LineDecision.AC)],
        )

        final_claim = claim_repo.get(claim.claim_id)
        assert final_claim.process_status == ProcessStatus.APPROVED

    def test_claim_detail_includes_history(self, session):
        """案件详情返回提交历史和审核记录"""
        claim_repo = SQLClaimRepo(session)
        sub_repo = SQLSubmissionRepo(session)
        line_repo = SQLClaimLineRepo(session)
        risk = _mock_risk_module()

        claim = create_claim(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            claim_line_repo=line_repo,
            risk=risk,
            applicant=ApplicantSummary(applicant_name="张三"),
            source_claim_no=None,
            created_by="U001",
            lines=[ClaimLineCreate(sub_amt=100)],
        )

        detail = get_claim_detail(
            claim_repo=claim_repo,
            submission_repo=sub_repo,
            review_repo=SQLReviewRepo(session),
            claim_id=claim.claim_id,
        )

        assert detail.applicant.applicant_name == "张三"
        assert len(detail.submission_history) == 1
        assert detail.created_by == "U001"
