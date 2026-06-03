"""Service 层 — 案件生命周期单元测试。

覆盖：create_claim, resubmit_claim, get_claim_detail 核心链路。
"""

from datetime import datetime
from unittest.mock import Mock

import pytest

from backend.service.claim import (
    ClaimError,
    create_claim,
    get_claim_detail,
    resubmit_claim,
)
from backend.types.claim import ApplicantSummary, Claim
from backend.types.claim_line import ClaimLineCreate
from backend.types.enums import (
    DecisionSummary,
    PaymentStatus,
    ProcessStatus,
    ReviewPriority,
    RiskLevel,
)
from backend.types.risk import LineRiskResult, RiskResult
from backend.types.submission import Submission


def _mock_risk_module():
    """返回一个返回固定安全结果的 RiskEvalPort mock。"""

    def evaluate(_, line_inputs):
        risk_result = RiskResult(
            overall_score=20,
            overall_level=RiskLevel.LOW,
            review_priority=ReviewPriority.NORMAL,
            summary="低风险",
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


def _mock_repos():
    """构造所有 claim 函数共同的 repo 最小集合。"""
    return {
        "claim_repo": Mock(get=Mock(return_value=None), save=Mock()),
        "submission_repo": Mock(
            get_latest_by_claim=Mock(return_value=None),
            find_by_claim=Mock(return_value=[]),
            save=Mock(),
        ),
    }


def _with_claim_line_repo(repos):
    """为 create_claim / resubmit_claim 补充 claim_line_repo mock。"""
    repos["claim_line_repo"] = Mock(
        find_by_submission=Mock(return_value=[]),
        save_batch=Mock(),
    )
    return repos


def _with_review_repo(repos):
    """为 get_claim_detail 补充 review_repo mock。"""
    repos["review_repo"] = Mock(find_by_claim=Mock(return_value=[]))
    return repos


# ── create_claim 测试 ────────────────────────────────────


class TestCreateClaim:
    def test_creates_claim_with_risk_result(self):
        """创建案件 → 生成 Claim + Submission + ClaimLine + 回填风险结果。"""
        repos = _with_claim_line_repo(_mock_repos())
        risk = _mock_risk_module()
        lines = [
            ClaimLineCreate(sub_amt=100, diag_code="J00"),
            ClaimLineCreate(sub_amt=200, prov_name="测试医院"),
        ]

        result = create_claim(
            applicant=ApplicantSummary(applicant_name="张三"),
            source_claim_no=None,
            created_by="OP001",
            lines=lines,
            risk=risk,
            **repos,
        )

        assert result.claim_id.startswith("C_")
        assert result.process_status == ProcessStatus.PENDING_REVIEW
        assert result.decision_summary == DecisionSummary.UNDECIDED
        assert result.appeal_count == 0
        assert result.applicant.applicant_name == "张三"
        assert result.latest_submission is not None
        assert result.latest_submission.line_count == 2
        assert result.latest_submission.overall_level == RiskLevel.LOW

        repos["claim_repo"].save.assert_called_once()
        repos["submission_repo"].save.assert_called_once()
        repos["claim_line_repo"].save_batch.assert_called_once()
        risk.evaluate.assert_called_once()

    def test_empty_lines_raises_error(self):
        """无明细时创建失败。"""
        repos = _with_claim_line_repo(_mock_repos())
        risk = _mock_risk_module()

        with pytest.raises(ClaimError, match="至少需要一条"):
            create_claim(
                applicant=ApplicantSummary(applicant_name="张三"),
                source_claim_no=None,
                created_by="OP001",
                lines=[],
                risk=risk,
                **repos,
            )

    def test_risk_high_triggers_focus_line(self):
        """高风险明细自动标记为重点关注。"""
        repos = _with_claim_line_repo(_mock_repos())

        def high_risk_eval(_, line_inputs):
            risk_result = RiskResult(
                overall_score=90,
                overall_level=RiskLevel.HIGH,
                review_priority=ReviewPriority.IMMEDIATE,
                summary="高风险",
            )
            line_results = [
                LineRiskResult(
                    line_score=90,
                    line_level=RiskLevel.HIGH,
                    reason_summary="金额异常",
                )
                for _ in line_inputs
            ]
            return risk_result, line_results

        risk = Mock(evaluate=Mock(side_effect=high_risk_eval))
        lines = [ClaimLineCreate(sub_amt=99999)]

        result = create_claim(
            applicant=ApplicantSummary(applicant_name="李四"),
            source_claim_no=None,
            created_by="OP001",
            lines=lines,
            risk=risk,
            **repos,
        )

        assert result.latest_submission.overall_level == RiskLevel.HIGH


# ── resubmit_claim 测试 ──────────────────────────────────


class TestResubmitClaim:
    def test_resubmit_creates_new_submission(self):
        """补件 → 新 Submission + appeal_count 递增。"""
        claim = Claim(
            claim_id="C_001",
            claim_no="C_001",
            applicant=ApplicantSummary(applicant_name="张三"),
            process_status=ProcessStatus.PENDING_RESUBMISSION,
            decision_summary=DecisionSummary.ALL_REJECTED,
            payment_status=PaymentStatus.NOT_APPLICABLE,
            appeal_count=1,
            latest_submission=None,
            submission_history=[],
        )
        repos = _with_claim_line_repo(_mock_repos())
        repos["claim_repo"].get = Mock(return_value=claim)
        repos["submission_repo"].find_by_claim = Mock(
            return_value=[
                Submission(
                    submission_id="S_001",
                    claim_id="C_001",
                    submission_no=1,
                    created_at=datetime.now(),
                    line_count=1,
                    lines=[],
                )
            ]
        )
        risk = _mock_risk_module()

        result = resubmit_claim(
            claim_id="C_001",
            created_by="OP001",
            lines=[ClaimLineCreate(sub_amt=150)],
            risk=risk,
            **repos,
        )

        assert result.submission_no == 2
        assert result.claim_id == "C_001"
        assert claim.process_status == ProcessStatus.PENDING_REVIEW
        assert claim.appeal_count == 1

    def test_not_in_resubmission_state_raises_error(self):
        """非待补件状态不可补件。"""
        claim = Claim(
            claim_id="C_001",
            claim_no="C_001",
            applicant=ApplicantSummary(applicant_name="张三"),
            process_status=ProcessStatus.COMPLETED,
            decision_summary=DecisionSummary.ALL_APPROVED,
            payment_status=PaymentStatus.PAID,
            appeal_count=0,
        )
        repos = _with_claim_line_repo(_mock_repos())
        repos["claim_repo"].get = Mock(return_value=claim)
        risk = _mock_risk_module()

        with pytest.raises(ClaimError, match="不允许补件"):
            resubmit_claim(
                claim_id="C_001",
                created_by="OP001",
                lines=[ClaimLineCreate(sub_amt=100)],
                risk=risk,
                **repos,
            )


# ── get_claim_detail 测试 ────────────────────────────────


class TestGetClaimDetail:
    def test_populates_submission_history(self):
        """详情查询：填充提交历史和审核结果。"""
        claim = Claim(
            claim_id="C_001",
            claim_no="C_001",
            applicant=ApplicantSummary(applicant_name="张三"),
            process_status=ProcessStatus.COMPLETED,
            decision_summary=DecisionSummary.ALL_APPROVED,
            payment_status=PaymentStatus.PAID,
            appeal_count=0,
        )
        submissions = [
            Submission(
                submission_id="S_001",
                claim_id="C_001",
                submission_no=1,
                created_at=datetime.now(),
                line_count=2,
                lines=[],
            )
        ]
        repos = _with_review_repo(_mock_repos())
        repos["claim_repo"].get = Mock(return_value=claim)
        repos["submission_repo"].find_by_claim = Mock(return_value=submissions)

        result = get_claim_detail(claim_id="C_001", **repos)

        assert len(result.submission_history) == 1
        assert result.submission_history[0].submission_no == 1
        assert result.latest_submission is not None
        assert result.latest_submission.submission_no == 1

    def test_not_found_raises_error(self):
        """不存在的案件。"""
        repos = _with_review_repo(_mock_repos())

        with pytest.raises(ClaimError, match="不存在"):
            get_claim_detail(claim_id="NONEXISTENT", **repos)
