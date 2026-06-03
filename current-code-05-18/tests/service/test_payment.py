"""Service 层 — 支付模块单元测试。"""

from unittest.mock import Mock

import pytest

from backend.service.payment import PaymentError, process_payment
from backend.types.claim import ApplicantSummary, Claim
from backend.types.claim_line import ClaimLine
from backend.types.enums import (
    DecisionSummary,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
)


def make_claim(**overrides) -> Claim:
    defaults = {
        "claim_id": "C_001",
        "claim_no": "C_001",
        "applicant": ApplicantSummary(applicant_name="测试"),
        "process_status": ProcessStatus.APPROVED,
        "decision_summary": DecisionSummary.ALL_APPROVED,
        "payment_status": PaymentStatus.PAYING,
    }
    return Claim(**(defaults | overrides))


def make_line(line_id: str, sub_amt: float, status: LineStatus) -> ClaimLine:
    return ClaimLine(line_id=line_id, sub_amt=sub_amt, line_status=status)


class TestProcessPayment:
    def test_sums_passed_lines_and_updates_claim(self):
        """通过明细金额汇总 → 生成支付记录 → 案件标记已完成。"""
        claim = make_claim()
        lines = [
            make_line("L1", 100, LineStatus.AC),
            make_line("L2", 200, LineStatus.AC),
            make_line("L3", 50, LineStatus.RJ),
        ]
        payment_repo = Mock(save=Mock())
        claim_repo = Mock(get=Mock(return_value=claim), save=Mock())
        claim_line_repo = Mock(find_by_submission=Mock(return_value=lines))

        result = process_payment(
            claim_repo=claim_repo,
            claim_line_repo=claim_line_repo,
            payment_repo=payment_repo,
            claim_id="C_001",
            submission_id="S_001",
        )

        assert result.payment_amount == 300
        assert result.payment_status == PaymentStatus.PAID
        assert claim.process_status == ProcessStatus.COMPLETED
        assert claim.payment_status == PaymentStatus.PAID
        payment_repo.save.assert_called_once()

    def test_no_passed_lines_raises_error(self):
        """无通过明细时拒绝支付。"""
        claim = make_claim()
        lines = [
            make_line("L1", 100, LineStatus.RJ),
            make_line("L2", 200, LineStatus.PD),
        ]
        payment_repo = Mock(save=Mock())
        claim_repo = Mock(get=Mock(return_value=claim))
        claim_line_repo = Mock(find_by_submission=Mock(return_value=lines))

        with pytest.raises(PaymentError, match="没有通过的明细"):
            process_payment(
                claim_repo=claim_repo,
                claim_line_repo=claim_line_repo,
                payment_repo=payment_repo,
                claim_id="C_001",
                submission_id="S_001",
            )

    def test_claim_not_found_raises_error(self):
        claim_repo = Mock(get=Mock(return_value=None))

        with pytest.raises(PaymentError, match="不存在"):
            process_payment(
                claim_repo=claim_repo,
                claim_line_repo=Mock(),
                payment_repo=Mock(),
                claim_id="NONEXISTENT",
                submission_id="S_001",
            )
