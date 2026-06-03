"""Repo 实现 — 通知数据访问（SQLAlchemy）"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ...types.notification import NotificationRecord
from .. import models as m


class SQLNotificationRepo:
    def __init__(self, session: Session) -> None:
        super().__init__()
        self._s = session

    def find_by_claim(self, claim_id: str) -> list[NotificationRecord]:
        rows = (
            self._s.execute(
                select(m.NotificationModel)
                .where(m.NotificationModel.claim_id == claim_id)
                .order_by(m.NotificationModel.created_at.desc())
            )
            .scalars()
            .all()
        )
        return [
            NotificationRecord(
                notification_id=row.id,
                claim_id=row.claim_id,
                channel=row.channel,
                status=row.status,  # type: ignore[arg-type]
                content_summary=row.content_summary,
                created_at=row.created_at,
                sent_at=row.sent_at,
            )
            for row in rows
        ]

    def save(self, notification: NotificationRecord) -> NotificationRecord:
        if not notification.claim_id:
            raise ValueError("notification.claim_id 不能为空")
        row = m.NotificationModel(
            id=notification.notification_id,
            claim_id=notification.claim_id,
            channel=notification.channel,
            status=notification.status.value,
            content_summary=notification.content_summary,
            created_at=notification.created_at,
            sent_at=notification.sent_at,
        )
        self._s.add(row)
        self._s.flush()
        self._s.refresh(row)
        return NotificationRecord(
            notification_id=row.id,
            claim_id=row.claim_id,
            channel=row.channel,
            status=row.status,  # type: ignore[arg-type]
            content_summary=row.content_summary,
            created_at=row.created_at,
            sent_at=row.sent_at,
        )
