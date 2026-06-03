"""Types 层 - 支付类型

定义 PaymentInfo：案件支付结果信息。
支付结果仍然保留在整单层，只针对当前提交下通过的明细金额进行汇总处理。

依赖: enums
"""

from pydantic import BaseModel, Field

from .enums import PaymentStatus


class PaymentInfo(BaseModel):
    """支付结果信息——挂载在整单层。"""

    claim_id: str = Field(description="案件主键")
    payment_status: PaymentStatus = Field(description="支付状态")
    payment_amount: float | None = Field(default=None, description="支付金额")
    payment_reference: str | None = Field(default=None, description="模拟支付流水号")
    processed_at: str | None = Field(default=None, description="最近一次支付处理时间")
    failure_reason: str | None = Field(default=None, description="支付失败原因")
