"""Unit tests for the relevance scoring algorithm (Phase 9.1)."""

from datetime import date, timedelta

from src.models.grant import Grant, GrantTier
from src.scoring.relevance_scorer import classify_tier, score_and_tier, score_grant
from src.scraper.normalize import detect_501c3


def _make_grant(**overrides) -> Grant:
    defaults = dict(
        id="abc123",
        title="Cancer Patient Support Workshop Grant",
        funder="Test Foundation",
        amount_min=10_000,
        amount_max=50_000,
        amount_text="$10,000 - $50,000",
        deadline=date.today() + timedelta(days=10),
        description="Funding for community arts therapy and music therapy programs "
        "supporting cancer patients and caregivers in Virginia.",
        eligibility_text="Applicants must be a 501(c)(3) nonprofit organization.",
        application_url="https://example.com/grant/1",
    )
    defaults.update(overrides)
    defaults["eligibility_501c3"] = detect_501c3(defaults.get("eligibility_text"))
    return Grant(**defaults)


def test_high_relevance_grant_scores_tier_1():
    grant = _make_grant()
    breakdown = score_grant(grant)
    assert breakdown.total >= 80
    assert classify_tier(breakdown.total) == GrantTier.TIER_1


def test_irrelevant_grant_scores_low():
    grant = _make_grant(
        title="Robotics Engineering Scholarship",
        description="Scholarship for individual graduate students in robotics engineering.",
        eligibility_text="Open to individuals only.",
        amount_min=1_000_000,
        amount_max=2_000_000,
        deadline=date.today() + timedelta(days=400),
    )
    breakdown = score_grant(grant)
    assert breakdown.total < 60
    assert classify_tier(breakdown.total) == GrantTier.TIER_3


def test_urgency_scoring_within_30_days_is_max():
    urgent = _make_grant(deadline=date.today() + timedelta(days=5))
    far = _make_grant(deadline=date.today() + timedelta(days=200))

    urgent_breakdown = score_grant(urgent)
    far_breakdown = score_grant(far)

    assert urgent_breakdown.urgency_score > far_breakdown.urgency_score


def test_unknown_eligibility_scores_lower_than_confirmed_501c3():
    confirmed = _make_grant(eligibility_text="Must be a 501(c)(3) nonprofit.")
    unconfirmed = _make_grant(eligibility_text="Open to nonprofit organizations.")
    none_mentioned = _make_grant(eligibility_text="Open to all applicants.")

    c = score_grant(confirmed)
    u = score_grant(unconfirmed)
    n = score_grant(none_mentioned)

    assert c.eligibility_score > u.eligibility_score > n.eligibility_score


def test_score_and_tier_mutates_grant_in_place():
    grant = _make_grant()
    result = score_and_tier(grant)

    assert result is grant
    assert grant.score > 0
    assert grant.tier in (GrantTier.TIER_1, GrantTier.TIER_2, GrantTier.TIER_3)


def test_amount_outside_ideal_range_scores_zero():
    too_small = _make_grant(amount_min=100, amount_max=100, amount_text="$100")
    too_large = _make_grant(amount_min=1_000_000, amount_max=1_000_000, amount_text="$1,000,000")
    ideal = _make_grant(amount_min=20_000, amount_max=20_000, amount_text="$20,000")

    assert score_grant(too_small).amount_score == 0.0
    assert score_grant(too_large).amount_score == 0.0
    assert score_grant(ideal).amount_score == 100.0
