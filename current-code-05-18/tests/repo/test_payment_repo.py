"""Repo 层 — SQLPaymentRepo 集成测试。"""

from backend.repo.impl import SQLClaimRepo, SQLPaymentRepo
from backend.types.claim import ApplicantSummary, Claim
from backend.types.enums import (
    DecisionSummary,
    PaymentStatus,
    ProcessStatus,
)
from backend.types.payment import PaymentInfo


def _make_claim() -> Claim:
    return Claim(
        claim_id="C_TEST",
        claim_no="C_TEST",
        applicant=ApplicantSummary(applicant_name="测试"),
        process_status=ProcessStatus.APPROVED,
        decision_summary=DecisionSummary.ALL_APPROVED,
        payment_status=PaymentStatus.PAYING,
        appeal_count=0,
    )


class TestSQLPaymentRepo:
    def test_save_and_get_by_claim(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())

        repo = SQLPaymentRepo(session)
        payment = PaymentInfo(
            claim_id="C_TEST",
            payment_status=PaymentStatus.PAID,
            payment_amount=300.0,
            payment_reference="PAY_REF",
            processed_at="2026-05-01T00:00:00",
        )
        saved = repo.save(payment)
        assert saved.claim_id == "C_TEST"
        assert saved.payment_status == PaymentStatus.PAID
        assert saved.payment_amount == 300.0

        fetched = repo.get_by_claim("C_TEST")
        assert fetched is not None
        assert fetched.payment_status == PaymentStatus.PAID

    def test_get_by_claim_nonexistent_returns_none(self, session):
        repo = SQLPaymentRepo(session)
        assert repo.get_by_claim("nonexistent") is None

    def test_save_updates_existing(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())

        repo = SQLPaymentRepo(session)
        first = PaymentInfo(
            claim_id="C_TEST",
            payment_status=PaymentStatus.PAID,
            payment_amount=100.0,
        )
        repo.save(first)

        updated = PaymentInfo(
            claim_id="C_TEST",
            payment_status=PaymentStatus.PAYMENT_FAILED,
            payment_amount=100.0,
            failure_reason="测试失败",
        )
        result = repo.save(updated)
        assert result.payment_status == PaymentStatus.PAYMENT_FAILED
        assert result.failure_reason == "测试失败"

        fetched = repo.get_by_claim("C_TEST")
        assert fetched is not None
        assert fetched.payment_status == PaymentStatus.PAYMENT_FAILED
