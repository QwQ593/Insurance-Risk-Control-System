"""Types 层 - 风险模块输入类型（参考用）

当前后端定义的输入结构仅供参考。算法组应自行定义需要的字段，
后端收到字段说明后会据此调整。
"""

from pydantic import BaseModel, Field


class ClaimRiskInput(BaseModel):
    """案件级风控输入——当前后端提供的字段。

    算法组可增减字段，交付时附带字段说明即可。
    """

    claim_id: str = Field(description="案件主键")
    source_claim_no: str | None = Field(default=None, description="来源整单号")
    submission_no: int = Field(description="提交版本序号")
    member_type: str | None = Field(default=None, description="申请人责任/会员类型")
    created_at: str | None = Field(default=None, description="提交时间")


class ClaimLineRiskInput(BaseModel):
    """明细级风控输入——当前后端提供的字段。

    算法组可增减字段，交付时附带字段说明即可。
    """

    line_id: str = Field(description="明细标识，用于结果回挂")

    # 金额类
    sub_amt: float = Field(description="申报金额")
    owner_pay_amt: float | None = Field(default=None, description="自付金额")
    social_pay_amt: float | None = Field(default=None, description="社保支付金额")
    third_party_pay_amt: float | None = Field(default=None, description="第三方支付金额")

    # 医疗类
    diag_code: str | None = Field(default=None, description="诊断编码")
    prov_code: str | None = Field(default=None, description="医疗机构编码")
    prov_level: str | None = Field(default=None, description="医疗机构等级")

    # 身份/责任类
    ben_type: str | None = Field(default=None, description="责任类型")

    # 时间类
    incur_date_from: str | None = Field(default=None, description="费用发生开始日期")
    incur_date_to: str | None = Field(default=None, description="费用发生结束日期")

    # 规则类
    rule_codes: list[str] = Field(
        default_factory=list, description="已拆分的规则码列表"
    )
