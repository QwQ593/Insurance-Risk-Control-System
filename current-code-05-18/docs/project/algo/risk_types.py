"""Types 层 - 风险模块输出类型（参考用）

定义算法 evaluate() 需要返回的结构。
算法组可以按需增减字段。

依赖: enums
"""

from pydantic import BaseModel, Field

from enums import ModelResultType, ReviewPriority, RiskLevel, RuleTargetLevel, HitRuleSeverity


class HitRule(BaseModel):
    """规则命中记录。"""

    rule_code: str = Field(description="规则编码")
    rule_name: str = Field(description="规则名称")
    severity: HitRuleSeverity | None = Field(
        default=None, description="风险严重程度"
    )
    message: str | None = Field(default=None, description="命中说明")
    target_level: RuleTargetLevel | None = Field(
        default=None, description="规则作用层级：claim/line"
    )
    matched_line_ids: list[str] = Field(
        default_factory=list, description="命中的明细标识列表"
    )
    reason: str | None = Field(default=None, description="命中原因")
    score: float | None = Field(default=None, description="单规则评分")


class FocusLine(BaseModel):
    """重点关注明细——需要审核人员特别注意的明细。"""

    line_id: str = Field(description="明细标识")
    focus_reason: str = Field(description="关注原因")
    related_rule_codes: list[str] = Field(
        default_factory=list, description="关联规则编码列表"
    )


class ModelResult(BaseModel):
    """单个模型/规则的执行结果记录。"""

    model_code: str = Field(description="模型/规则编码")
    model_name: str = Field(description="模型/规则中文名称")
    model_version: str | None = Field(default=None, description="模型版本")
    result_type: ModelResultType = Field(description="结果类型")
    target_level: RuleTargetLevel | None = Field(
        default=None, description="作用层级"
    )
    score: float | None = Field(default=None, description="输出分数")
    risk_level: RiskLevel | None = Field(default=None, description="风险等级")
    confidence: float | None = Field(default=None, description="置信度")
    description: str | None = Field(default=None, description="结果描述")
    result_time: str | None = Field(default=None, description="结果生成时间")


class LineRiskResult(BaseModel):
    """明细级风险结果——与输入的 line_inputs 一一对应。"""

    line_score: float = Field(description="该明细的风险评分")
    line_level: RiskLevel = Field(description="该明细的风险等级")
    reason_summary: str = Field(
        default="", description="该明细的风险原因摘要"
    )
    hit_rules: list[HitRule] | None = Field(
        default=None, description="该明细命中的规则列表"
    )
    classifier_score: float | None = Field(
        default=None, description="分类器评分"
    )
    classifier_level: str | None = Field(
        default=None, description="分类器风险等级"
    )


class RiskResult(BaseModel):
    """提交级综合风险结果。"""

    overall_score: float = Field(description="综合评分")
    overall_level: RiskLevel = Field(description="综合风险等级")
    review_priority: ReviewPriority = Field(
        default=ReviewPriority.NORMAL, description="复核优先级"
    )
    summary: str = Field(default="", description="风险评估摘要")
    model_results: list[ModelResult] = Field(
        default_factory=list, description="模型/规则执行结果明细"
    )
    hit_rules: list[HitRule] = Field(
        default_factory=list, description="命中的全部规则列表"
    )
    focus_lines: list[FocusLine] = Field(
        default_factory=list, description="需要重点关注的明细列表"
    )
