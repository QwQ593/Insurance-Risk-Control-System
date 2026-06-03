"""风险模块接入示意

展示后端如何调用算法组交付的 evaluate() 方法。
算法组不需要修改此文件，仅供参考。
"""

from typing import Protocol


class RiskEvalPort(Protocol):
    """风险模块抽象接口——算法组的实现必须满足此签名。"""

    def evaluate(
        self,
        claim_input,
        line_inputs: list,
    ) -> tuple:
        """评估一次提交的风险。

        参数:
            claim_input:  整单级输入对象
            line_inputs:  明细级输入对象列表

        返回:
            (整单级结果, 明细级结果列表)
            - 明细结果必须与输入等长且一一对应
        """
        ...


def evaluate_submission_risk(
    risk: RiskEvalPort,
    *,
    claim,
    submission,
    lines: list,
) -> tuple:
    """后端调用入口——从领域实体提取字段后调用算法模块。

    后端会在调用前将领域对象（Claim、Submission、ClaimLine）转换为
    算法组定义的输入对象，调用 evaluate()，然后回收结果。
    """
    # 后端在此提取字段 → 构造 claim_input 和 line_inputs
    # 然后调用 risk.evaluate(claim_input, line_inputs)
    # 这一部分是后端职责，算法组无需关心
    ...
