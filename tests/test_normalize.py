"""Unit tests for data cleaning/normalization (Phase 3.3, 9.1)."""

from datetime import date

from src.models.grant import DeadlineType, RawGrant
from src.scraper.normalize import (
    detect_501c3,
    is_excluded,
    normalize_and_dedupe,
    normalize_grant,
    parse_amount_range,
    parse_deadline,
)


def test_parse_amount_range_dash_format():
    assert parse_amount_range("$5,000 - $50,000") == (5000.0, 50000.0)


def test_parse_amount_range_up_to():
    assert parse_amount_range("Up to $25,000") == (None, 25000.0)


def test_parse_amount_range_single_value():
    assert parse_amount_range("$10,000") == (10000.0, 10000.0)


def test_parse_amount_range_with_k_suffix():
    assert parse_amount_range("$5K - $50K") == (5000.0, 50000.0)


def test_parse_amount_range_unparseable():
    assert parse_amount_range("Varies") == (None, None)
    assert parse_amount_range(None) == (None, None)


def test_parse_deadline_fixed_date():
    parsed, dtype = parse_deadline("December 31, 2026")
    assert parsed == date(2026, 12, 31)
    assert dtype == DeadlineType.FIXED


def test_parse_deadline_rolling():
    parsed, dtype = parse_deadline("Rolling deadline")
    assert parsed is None
    assert dtype == DeadlineType.ROLLING


def test_detect_501c3():
    assert detect_501c3("Must be a 501(c)(3) nonprofit organization.") is True
    assert detect_501c3("501c3 required") is True
    assert detect_501c3("Open to individuals") is False
    assert detect_501c3(None) is False


def test_is_excluded_for_for_profit():
    raw = RawGrant(
        title="For-Profit Innovation Grant",
        funder="ACME",
        application_url="https://example.com/1",
        description="Open to for-profit businesses only.",
    )
    assert is_excluded(raw) is True


def test_normalize_grant_full_pipeline():
    raw = RawGrant(
        title="Cancer Support Workshop Grant",
        funder="Health Foundation",
        amount_text="$10,000 - $25,000",
        deadline_text="June 1, 2026",
        description="Supports community arts therapy workshops for cancer patients.",
        eligibility_text="501(c)(3) nonprofits in Virginia.",
        application_url="https://example.com/grant/123",
        posted_date_text=None,
    )
    grant = normalize_grant(raw)
    assert grant is not None
    assert grant.amount_min == 10000.0
    assert grant.amount_max == 25000.0
    assert grant.deadline == date(2026, 6, 1)
    assert grant.eligibility_501c3 is True
    assert grant.id  # derived hash id present


def test_normalize_and_dedupe_removes_duplicates_and_excluded():
    raw_a = RawGrant(title="Grant A", funder="F1", application_url="https://example.com/a", description="cancer support")
    raw_a_dup = RawGrant(title="Grant A Duplicate Listing", funder="F1", application_url="https://example.com/a", description="cancer support")
    raw_excluded = RawGrant(
        title="Individual Artist Grant",
        funder="F2",
        application_url="https://example.com/b",
        description="For individual artists only.",
    )

    result = normalize_and_dedupe([raw_a, raw_a_dup, raw_excluded])
    assert len(result) == 1
    assert result[0].application_url == "https://example.com/a"
