"""Tests for SQLite storage and diff engine (Phase 5, 9.1)."""

from datetime import date, timedelta

from src.models.grant import Grant, GrantStatus
from src.storage.database import GrantDatabase, make_grant_id


def _grant(url: str, deadline: date | None = None, amount_max: float = 10_000) -> Grant:
    return Grant(
        id=make_grant_id(url),
        title="Test Grant",
        funder="Test Funder",
        amount_min=5_000,
        amount_max=amount_max,
        application_url=url,
        deadline=deadline,
        score=70,
    )


def test_first_run_marks_all_as_new(tmp_path):
    db = GrantDatabase(str(tmp_path / "grants.db"))
    grants = [_grant("https://example.com/1"), _grant("https://example.com/2")]

    diff = db.diff_and_upsert(grants)

    assert len(diff.new_grants) == 2
    assert all(g.status == GrantStatus.NEW for g in diff.new_grants)


def test_second_run_with_no_changes_marks_unchanged(tmp_path):
    db = GrantDatabase(str(tmp_path / "grants.db"))
    grant = _grant("https://example.com/1", deadline=date(2026, 12, 1))

    db.diff_and_upsert([grant])
    diff2 = db.diff_and_upsert([_grant("https://example.com/1", deadline=date(2026, 12, 1))])

    assert len(diff2.new_grants) == 0
    assert len(diff2.unchanged_grants) == 1


def test_changed_deadline_marks_updated(tmp_path):
    db = GrantDatabase(str(tmp_path / "grants.db"))
    db.diff_and_upsert([_grant("https://example.com/1", deadline=date(2026, 12, 1))])

    diff2 = db.diff_and_upsert([_grant("https://example.com/1", deadline=date(2027, 1, 15))])

    assert len(diff2.updated_grants) == 1
    assert diff2.updated_grants[0].status == GrantStatus.SEEN


def test_record_run_and_consecutive_empty_runs(tmp_path):
    db = GrantDatabase(str(tmp_path / "grants.db"))

    db.record_run(grants_found=5, new_grants_count=2, email_sent=True)
    assert db.consecutive_empty_runs() == 0

    db.record_run(grants_found=0, new_grants_count=0, email_sent=False)
    db.record_run(grants_found=0, new_grants_count=0, email_sent=False)
    assert db.consecutive_empty_runs() == 2


def test_purge_old_grants(tmp_path):
    db = GrantDatabase(str(tmp_path / "grants.db"))
    old_grant = _grant("https://example.com/old", deadline=date(2020, 1, 1))
    new_grant = _grant("https://example.com/new", deadline=date.today() + timedelta(days=30))

    db.diff_and_upsert([old_grant, new_grant])
    deleted = db.purge_old_grants(retention_months=18)

    assert deleted == 1
    assert db.get_grant(make_grant_id("https://example.com/old")) is None
    assert db.get_grant(make_grant_id("https://example.com/new")) is not None
