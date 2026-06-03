"""Repo 层 — SQLDashboardRepo 集成测试。"""

from backend.repo.impl import (
    SQLClaimRepo,
    SQLClaimLineRepo,
    SQLDashboardRepo,
    SQLSubmissionRepo,
)
from backend.types.claim import ApplicantSummary, Claim
from backend.types.claim_line import ClaimLine
from backend.types.enums import (
    DecisionSummary,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
    RiskLevel,
)
from backend.types.submission import Submission


def _make_claim(cid: str, status: ProcessStatus, pay: PaymentStatus) -> Claim:
    return Claim(
        claim_id=cid,
        claim_no=cid,
        applicant=ApplicantSummary(applicant_name="测试"),
        process_status=status,
        decision_summary=DecisionSummary.UNDECIDED,
        payment_status=pay,
        appeal_count=0,
    )


def _make_submission(
    sub_id: str, claim_id: str, level: RiskLevel | None = None
) -> Submission:
    from datetime import datetime

    return Submission(
        submission_id=sub_id,
        claim_id=claim_id,
        submission_no=1,
        created_at=datetime.now(),
        line_count=0,
        overall_level=level,
    )


class TestSQLDashboardRepo:
    def test_count_by_payment_status(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim("C_PAID", ProcessStatus.COMPLETED, PaymentStatus.PAID))
        claim_repo.save(_make_claim("C_FAIL", ProcessStatus.COMPLETED, PaymentStatus.PAYMENT_FAILED))
        claim_repo.save(_make_claim("C_NA", ProcessStatus.PENDING_REVIEW, PaymentStatus.NOT_APPLICABLE))

        repo = SQLDashboardRepo(session)
        counts = repo.count_by_payment_status()
        assert counts.get(PaymentStatus.PAID) == 1
        assert counts.get(PaymentStatus.PAYMENT_FAILED) == 1
        assert counts.get(PaymentStatus.NOT_APPLICABLE) == 1

    def test_count_by_payment_status_empty_db(self, session):
        repo = SQLDashboardRepo(session)
        assert repo.count_by_payment_status() == {}

    def test_count_pending_resubmission(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim("C_PR", ProcessStatus.PENDING_RESUBMISSION, PaymentStatus.NOT_APPLICABLE))
        claim_repo.save(_make_claim("C_OK", ProcessStatus.PENDING_REVIEW, PaymentStatus.NOT_APPLICABLE))

        repo = SQLDashboardRepo(session)
        assert repo.count_pending_resubmission() == 1

    def test_count_pending_resubmission_empty(self, session):
        repo = SQLDashboardRepo(session)
        assert repo.count_pending_resubmission() == 0

    def test_count_high_risk_submissions(self, session):
        claim_repo = SQLClaimRepo(session)
        sub_repo = SQLSubmissionRepo(session)
        for cid in ["C_HIGH", "C_LOW"]:
            claim_repo.save(
                Claim(
                    claim_id=cid,
                    claim_no=cid,
                    applicant=ApplicantSummary(applicant_name="测试"),
                    process_status=ProcessStatus.PENDING_REVIEW,
                    decision_summary=DecisionSummary.UNDECIDED,
                    payment_status=PaymentStatus.NOT_APPLICABLE,
                    appeal_count=0,
                )
            )
        sub_repo.save(_make_submission("SH", "C_HIGH", RiskLevel.HIGH))
        sub_repo.save(_make_submission("SL", "C_LOW", RiskLevel.LOW))

        repo = SQLDashboardRepo(session)
        assert repo.count_high_risk_submissions() == 1

    def test_count_high_risk_submissions_empty(self, session):
        repo = SQLDashboardRepo(session)
        assert repo.count_high_risk_submissions() == 0
