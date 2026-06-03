"""Service 层 — 通知发送

审批结果和支付结果产生后，自动向申请人发送通知。
通知挂在整单层，不拆分明细。

依赖: Types, Repo
"""

from datetime import datetime

from ..config.utils import generate_id
from ..repo.interfaces import NotificationRepo
from ..types.claim import Claim
from ..types.enums import NotificationStatus
from ..types.notification import NotificationRecord


def send_notification(
    notification_repo: NotificationRepo,
    *,
    claim: Claim,
    event_type: str,
    detail: str | None = None,
) -> NotificationRecord:
    """创建并发送一条通知记录。

    event_type 示例："审核完成"、"支付完成"、"补件提醒"
    """
    content_parts = [f"案件 {claim.claim_no}：{event_type}"]
    if detail:
        content_parts.append(detail)

    notification = NotificationRecord(
        notification_id=generate_id("N"),
        claim_id=claim.claim_id,
        channel="站内消息",
        status=NotificationStatus.SUCCESS,
        content_summary="；".join(content_parts),
        created_at=datetime.now().isoformat(),
    )
    notification_repo.save(notification)
    return notification
