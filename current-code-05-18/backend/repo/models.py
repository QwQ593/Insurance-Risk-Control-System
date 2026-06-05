"""Repo 层 — SQLAlchemy ORM 模型

所有数据库表的声明式映射定义。
Base 为所有模型的共同基类，供 database.create_all() 使用。

依赖: 无（SQLAlchemy 纯声明式，不引用 Types 层）
"""

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class AccountModel(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    username: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    display_name: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="启用")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    created_by: Mapped[str | None] = mapped_column(
        String, ForeignKey("accounts.id"), nullable=True
    )


class ApplicantModel(Base):
    __tablename__ = "applicants"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    applicant_name: Mapped[str] = mapped_column(String, nullable=False)
    contact_phone: Mapped[str | None] = mapped_column(String, nullable=True)
    member_type: Mapped[str | None] = mapped_column(String, nullable=True)


class ClaimModel(Base):
    __tablename__ = "claims"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    claim_no: Mapped[str] = mapped_column(String, nullable=False)
    source_claim_no: Mapped[str | None] = mapped_column(String, nullable=True)
    applicant_id: Mapped[str] = mapped_column(
        String, ForeignKey("applicants.id"), nullable=False
    )
    created_by: Mapped[str | None] = mapped_column(
        String, ForeignKey("accounts.id"), nullable=True
    )
    process_status: Mapped[str] = mapped_column(String, nullable=False)
    decision_summary: Mapped[str] = mapped_column(String, nullable=False)
    payment_status: Mapped[str] = mapped_column(String, nullable=False)
    appeal_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    applicant = relationship("ApplicantModel", lazy="joined")


class SubmissionModel(Base):
    __tablename__ = "submissions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    claim_id: Mapped[str] = mapped_column(
        String, ForeignKey("claims.id"), nullable=False
    )
    submission_no: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    created_by: Mapped[str | None] = mapped_column(
        String, ForeignKey("accounts.id"), nullable=True
    )
    line_count: Mapped[int] = mapped_column(Integer, default=0)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    overall_level: Mapped[str | None] = mapped_column(String, nullable=True)
    decision_summary: Mapped[str | None] = mapped_column(String, nullable=True)
    summary: Mapped[str | None] = mapped_column(String, nullable=True)
    risk_result: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ClaimLineModel(Base):
    __tablename__ = "claim_lines"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    submission_id: Mapped[str] = mapped_column(
        String, ForeignKey("submissions.id"), nullable=False
    )
    sub_amt: Mapped[float] = mapped_column(Float, nullable=False)
    line_status: Mapped[str] = mapped_column(String, nullable=False)
    source_line_no: Mapped[str | None] = mapped_column(String, nullable=True)
    invoice_id: Mapped[str | None] = mapped_column(String, nullable=True)
    invoice_no: Mapped[str | None] = mapped_column(String, nullable=True)
    diag_code: Mapped[str | None] = mapped_column(String, nullable=True)
    diag_desc: Mapped[str | None] = mapped_column(String, nullable=True)
    prov_code: Mapped[str | None] = mapped_column(String, nullable=True)
    prov_name: Mapped[str | None] = mapped_column(String, nullable=True)
    prov_level: Mapped[str | None] = mapped_column(String, nullable=True)
    prov_dept: Mapped[str | None] = mapped_column(String, nullable=True)
    ben_type: Mapped[str | None] = mapped_column(String, nullable=True)
    ben_head: Mapped[str | None] = mapped_column(String, nullable=True)
    ben_head_type: Mapped[str | None] = mapped_column(String, nullable=True)
    kind_code: Mapped[str | None] = mapped_column(String, nullable=True)
    scma_oid_prod_type: Mapped[str | None] = mapped_column(String, nullable=True)
    scma_oid_country_treatment: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    incur_date_from: Mapped[str | None] = mapped_column(String, nullable=True)
    incur_date_to: Mapped[str | None] = mapped_column(String, nullable=True)
    owner_pay_amt: Mapped[float | None] = mapped_column(Float, nullable=True)
    social_pay_amt: Mapped[float | None] = mapped_column(Float, nullable=True)
    third_party_pay_amt: Mapped[float | None] = mapped_column(Float, nullable=True)
    rule_codes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    is_focus_line: Mapped[bool] = mapped_column(default=False)
    focus_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    line_risk_result: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ReviewBatchModel(Base):
    __tablename__ = "review_batches"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    claim_id: Mapped[str] = mapped_column(
        String, ForeignKey("claims.id"), nullable=False
    )
    submission_id: Mapped[str] = mapped_column(
        String, ForeignKey("submissions.id"), nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(
        String, ForeignKey("accounts.id"), nullable=False
    )
    review_result: Mapped[str] = mapped_column(String, nullable=False)
    review_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    review_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    reviewer = relationship("AccountModel", lazy="joined")


class ReviewLineDecisionModel(Base):
    __tablename__ = "review_line_decisions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    review_id: Mapped[str] = mapped_column(
        String, ForeignKey("review_batches.id"), nullable=False
    )
    claim_line_id: Mapped[str] = mapped_column(
        String, ForeignKey("claim_lines.id"), nullable=False
    )
    line_decision: Mapped[str] = mapped_column(String, nullable=False)
    reject_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    evidence_note: Mapped[str | None] = mapped_column(String, nullable=True)


class PaymentModel(Base):
    __tablename__ = "payments"

    claim_id: Mapped[str] = mapped_column(
        String, ForeignKey("claims.id"), primary_key=True
    )
    payment_status: Mapped[str] = mapped_column(String, nullable=False)
    payment_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    payment_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    processed_at: Mapped[str | None] = mapped_column(String, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String, nullable=True)


class NotificationModel(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    claim_id: Mapped[str] = mapped_column(
        String, ForeignKey("claims.id"), nullable=False
    )
    channel: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    content_summary: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    sent_at: Mapped[str | None] = mapped_column(String, nullable=True)
