"""Types 层 - 审核类型

定义 ReviewBatch：一次审核批次，记录谁在何时对哪个提交版本做了裁决。
定义 ReviewLineDecision：审核批次下对每条明细的裁决结果和理由。

依赖: enums
"""

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from .enums import LineDecision, ReviewBatchResult


class ReviewLineDecision(BaseModel):
    """明细裁决结果——审核人员对单条明细的裁决。"""

    line_id: str = Field(description="被裁决的明细标识")
    line_decision: LineDecision = Field(description="明细裁决结果：AC 通过 / RJ 拒付")
    reject_reason: str | None = Field(
        default=None, description="当 line_decision=RJ 时填写的拒付理由"
    )
    evidence_note: str | None = Field(
        default=None, description="当前明细的补充证据说明"
    )

    @model_validator(mode="after")
    def _check_reject_reason(self) -> "ReviewLineDecision":
        if self.line_decision == LineDecision.RJ and not self.reject_reason:
            raise ValueError("拒付决策必须填写 reject_reason")
        return self


class ReviewEvidence(BaseModel):
    """审核引用的证据信息。"""

    referenced_rule_codes: list[str] = Field(
        default_factory=list, description="审核时引用的规则码列表"
    )
    referenced_line_ids: list[str] = Field(
        default_factory=list, description="审核时引用的重点明细标识列表"
    )
    note: str | None = Field(default=None, description="审核补充说明")


class ReviewBatch(BaseModel):
    """审核批次——一次审核操作的完整记录。

    审核仍然围绕案件和提交版本展开，但真正提交的是一组明细裁决结果。
    系统根据这组明细裁决自动汇总 submission 的结果摘要、案件流程状态和支付处理范围。
    """

    review_id: str = Field(description="审核记录主键")
    claim_id: str = Field(description="案件主键")
    submission_id: str = Field(description="对应提交版本主键")
    reviewer_id: str = Field(description="审核人员标识")
    reviewer_name: str | None = Field(default=None, description="审核人员姓名")
    review_result: ReviewBatchResult = Field(
        description="审核批次汇总结果，由本次提交下全部明细裁决自动汇总"
    )
    review_reason: str | None = Field(default=None, description="本次审核批次说明")
    review_time: datetime = Field(description="审核时间")
    evidence: ReviewEvidence | None = Field(
        default=None, description="审核引用的证据信息"
    )
    line_reviews: list[ReviewLineDecision] = Field(
        default_factory=list, description="本次审核中提交的明细裁决结果列表"
    )


class SubmitReviewRequest(BaseModel):
    """审核提交的输入——前端审核页面向后端提交的明细裁决列表。

    系统根据这组裁决自动汇总结果、驱动状态机、触发支付和通知。
    审核人员身份由 Runtime 层从 session 获取后传入 Service，不在此处暴露。
    """

    claim_id: str = Field(description="案件主键")
    submission_id: str = Field(description="审核针对的提交版本主键")
    line_reviews: list[ReviewLineDecision] = Field(
        min_length=1, description="本次提交下的明细裁决结果列表"
    )
    review_note: str | None = Field(default=None, description="本次审核批次说明")
    evidence: ReviewEvidence | None = Field(
        default=None, description="审核引用的证据信息"
    )
