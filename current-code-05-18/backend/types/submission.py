"""Types 层 - 提交版本类型

定义 Submission：每次案件提交或补件的版本快照。
承载提交级综合风险结果和该版本下的全部明细。

依赖: enums, risk, claim_line
"""

from datetime import datetime

from pydantic import BaseModel, Field

from .claim_line import ClaimLine
from .enums import DecisionSummary, ProcessStatus, ReviewBatchResult, ReviewPriority, RiskLevel
from .risk import RiskResult


class SubmissionSummary(BaseModel):
    """提交版本摘要——用于列表页、历史版本区等轻量场景。"""

    submission_id: str = Field(description="提交版本主键")
    submission_no: int = Field(description="提交版本序号，从 1 开始递增", ge=1)
    created_at: datetime = Field(description="提交时间")
    created_by: str | None = Field(default=None, description="操作人 account_id")
    created_by_name: str | None = Field(default=None, description="操作人显示姓名")
    line_count: int = Field(description="本次提交的明细条数")
    total_amount: float | None = Field(
        default=None, description="本次提交的申报总金额（各明细 sub_amt 之和）"
    )
    overall_score: float | None = Field(
        default=None, description="本次提交的综合风险分数"
    )
    overall_level: RiskLevel | None = Field(default=None, description="综合风险等级")
    summary: str | None = Field(default=None, description="本次提交的风险一句话说明")
    review_priority: ReviewPriority | None = Field(
        default=None, description="复核优先级"
    )
    decision_summary: DecisionSummary | None = Field(
        default=None, description="本次提交汇总出的结果摘要"
    )


class SubmissionHistoryItem(SubmissionSummary):
    """提交历史版本项——在摘要基础上附加该版本的审核结果。"""

    process_status_at_submission: ProcessStatus | None = Field(
        default=None, description="该版本时的案件流程状态"
    )
    review_result: ReviewBatchResult | None = Field(
        default=None, description="该版本的审核汇总结果"
    )
    review_reason: str | None = Field(
        default=None, description="对应版本审核说明；未审核时为空"
    )


class Submission(BaseModel):
    """提交版本——完整视图，用于详情页主展示。

    与 SubmissionSummary 的区别：额外内嵌了明细列表和综合风险结果。
    """

    submission_id: str = Field(description="提交版本主键")
    claim_id: str = Field(description="所属案件主键")
    submission_no: int = Field(description="提交版本序号，从 1 开始递增", ge=1)
    created_at: datetime = Field(description="提交时间")
    created_by: str | None = Field(default=None, description="操作人 account_id")
    created_by_name: str | None = Field(default=None, description="操作人显示姓名")
    line_count: int = Field(description="明细条数")
    overall_score: float | None = Field(default=None, description="综合风险分数")
    overall_level: RiskLevel | None = Field(default=None, description="综合风险等级")
    decision_summary: DecisionSummary | None = Field(
        default=None, description="结果摘要"
    )
    summary: str | None = Field(default=None, description="一句话风险解释")
    lines: list[ClaimLine] = Field(
        default_factory=list, description="当前提交版本下的明细列表"
    )
    risk_result: RiskResult | None = Field(
        default=None, description="提交级综合风险结果，由风险识别模块生成并内嵌"
    )
