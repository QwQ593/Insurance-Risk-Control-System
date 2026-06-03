"""Types 层 - 费用明细类型

定义 ClaimLine：单条费用明细的完整数据结构。
定义 ClaimLineCreate：创建/补件时的明细输入形态。
明细是风险评估的基础单位和审核裁决的真正落点。

依赖: enums, risk
"""

from pydantic import BaseModel, Field

from .enums import LineStatus
from .risk import LineRiskResult


class ClaimLine(BaseModel):
    """费用明细——一次提交下的一条费用项目。

    系统中最细粒度的业务对象，承载行级风险结果和最终裁决状态。
    """

    line_id: str = Field(description="明细主键标识")
    submission_id: str | None = Field(default=None, description="所属提交版本标识")
    sub_amt: float = Field(description="申报金额", gt=0)
    line_status: LineStatus = Field(
        description="API 统一字段名，来源于真实数据字段 CL_LINE_STATUS"
    )
    line_status_text: str | None = Field(
        default=None, description="明细状态中文说明，如'通过''拒付'"
    )

    invoice_id: str | None = Field(default=None, description="发票标识")
    invoice_no: str | None = Field(default=None, description="发票编号")
    diag_code: str | None = Field(default=None, description="诊断编码")
    diag_desc: str | None = Field(default=None, description="诊断描述")
    prov_code: str | None = Field(default=None, description="医疗机构编码")
    prov_name: str | None = Field(default=None, description="医疗机构名称")
    prov_level: str | None = Field(default=None, description="医疗机构等级")
    prov_dept: str | None = Field(default=None, description="医院科室")
    ben_type: str | None = Field(default=None, description="责任类型")
    ben_head: str | None = Field(default=None, description="福利项目")
    ben_head_type: str | None = Field(default=None, description="福利项目类型")
    kind_code: str | None = Field(default=None, description="险种代码")
    scma_oid_prod_type: str | None = Field(default=None, description="产品类型")
    scma_oid_country_treatment: str | None = Field(
        default=None, description="治疗国家"
    )
    incur_date_from: str | None = Field(default=None, description="费用发生开始日期")
    incur_date_to: str | None = Field(default=None, description="费用发生结束日期")
    owner_pay_amt: float | None = Field(default=None, description="自付金额")
    social_pay_amt: float | None = Field(default=None, description="社保支付金额")
    third_party_pay_amt: float | None = Field(
        default=None, description="第三方支付金额"
    )

    rule_codes: list[str] = Field(
        default_factory=list, description="已拆分的规则码列表"
    )
    is_focus_line: bool = Field(
        default=False, description="是否被当前风险结果标记为重点关注明细"
    )
    focus_reason: str | None = Field(
        default=None, description="被标记为重点关注明细的原因摘要"
    )

    line_risk_result: LineRiskResult | None = Field(
        default=None, description="行级风险结果，由风险识别模块生成并内嵌"
    )


class ClaimLineCreate(BaseModel):
    """创建/补件时的明细输入——仅包含前端可提供的业务字段。

    不含 line_id、submission_id、line_status、风险结果等系统生成字段。
    Service 的 create_claim / resubmit 使用此类型接收外部数据，
    补齐系统字段后构造出完整的 ClaimLine。
    """

    sub_amt: float = Field(description="申报金额", gt=0)

    invoice_id: str | None = Field(default=None, description="发票标识")
    invoice_no: str | None = Field(default=None, description="发票编号")
    diag_code: str | None = Field(default=None, description="诊断编码")
    diag_desc: str | None = Field(default=None, description="诊断描述")
    prov_code: str | None = Field(default=None, description="医疗机构编码")
    prov_name: str | None = Field(default=None, description="医疗机构名称")
    prov_level: str | None = Field(default=None, description="医疗机构等级")
    prov_dept: str | None = Field(default=None, description="医院科室")
    ben_type: str | None = Field(default=None, description="责任类型")
    ben_head: str | None = Field(default=None, description="福利项目")
    ben_head_type: str | None = Field(default=None, description="福利项目类型")
    kind_code: str | None = Field(default=None, description="险种代码")
    scma_oid_prod_type: str | None = Field(default=None, description="产品类型")
    scma_oid_country_treatment: str | None = Field(
        default=None, description="治疗国家"
    )
    incur_date_from: str | None = Field(default=None, description="费用发生开始日期")
    incur_date_to: str | None = Field(default=None, description="费用发生结束日期")
    owner_pay_amt: float | None = Field(default=None, description="自付金额")
    social_pay_amt: float | None = Field(default=None, description="社保支付金额")
    third_party_pay_amt: float | None = Field(
        default=None, description="第三方支付金额"
    )

    rule_codes: list[str] = Field(
        default_factory=list, description="已拆分的规则码列表"
    )

