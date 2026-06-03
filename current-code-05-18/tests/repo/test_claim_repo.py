"""Repo 层 — SQLClaimRepo + SQLSubmissionRepo + SQLClaimLineRepo 集成测试。"""

from datetime import datetime

from backend.repo.impl import (
    SQLClaimLineRepo,
    SQLClaimRepo,
    SQLSubmissionRepo,
)
from backend.types.claim import ApplicantSummary, Claim
from backend.types.claim_line import ClaimLine
from backend.types.enums import (
    DecisionSummary,
    LineStatus,
    PaymentStatus,
    ProcessStatus,
)
from backend.types.submission import Submission


def _make_claim(applicant_name: str = "张三") -> Claim:
    return Claim(
        claim_id="C_001",
        claim_no="C_001",
        applicant=ApplicantSummary(applicant_id="A001", applicant_name=applicant_name),
        created_by="U001",
        process_status=ProcessStatus.PENDING_REVIEW,
        decision_summary=DecisionSummary.UNDECIDED,
        payment_status=PaymentStatus.NOT_APPLICABLE,
        appeal_count=0,
    )


def _make_submission(
    submission_id: str = "S_001",
    claim_id: str = "C_001",
    submission_no: int = 1,
) -> Submission:
    return Submission(
        submission_id=submission_id,
        claim_id=claim_id,
        submission_no=submission_no,
        created_at=datetime.now(),
        created_by="U001",
        line_count=0,
        lines=[],
    )


def _make_line(line_id: str, sub_amt: float = 100.0) -> ClaimLine:
    return ClaimLine(
        line_id=line_id,
        submission_id="S_001",
        sub_amt=sub_amt,
        line_status=LineStatus.PD,
    )


class TestSQLClaimRepo:
    def test_save_and_get(self, session):
        repo = SQLClaimRepo(session)
        claim = _make_claim()
        repo.save(claim)

        fetched = repo.get("C_001")
        assert fetched is not None
        assert fetched.claim_no == "C_001"
        assert fetched.applicant.applicant_name == "张三"
        assert fetched.created_by == "U001"

    def test_find_with_pagination(self, session):
        repo = SQLClaimRepo(session)
        for i in range(5):
            claim = _make_claim()
            claim.claim_id = f"C_{i:03d}"
            claim.claim_no = f"C_{i:03d}"
            claim.applicant = ApplicantSummary(
                applicant_id=f"A{i:03d}", applicant_name=f"申请人{i}"
            )
            repo.save(claim)

        items, total = repo.find(page=1, page_size=3)
        assert total == 5
        assert len(items) == 3

    def test_count_by_status(self, session):
        repo = SQLClaimRepo(session)
        repo.save(_make_claim())
        claim2 = _make_claim()
        claim2.claim_id = "C_002"
        claim2.claim_no = "C_002"
        claim2.process_status = ProcessStatus.COMPLETED
        repo.save(claim2)

        counts = repo.count_by_status()
        assert counts.get(ProcessStatus.PENDING_REVIEW) == 1
        assert counts.get(ProcessStatus.COMPLETED) == 1


class TestSQLSubmissionRepo:
    def test_save_and_get_latest(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())

        sub_repo = SQLSubmissionRepo(session)
        sub = _make_submission()
        sub_repo.save(sub)

        latest = sub_repo.get_latest_by_claim("C_001")
        assert latest is not None
        assert latest.submission_no == 1
        assert latest.created_by == "U001"

    def test_find_by_claim(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())

        sub_repo = SQLSubmissionRepo(session)
        sub_repo.save(_make_submission("S_001", "C_001", 1))
        sub_repo.save(_make_submission("S_002", "C_001", 2))

        subs = sub_repo.find_by_claim("C_001")
        assert len(subs) == 2
        assert subs[0].submission_no == 1
        assert subs[1].submission_no == 2


class TestSQLClaimLineRepo:
    def test_save_batch_and_find(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())

        sub_repo = SQLSubmissionRepo(session)
        sub_repo.save(_make_submission())

        line_repo = SQLClaimLineRepo(session)
        lines = [_make_line("L1", 100), _make_line("L2", 200)]
        line_repo.save_batch(lines)

        fetched = line_repo.find_by_submission("S_001")
        assert len(fetched) == 2
        assert fetched[0].sub_amt == 100.0

    def test_update_status(self, session):
        claim_repo = SQLClaimRepo(session)
        claim_repo.save(_make_claim())
        sub_repo = SQLSubmissionRepo(session)
        sub_repo.save(_make_submission())

        line_repo = SQLClaimLineRepo(session)
        lines = [_make_line("L1", 100)]
        line_repo.save_batch(lines)

        updated = line_repo.update_status("L1", LineStatus.AC)
        assert updated.line_status == LineStatus.AC

    def test_get_latest_by_claim_empty_returns_none(self, session):
        """无提交记录时 get_latest_by_claim 返回 None。"""
        sub_repo = SQLSubmissionRepo(session)
        assert sub_repo.get_latest_by_claim("nonexistent") is None

    def test_find_by_submission_empty_returns_empty_list(self, session):
        """无明细时 find_by_submission 返回空列表。"""
        line_repo = SQLClaimLineRepo(session)
        result = line_repo.find_by_submission("nonexistent")
        assert result == []

    def test_find_empty_db_returns_empty(self, session):
        """空库中 find 返回空列表和 0。"""
        claim_repo = SQLClaimRepo(session)
        items, total = claim_repo.find()
        assert items == []
        assert total == 0

    def test_count_by_status_empty_db_returns_empty_dict(self, session):
        """空库中 count_by_status 返回空字典。"""
        claim_repo = SQLClaimRepo(session)
        assert claim_repo.count_by_status() == {}
