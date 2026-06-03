"""Repo 层 — SQLNotificationRepo 集成测试。"""

from backend.repo.impl import SQLNotificationRepo
from backend.types.claim import Claim
from backend.types.enums import NotificationStatus
from backend.types.notification import NotificationRecord


class TestSQLNotificationRepo:
    def test_save_and_find_by_claim(self, session):
        repo = SQLNotificationRepo(session)
        notification = NotificationRecord(
            notification_id="N_TEST",
            claim_id="C_TEST",
            channel="站内消息",
            status=NotificationStatus.SUCCESS,
            content_summary="测试通知",
            created_at="2026-05-01T00:00:00",
        )
        saved = repo.save(notification)
        assert saved.notification_id == "N_TEST"
        assert saved.claim_id == "C_TEST"

        records = repo.find_by_claim("C_TEST")
        assert len(records) == 1
        assert records[0].content_summary == "测试通知"

    def test_find_by_claim_empty_returns_empty_list(self, session):
        repo = SQLNotificationRepo(session)
        assert repo.find_by_claim("nonexistent") == []

    def test_find_by_claim_ordered_by_time_desc(self, session):
        repo = SQLNotificationRepo(session)
        for i, ts in enumerate(
            ["2026-05-01T00:00:00", "2026-05-02T00:00:00", "2026-05-03T00:00:00"]
        ):
            repo.save(
                NotificationRecord(
                    notification_id=f"N_{i}",
                    claim_id="C_MULTI",
                    channel="站内消息",
                    status=NotificationStatus.SUCCESS,
                    content_summary=f"通知{i}",
                    created_at=ts,
                )
            )

        records = repo.find_by_claim("C_MULTI")
        assert len(records) == 3
        # 时间倒序
        assert records[0].notification_id == "N_2"
        assert records[2].notification_id == "N_0"

    def test_save_without_claim_id_raises(self, session):
        repo = SQLNotificationRepo(session)
        notification = NotificationRecord(
            notification_id="N_EMPTY",
            claim_id="",
            channel="站内消息",
            status=NotificationStatus.SUCCESS,
            content_summary="",
            created_at="2026-05-01T00:00:00",
        )
        import pytest

        with pytest.raises(ValueError, match="claim_id"):
            repo.save(notification)
