"""Service 层 — 通知模块单元测试。"""

from unittest.mock import Mock

from backend.service.notification import send_notification
from backend.types.claim import ApplicantSummary, Claim
from backend.types.enums import (
    DecisionSummary,
    PaymentStatus,
    ProcessStatus,
)


def make_claim(claim_no: str = "C_001") -> Claim:
    return Claim(
        claim_id=claim_no,
        claim_no=claim_no,
        applicant=ApplicantSummary(applicant_name="张三"),
        process_status=ProcessStatus.COMPLETED,
        decision_summary=DecisionSummary.ALL_APPROVED,
        payment_status=PaymentStatus.PAID,
    )


class TestSendNotification:
    def test_creates_notification_record(self):
        claim = make_claim()
        notification_repo = Mock(save=Mock())

        result = send_notification(
            notification_repo=notification_repo,
            claim=claim,
            event_type="审核完成",
            detail="全部通过",
        )

        assert result.channel == "站内消息"
        assert "审核完成" in result.content_summary
        assert "全部通过" in result.content_summary
        notification_repo.save.assert_called_once_with(result)

    def test_works_without_detail(self):
        claim = make_claim()
        notification_repo = Mock(save=Mock())

        result = send_notification(
            notification_repo=notification_repo,
            claim=claim,
            event_type="支付完成",
        )

        assert "支付完成" in result.content_summary
