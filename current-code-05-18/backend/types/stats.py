"""Types 层 - 看板统计类型

定义 DashboardSummary：管理看板核心指标卡片的返回值类型。

依赖: 无（纯 Pydantic 声明，数值字段不引用枚举）
"""

from pydantic import BaseModel, Field


class DashboardSummary(BaseModel):
    """管理看板核心指标卡片。"""

    total_claims: int = Field(description="案件总数")
    pending_review_claims: int = Field(description="待审核案件数")
    terminated_claims: int = Field(default=0, description="已终结案件数")
    high_risk_claims: int = Field(description="高风险案件数")
    first_reject_rate: float = Field(default=0.0, description="初次拒绝率")
    approval_rate: float = Field(default=0.0, description="总体通过率")
    terminated_rate: float = Field(default=0.0, description="终结率")
    payment_success_rate: float = Field(default=0.0, description="支付成功率")
    paid_claims: int = Field(default=0, description="已支付案件数")
    payment_failed_claims: int = Field(default=0, description="支付失败案件数")
