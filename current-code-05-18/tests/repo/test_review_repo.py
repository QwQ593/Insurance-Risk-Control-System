"""Repo 层 — SQLReviewRepo 集成测试。"""

from datetime import datetime

from backend.repo.impl import SQLClaimRepo, SQLReviewRepo, SQLSubmissionRepo
from backend.types.claim import ApplicantSummary, Claim
from backend.types.enums import (
    DecisionSummary,
    LineDecision,
    PaymentStatus,
    ProcessStatus,
    ReviewBatchResult,
)
from backend.types.review import ReviewBatch, ReviewLineDecision
from backend.types.submission import Submission


def _make_claim() -> Claim:
    return Claim(
        claim_id="C_TEST",
        claim_no="C_TEST",
        applicant=ApplicantSummary(applicant_name="测试"),
        process_status=ProcessStatus.PENDING_REVIEW,
        decision_summary=DecisionSummary.UNDECIDED,
        payment_status=PaymentStatus.NOT_APPLICABLE,
        appeal_count=0,
    )


def _make_submission(sub_id: str = "S_TEST") -> Submission:
    return Submission(
        submission_id=sub_id,
        claim_id="C_TEST",
        submission_no=1,
        created_at=datetime.now(),
        line_count=2,
        lines=[],
    )


class TestSQLReviewRepo:
    def test_save_and_find_by_claim(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())
        sub_repo = SQLSubmissionRepo(session)
        sub_repo.save(_make_submission())

        repo = SQLReviewRepo(session)
        decisions = [
            ReviewLineDecision(
                line_id="L1", line_decision=LineDecision.AC
            ),
            ReviewLineDecision(
                line_id="L2", line_decision=LineDecision.RJ, reject_reason="金额异常"
            ),
        ]
        review = ReviewBatch(
            review_id="R_TEST",
            claim_id="C_TEST",
            submission_id="S_TEST",
            reviewer_id="U_REVIEWER",
            review_result=ReviewBatchResult.PARTIALLY_APPROVED,
            review_time=datetime.now(),
            line_reviews=decisions,
        )
        saved = repo.save(review, decisions)
        assert saved.review_id == "R_TEST"
        assert len(saved.line_reviews) == 0  # 空列表：save 不做回填

        reviews = repo.find_by_claim("C_TEST")
        assert len(reviews) == 1
        assert reviews[0].review_id == "R_TEST"
        assert len(reviews[0].line_reviews) == 2

    def test_find_by_claim_empty_returns_empty_list(self, session):
        repo = SQLReviewRepo(session)
        assert repo.find_by_claim("nonexistent") == []

    def test_find_by_claim_ordered_by_time_desc(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())
        sub_repo = SQLSubmissionRepo(session)
        sub_repo.save(_make_submission("S_1"))
        sub_repo.save(
            Submission(
                submission_id="S_2",
                claim_id="C_TEST",
                submission_no=2,
                created_at=datetime.now(),
                line_count=0,
            )
        )

        repo = SQLReviewRepo(session)
        decisions = [
            ReviewLineDecision(line_id="L1", line_decision=LineDecision.AC)
        ]
        first = ReviewBatch(
            review_id="R_1",
            claim_id="C_TEST",
            submission_id="S_1",
            reviewer_id="U1",
            review_result=ReviewBatchResult.ALL_APPROVED,
            review_time=datetime(2026, 5, 1),
        )
        second = ReviewBatch(
            review_id="R_2",
            claim_id="C_TEST",
            submission_id="S_2",
            reviewer_id="U1",
            review_result=ReviewBatchResult.ALL_REJECTED,
            review_time=datetime(2026, 5, 2),
        )
        repo.save(first, decisions)
        repo.save(second, decisions)

        reviews = repo.find_by_claim("C_TEST")
        assert len(reviews) == 2
        # 时间倒序：后创建的在前
        assert reviews[0].review_id == "R_2"
        assert reviews[1].review_id == "R_1"
