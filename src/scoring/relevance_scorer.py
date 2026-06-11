"""
Relevance scoring algorithm (Phase 4).

Produces a 0-100 score per grant from five weighted components:
    keyword density (30%), geography (25%), eligibility (20%),
    deadline urgency (15%), amount appropriateness (10%).
"""

from __future__ import annotations

from datetime import date

from src.config.search_config import (
    AMOUNT_IDEAL_MAX,
    AMOUNT_IDEAL_MIN,
    GEOGRAPHY_NATIONAL_TERMS,
    GEOGRAPHY_VIRGINIA_TERMS,
    RELEVANCE_KEYWORDS,
    SCORING_WEIGHTS,
    TIER_1_MIN_SCORE,
    TIER_2_MIN_SCORE,
    URGENCY_WINDOW_HIGH,
    URGENCY_WINDOW_MEDIUM,
)
from src.models.grant import Grant, GrantTier, ScoreBreakdown


def _keyword_score(grant: Grant) -> float:
    """0-100 based on keyword hits, weighting title matches double."""
    title = grant.title.lower()
    description = grant.description.lower()

    hits = 0
    for kw in RELEVANCE_KEYWORDS:
        if kw in title:
            hits += 2
        elif kw in description:
            hits += 1

    # Cap hits at 10 "points" worth for a 100 score; tune via testing.
    return min(100.0, (hits / 10.0) * 100.0)


def _geography_score(grant: Grant) -> float:
    """Virginia-specific = 100, National = 40 (scaled from spec's +20/+10
    on a 0-100 sub-scale, i.e. 20/0.25=80... see note below).

    Spec gives raw point contributions of +20 (Virginia), +10 (National),
    0 (other) directly to the *final* 0-100 score under a 25% weight.
    To honor that exactly, we scale this sub-score so that
    sub_score * weight reproduces the intended raw points:
        Virginia: sub=80  -> 80*0.25=20
        National: sub=40  -> 40*0.25=10
        Other:    sub=0   -> 0
    """
    text = f"{grant.title} {grant.description} {grant.eligibility_text or ''}".lower()

    if any(term in text for term in GEOGRAPHY_VIRGINIA_TERMS):
        return 80.0
    if any(term in text for term in GEOGRAPHY_NATIONAL_TERMS):
        return 40.0
    return 0.0


def _eligibility_score(grant: Grant) -> float:
    """501(c)(3) confirmed -> raw +25 under 20% weight => sub=125 capped at 100.
    Unconfirmed nonprofit mention -> raw +10 => sub=50.
    Neither -> 0.
    """
    if grant.eligibility_501c3:
        return 100.0

    text = (grant.eligibility_text or "").lower()
    if "nonprofit" in text or "501" in text or "non-profit" in text:
        return 50.0
    return 0.0


def _urgency_score(grant: Grant, today: date | None = None) -> float:
    """Within 30 days -> raw +15 under 15% weight => sub=100.
    31-90 days -> raw +10 => sub=66.7.
    >90 days or unknown -> raw +5 => sub=33.3.
    """
    if grant.deadline is None:
        return 33.3

    today = today or date.today()
    days_remaining = (grant.deadline - today).days

    if days_remaining < 0:
        # Past deadline shouldn't really reach scoring, but score as low urgency.
        return 0.0
    if days_remaining <= URGENCY_WINDOW_HIGH:
        return 100.0
    if days_remaining <= URGENCY_WINDOW_MEDIUM:
        return 66.7
    return 33.3


def _amount_score(grant: Grant) -> float:
    """In ideal range ($5K-$500K) -> raw +10 under 10% weight => sub=100.
    Otherwise -> 0. Unknown amount -> neutral 50.
    """
    if grant.amount_min is None and grant.amount_max is None:
        return 50.0

    # Use the max if available (best case the org could receive), else min.
    amount = grant.amount_max if grant.amount_max is not None else grant.amount_min
    if amount is None:
        return 50.0

    if AMOUNT_IDEAL_MIN <= amount <= AMOUNT_IDEAL_MAX:
        return 100.0
    return 0.0


def score_grant(grant: Grant, today: date | None = None) -> ScoreBreakdown:
    """Compute the full 0-100 score and per-component breakdown for a grant."""
    keyword = _keyword_score(grant)
    geography = _geography_score(grant)
    eligibility = _eligibility_score(grant)
    urgency = _urgency_score(grant, today=today)
    amount = _amount_score(grant)

    total = (
        keyword * SCORING_WEIGHTS["keyword"]
        + geography * SCORING_WEIGHTS["geography"]
        + eligibility * SCORING_WEIGHTS["eligibility"]
        + urgency * SCORING_WEIGHTS["urgency"]
        + amount * SCORING_WEIGHTS["amount"]
    )

    return ScoreBreakdown(
        keyword_score=round(keyword, 2),
        geography_score=round(geography, 2),
        eligibility_score=round(eligibility, 2),
        urgency_score=round(urgency, 2),
        amount_score=round(amount, 2),
        total=round(total),
    )


def classify_tier(score: int) -> GrantTier:
    if score >= TIER_1_MIN_SCORE:
        return GrantTier.TIER_1
    if score >= TIER_2_MIN_SCORE:
        return GrantTier.TIER_2
    return GrantTier.TIER_3


def score_and_tier(grant: Grant, today: date | None = None) -> Grant:
    """Mutate `grant` in place with computed score and tier, then return it."""
    breakdown = score_grant(grant, today=today)
    grant.score = breakdown.total
    grant.tier = classify_tier(grant.score)
    return grant
