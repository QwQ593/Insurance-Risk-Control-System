"""Service 层 — 风险模块适配单元测试。"""

from datetime import datetime
from unittest.mock import Mock

from backend.service.risk import evaluate_submission_risk
from backend.types.claim import ApplicantSummary, Claim
from backend.types.claim_line import ClaimLine
from backend.types.enums import (
    DecisionSummary,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
    ReviewPriority,
    RiskLevel,
)
from backend.types.risk import LineRiskResult, RiskResult
from backend.types.submission import Submission


def make_claim() -> Claim:
    return Claim(
        claim_id="C_001",
        claim_no="C_001",
        applicant=ApplicantSummary(
            applicant_name="张三",
            member_type="MEMBER",
        ),
        process_status=ProcessStatus.PENDING_REVIEW,
        decision_summary=DecisionSummary.UNDECIDED,
        payment_status=PaymentStatus.NOT_APPLICABLE,
    )


def make_submission() -> Submission:
    return Submission(
        submission_id="S_001",
        claim_id="C_001",
        submission_no=1,
        created_at=datetime.now(),
        line_count=2,
        lines=[],
    )


class TestEvaluateSubmissionRisk:
    def test_extracts_input_and_returns_result(self):
        """验证字段提取正确 + 结果透传。"""
        claim = make_claim()
        submission = make_submission()
        lines = [
            ClaimLine(
                line_id="L1",
                sub_amt=100,
                line_status=LineStatus.PD,
                diag_code="J00",
                prov_code="P001",
                rule_codes=["R001"],
            ),
            ClaimLine(
                line_id="L2",
                sub_amt=200,
                line_status=LineStatus.PD,
                owner_pay_amt=50,
                ben_type="OUTPATIENT",
            ),
        ]

        expected_result = RiskResult(
            overall_score=42,
            overall_level=RiskLevel.MEDIUM,
            review_priority=ReviewPriority.PRIORITY_REVIEW,
            summary="中等风险",
        )
        expected_lines = [
            LineRiskResult(
                line_score=30, line_level=RiskLevel.MEDIUM, reason_summary="可疑"
            ),
            LineRiskResult(
                line_score=50, line_level=RiskLevel.HIGH, reason_summary="金额偏高"
            ),
        ]
        risk_mock = Mock(evaluate=Mock(return_value=(expected_result, expected_lines)))

        result, line_results = evaluate_submission_risk(
            risk_mock, claim=claim, submission=submission, lines=lines
        )

        assert result.overall_score == 42
        assert len(line_results) == 2
        assert line_results[0].line_score == 30
        assert line_results[1].line_level == RiskLevel.HIGH

        called_claim_input = risk_mock.evaluate.call_args[0][0]
        called_line_inputs = risk_mock.evaluate.call_args[0][1]

        assert called_claim_input.claim_id == "C_001"
        assert called_claim_input.submission_no == 1
        assert called_claim_input.member_type == "MEMBER"

        assert called_line_inputs[0].diag_code == "J00"
        assert called_line_inputs[0].prov_code == "P001"
        assert called_line_inputs[0].sub_amt == 100
        assert called_line_inputs[1].owner_pay_amt == 50
        assert called_line_inputs[1].ben_type == "OUTPATIENT"

    def test_risk_input_excludes_blacklisted_fields(self):
        """风控输入不包含 line_risk_result 等泄漏字段。"""
        claim = make_claim()
        submission = make_submission()
        lines = [
            ClaimLine(
                line_id="L1",
                sub_amt=100,
                line_status=LineStatus.PD,
                line_risk_result=LineRiskResult(
                    line_score=99,
                    line_level=RiskLevel.HIGH,
                    reason_summary="不应泄漏",
                ),
            )
        ]
        risk_mock = Mock(
            evaluate=Mock(
                return_value=(
                    RiskResult(
                        overall_score=0,
                        overall_level=RiskLevel.LOW,
                        review_priority=ReviewPriority.NORMAL,
                        summary="",
                    ),
                    [
                        LineRiskResult(
                            line_score=0,
                            line_level=RiskLevel.LOW,
                            reason_summary="",
                        )
                    ],
                )
            )
        )

        evaluate_submission_risk(
            risk_mock, claim=claim, submission=submission, lines=lines
        )

        called_line_input = risk_mock.evaluate.call_args[0][1][0]
        assert not hasattr(called_line_input, "line_risk_result")
