"""Service 层 — 风险模块适配器

提供 RiskEvalPort 的生产级默认实现。

依赖: Types
"""

from ..types.enums import ReviewPriority, RiskLevel
from ..types.risk import LineRiskResult, RiskResult
from ..types.risk_input import ClaimLineRiskInput, ClaimRiskInput


class NullRiskPort:
    """风险模块的空实现——默认返回 LOW 风险，不命中任何规则。

    用于本地开发或尚未接入真实风险模型的场景。
    实现 RiskEvalPort 协议，可替换为真实算法调用。
    """

    def evaluate(
        self,
        claim_input: ClaimRiskInput,
        line_inputs: list[ClaimLineRiskInput],
    ) -> tuple[RiskResult, list[LineRiskResult]]:
        risk_result = RiskResult(
            overall_score=0,
            overall_level=RiskLevel.LOW,
            review_priority=ReviewPriority.NORMAL,
            summary="未接入真实风险模型",
        )
        line_results = [
            LineRiskResult(
                line_score=0,
                line_level=RiskLevel.LOW,
                reason_summary="未接入真实风险模型",
            )
            for _ in line_inputs
        ]
        return risk_result, line_results
