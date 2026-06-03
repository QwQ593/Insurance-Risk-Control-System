"""Types 层 - 通知类型

定义 NotificationRecord：审批结果和支付结果的通知记录。
通知不拆分明细，挂在整单层发送。

依赖: enums
"""

from pydantic import BaseModel, Field

from .enums import NotificationStatus


class NotificationRecord(BaseModel):
    """通知记录——系统发送给申请人的结果通知。"""

    notification_id: str = Field(description="通知记录主键")
    claim_id: str | None = Field(default=None, description="关联案件主键")
    channel: str = Field(description="通知渠道：短信/邮件/站内消息")
    status: NotificationStatus = Field(description="通知发送状态")
    content_summary: str | None = Field(default=None, description="通知内容摘要")
    created_at: str = Field(description="创建时间")
    sent_at: str | None = Field(default=None, description="发送时间")
