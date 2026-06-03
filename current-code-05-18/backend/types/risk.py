"""Types 层 - 风险结果类型

定义风险识别模块输出的核心数据结构：
行级风险结果 (LineRiskResult)、提交级综合风险结果 (RiskResult)、
以及命中的规则 (HitRule)、重点关注明细 (FocusLine)、单算法结果 (ModelResult)。

依赖: enums
"""

from pydantic import BaseModel, Field

from .enums import (
    HitRuleSeverity,
    ModelResultType,
    ReviewPriority,
    RiskLevel,
    RuleTargetLevel,
)


class HitRule(BaseModel):
    """命中的单条规则。"""

    rule_code: str = Field(description="规则编码")
    rule_name: str = Field(description="规则名称")
    severity: HitRuleSeverity | None = Field(
        default=None, description="风险严重程度：提示/关注/高风险"
    )
    target_level: RuleTargetLevel | None = Field(
        default=None, description="规则作用层级：claim/line"
    )
    matched_line_ids: list[str] = Field(
        default_factory=list, description="命中的重点明细标识列表"
    )
    message: str | None = Field(default=None, description="面向审核人员的简短解释")


class FocusLine(BaseModel):
    """风险识别标记的重点关注明细。"""

    line_id: str = Field(description="对应 ClaimLine.line_id")
    reason: str = Field(description="重点关注原因")
    score: float | None = Field(
        default=None, description="该明细的风险分值或优先级分值"
    )
    related_rule_codes: list[str] = Field(
        default_factory=list, description="关联规则码列表"
    )


class ModelResult(BaseModel):
    """单个算法或规则引擎的评估结果。"""

    model_code: str = Field(description="模型或规则引擎编码")
    model_name: str = Field(description="模型或规则引擎名称")
    model_version: str | None = Field(default=None, description="模型版本")
    result_type: ModelResultType = Field(description="结果类型")
    target_level: RuleTargetLevel | None = Field(
        default=None, description="结果作用层级：claim/line"
    )
    score: float | None = Field(default=None, description="模型分值")
    risk_level: RiskLevel | None = Field(default=None, description="风险等级")
    confidence: float | None = Field(
        default=None, ge=0, le=1, description="置信度，0 到 1"
    )
    summary: str | None = Field(default=None, description="单模型结果解释")
    result_time: str | None = Field(default=None, description="结果生成时间")


class LineRiskResult(BaseModel):
    """行级风险结果——单条费用明细的风险评估输出。

    采用"轻量模型版"半暴露策略：展示审核解释所需信息，但不暴露模型内部细节。
    """

    line_score: float = Field(description="行级综合风险分数")
    line_level: RiskLevel = Field(description="行级风险等级")
    reason_summary: str = Field(description="面向审核人员的一句话明细风险解释")
    hit_rules: list[HitRule] = Field(
        default_factory=list, description="当前明细命中的规则列表"
    )
    classifier_score: float | None = Field(
        default=None, description="分类模型侧的轻量分数输出"
    )
    classifier_level: RiskLevel | None = Field(
        default=None, description="分类模型侧的风险等级"
    )


class RiskResult(BaseModel):
    """提交级综合风险结果——一次 Submission 的多算法汇总评估。

    由全部明细的行级结果混合汇总得到，不是独立的单模型输出。
    """

    overall_score: float = Field(description="综合风险分数")
    overall_level: RiskLevel = Field(description="综合风险等级")
    review_priority: ReviewPriority = Field(description="建议复核优先级")
    summary: str = Field(description="面向业务人员的一句话综合解释")
    model_results: list[ModelResult] = Field(
        default_factory=list, description="多算法或规则引擎结果列表"
    )
    hit_rules: list[HitRule] = Field(default_factory=list, description="命中的规则列表")
    focus_lines: list[FocusLine] = Field(
        default_factory=list, description="重点关注明细列表"
    )
