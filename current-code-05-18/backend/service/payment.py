"""Service 层 — 模拟支付

对审核通过的明细金额汇总后执行模拟支付，更新案件状态。

依赖: Types, Repo
"""

from datetime import datetime

from ..config.utils import generate_id
from ..repo.interfaces import ClaimLineRepo, ClaimRepo, PaymentRepo
from ..types.enums import LineStatus, PaymentStatus, ProcessStatus
from ..types.payment import PaymentInfo


class PaymentError(Exception):
    """支付流程中的业务异常。"""

    def __init__(self, message: str, code: str = "PAYMENT_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


def process_payment(
    claim_repo: ClaimRepo,
    claim_line_repo: ClaimLineRepo,
    payment_repo: PaymentRepo,
    *,
    claim_id: str,
    submission_id: str,
) -> PaymentInfo:
    """对指定提交版本下通过的明细执行模拟支付。

    将通过的明细金额汇总，生成支付流水，更新案件状态为已完成。
    """
    claim = claim_repo.get(claim_id)
    if claim is None:
        raise PaymentError(f"案件 {claim_id} 不存在", code="CLAIM_NOT_FOUND")

    if claim.process_status != ProcessStatus.APPROVED:
        raise PaymentError(
            f"案件 {claim_id} 状态为 {claim.process_status.value}，需先审核通过",
            code="INVALID_STATUS",
        )

    lines = claim_line_repo.find_by_submission(submission_id)
    passed_lines = [line for line in lines if line.line_status == LineStatus.AC]

    if not passed_lines:
        raise PaymentError(
            f"提交 {submission_id} 下没有通过的明细，无法执行支付",
            code="NO_PASSED_LINES",
        )

    total_amount = sum(line.sub_amt for line in passed_lines)

    payment = PaymentInfo(
        claim_id=claim_id,
        payment_status=PaymentStatus.PAID,
        payment_amount=total_amount,
        payment_reference=generate_id("PAY"),
        processed_at=datetime.now().isoformat(),
    )
    payment_repo.save(payment)

    claim.payment_status = PaymentStatus.PAID
    claim.process_status = ProcessStatus.COMPLETED
    claim_repo.save(claim)

    return payment
