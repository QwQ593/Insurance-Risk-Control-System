"""Types 层 - 案件类型

定义 Claim：整笔理赔案件的主对象。
案件是系统的顶层容器，其流程状态由明细裁决自动汇总驱动。

依赖: enums, submission
"""

from pydantic import BaseModel, Field

from .claim_line import ClaimLineCreate
from .enums import DecisionSummary, PaymentStatus, ProcessStatus
from .submission import SubmissionHistoryItem, SubmissionSummary


class ApplicantSummary(BaseModel):
    """申请人摘要——案件关联的申请人基本信息。"""

    applicant_id: str | None = Field(default=None, description="申请人标识")
    applicant_name: str = Field(description="申请人姓名")
    contact_phone: str | None = Field(default=None, description="联系电话")
    member_type: str | None = Field(
        default=None, description="责任或会员类型，来源于结构化清洗结果"
    )


class Claim(BaseModel):
    """理赔案件——系统的主对象和顶层容器。

    页面和员工操作围绕案件展开，但风险评估和审核裁决最终落在明细层。
    """

    claim_id: str = Field(description="案件主键标识")
    claim_no: str = Field(description="案件编号，优先用于前端展示")
    source_claim_no: str | None = Field(
        default=None, description="来源整单号，对应真实数据中的 CL_NO"
    )
    applicant: ApplicantSummary = Field(description="申请人信息")
    created_by: str | None = Field(default=None, description="案件创建人 account_id")
    created_by_name: str | None = Field(default=None, description="案件创建人显示姓名")
    process_status: ProcessStatus = Field(description="案件流程状态")
    decision_summary: DecisionSummary = Field(
        description="案件结果摘要，由明细裁决自动汇总"
    )
    payment_status: PaymentStatus = Field(description="支付状态")
    appeal_count: int = Field(default=0, ge=0, description="已补件次数")
    latest_submission: SubmissionSummary | None = Field(
        default=None, description="最新提交版本摘要"
    )
    submission_history: list[SubmissionHistoryItem] = Field(
        default_factory=list, description="历史提交版本摘要列表，按倒序返回"
    )


class ClaimInfoInput(BaseModel):
    """创建案件时的案件级补充信息。"""

    source_claim_no: str | None = Field(
        default=None, description="来源整单号，对应真实数据中的 CL_NO"
    )
    incident_desc: str | None = Field(default=None, description="基础案情描述")


class CreateClaimRequest(BaseModel):
    """创建案件的完整输入——跨 Claim + Submission + ClaimLine 的复合请求体。

    操作人身份由 Runtime 层从 session 获取后传入 Service，不在此处暴露。
    """

    applicant: ApplicantSummary = Field(
        description="申请人信息，applicant_id 为空则由系统生成"
    )
    claim_info: ClaimInfoInput | None = Field(
        default=None, description="案件级补充信息"
    )
    lines: list[ClaimLineCreate] = Field(
        min_length=1, description="首次提交的费用明细列表"
    )


class ResubmitClaimRequest(BaseModel):
    """补件重提的输入——对待补件案件创建新提交版本。

    操作人身份由 Runtime 层从 session 获取后传入 Service，不在此处暴露。
    """

    lines: list[ClaimLineCreate] = Field(
        min_length=1, description="新提交版本的费用明细列表"
    )
    resubmission_reason: str | None = Field(default=None, description="补件说明")
