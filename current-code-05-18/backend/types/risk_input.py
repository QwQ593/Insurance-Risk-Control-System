"""Types 层 - 风险模块输入类型

定义风险识别模块的输入契约——从 Claim 和 ClaimLine 中提取的字段子集。

对照《算法模块说明》§4 字段识别原则：
  优先使用拒赔前就能知道的字段，明确排除结案后才出现的数据（防泄漏）。
  白名单字段在此类型中显式声明；黑名单字段 (APP_AMT, PAY_AMT_USD, RECHARGE_AMT 等)
  则根本不存在于此类型中——用类型系统强制隔离，而非靠文档约定。

依赖: 无（仅使用 Python 内置类型 + Pydantic）
"""

from pydantic import BaseModel, Field


class ClaimRiskInput(BaseModel):
    """案件级风控输入——算法模块评估一次提交时需要的上下文信息。

    包含整单标识和申请人基础信息，用于辅助规则判断和汇总统计。
    """

    claim_id: str = Field(description="案件主键")
    source_claim_no: str | None = Field(
        default=None, description="来源整单号，对应 CL_NO"
    )
    submission_no: int = Field(description="提交版本序号")
    member_type: str | None = Field(
        default=None, description="申请人责任/会员类型，对应 MBR_TYPE"
    )
    created_at: str | None = Field(default=None, description="提交时间")


class ClaimLineRiskInput(BaseModel):
    """明细级风控输入——算法模块对单条费用明细可使用的字段子集。

    === 白名单字段（可安全用于风险评估） ===

    身份和责任类:  MBR_TYPE → 由 ClaimRiskInput.member_type 承载
                   BEN_TYPE → ben_type
    医疗类:        DIAG_CODE → diag_code
                   PROV_CODE → prov_code
                   PROV_LEVEL → prov_level
    金额类:        SUB_AMT → sub_amt
                   CL_OWNER_PAY_AMT → owner_pay_amt
                   CL_SOCIAL_PAY_AMT → social_pay_amt
                   CL_THIRD_PARTY_PAY_AMT → third_party_pay_amt
    时间类:        INCUR_DATE_FROM → incur_date_from
                   INCUR_DATE_TO → incur_date_to
    规则类:        CODES / RJ_CODE_LIST → rule_codes (已拆分)

    === 黑名单字段（不存在于本类型中） ===

    APP_AMT, PAY_AMT_USD, RECHARGE_AMT, 以及任何结案后才补全的赔付结果字段。
    这些字段不会出现在此类型声明中，编译期即可杜绝向风险模块泄漏。
    """

    line_id: str = Field(description="明细标识，用于将行级结果挂回对应的 ClaimLine")

    # 金额类
    sub_amt: float = Field(description="申报金额，对应 SUB_AMT")
    owner_pay_amt: float | None = Field(
        default=None, description="自付金额，对应 CL_OWNER_PAY_AMT"
    )
    social_pay_amt: float | None = Field(
        default=None, description="社保支付金额，对应 CL_SOCIAL_PAY_AMT"
    )
    third_party_pay_amt: float | None = Field(
        default=None, description="第三方支付金额，对应 CL_THIRD_PARTY_PAY_AMT"
    )

    # 医疗类
    diag_code: str | None = Field(default=None, description="诊断编码，对应 DIAG_CODE")
    prov_code: str | None = Field(
        default=None, description="医疗机构编码，对应 PROV_CODE"
    )
    prov_level: str | None = Field(
        default=None, description="医疗机构等级，对应 PROV_LEVEL"
    )
    prov_dept: str | None = Field(
        default=None, description="医院科室，对应 PROV_DEPT"
    )

    # 身份/责任类
    ben_type: str | None = Field(default=None, description="责任类型，对应 BEN_TYPE")

    # 保险业务类
    ben_head: str | None = Field(
        default=None, description="福利项目，对应 BEN_HEAD"
    )
    ben_head_type: str | None = Field(
        default=None, description="福利项目类型，对应 BEN_HEAD_TYPE"
    )
    kind_code: str | None = Field(
        default=None, description="险种代码，对应 KIND_CODE"
    )
    scma_oid_prod_type: str | None = Field(
        default=None, description="产品类型，对应 SCMA_OID_PROD_TYPE"
    )
    scma_oid_country_treatment: str | None = Field(
        default=None, description="治疗国家，对应 SCMA_OID_COUNTRY_TREATMENT"
    )

    # 时间类
    incur_date_from: str | None = Field(
        default=None, description="费用发生开始日期，对应 INCUR_DATE_FROM"
    )
    incur_date_to: str | None = Field(
        default=None, description="费用发生结束日期，对应 INCUR_DATE_TO"
    )

    # 规则类
    rule_codes: list[str] = Field(
        default_factory=list,
        description="已拆分的规则码列表，来源于 CODES / RJ_CODE_LIST",
    )
