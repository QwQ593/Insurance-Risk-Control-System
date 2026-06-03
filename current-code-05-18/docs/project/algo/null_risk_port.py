"""风险模块空实现模板

算法组可复制此文件作为起点，将 NullRiskPort 替换为 RealRiskPort，
在 evaluate() 中实现你们的模型逻辑。

环境: Python ≥ 3.11，依赖 pydantic
"""

from enums import ReviewPriority, RiskLevel
from risk_types import LineRiskResult, RiskResult
from risk_input_types import ClaimLineRiskInput, ClaimRiskInput


class NullRiskPort:
    """风险模块空实现——当前后端使用的占位符。

    始终返回 LOW 风险，无规则命中。算法组交付后将被替换。
    """

    def evaluate(
        self,
        claim_input: ClaimRiskInput,
        line_inputs: list[ClaimLineRiskInput],
    ) -> tuple[RiskResult, list[LineRiskResult]]:
        """评估一次提交的风险（算法组需在此实现真实逻辑）。"""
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
