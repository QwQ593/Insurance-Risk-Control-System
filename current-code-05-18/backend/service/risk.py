"""Service 层 — 风险模块适配

负责将领域实体转换为风险模块输入，并把输出回填到实体中。
不实现算法逻辑，只定义调用契约和数据转换。

依赖: Types, Repo (仅类型引用)
"""

from typing import Protocol

from ..types.claim import Claim
from ..types.claim_line import ClaimLine
from ..types.risk import LineRiskResult, RiskResult
from ..types.risk_input import ClaimLineRiskInput, ClaimRiskInput
from ..types.submission import Submission


class RiskEvalPort(Protocol):
    """风险模块抽象接口——Service 层只依赖此契约。

    具体实现可以是本地算法调用、HTTP 调用或 Mock。
    """

    def evaluate(
        self,
        claim_input: ClaimRiskInput,
        line_inputs: list[ClaimLineRiskInput],
    ) -> tuple[RiskResult, list[LineRiskResult]]:
        """评估一次提交的风险。

        返回提交级综合结果和每条明细的行级结果（按输入顺序一一对应）。
        """
        ...


def evaluate_submission_risk(
    risk: RiskEvalPort,
    *,
    claim: Claim,
    submission: Submission,
    lines: list[ClaimLine],
) -> tuple[RiskResult, list[LineRiskResult]]:
    """从领域实体中提取风控输入，调用风险模块，返回结构化结果。

    此函数只做"提取 → 调用 → 返回"三件事，不修改入参实体。
    风险结果由调用方决定如何回填。
    """
    claim_input = ClaimRiskInput(
        claim_id=claim.claim_id,
        source_claim_no=claim.source_claim_no,
        submission_no=submission.submission_no,
        member_type=claim.applicant.member_type,
        created_at=submission.created_at.isoformat(),
    )
    line_inputs = [
        ClaimLineRiskInput(
            line_id=line.line_id,
            sub_amt=line.sub_amt,
            owner_pay_amt=line.owner_pay_amt,
            social_pay_amt=line.social_pay_amt,
            third_party_pay_amt=line.third_party_pay_amt,
            diag_code=line.diag_code,
            prov_code=line.prov_code,
            prov_level=line.prov_level,
            prov_dept=line.prov_dept,
            ben_type=line.ben_type,
            ben_head=line.ben_head,
            ben_head_type=line.ben_head_type,
            kind_code=line.kind_code,
            scma_oid_prod_type=line.scma_oid_prod_type,
            scma_oid_country_treatment=line.scma_oid_country_treatment,
            incur_date_from=line.incur_date_from,
            incur_date_to=line.incur_date_to,
            rule_codes=line.rule_codes,
        )
        for line in lines
    ]
    return risk.evaluate(claim_input, line_inputs)
