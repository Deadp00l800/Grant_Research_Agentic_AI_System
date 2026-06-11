"""
Search configuration for Cues for Cancer grant relevance.

Centralizing keywords/filters/weights here means the scraper, scorer, and
tests all stay in sync — tune relevance behavior in one place only.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Phase 3.1 — Search keywords used to query GrantWatch's search box.
# Each of these is run as a separate search so we cast a wide net; results
# are de-duplicated later by application_url.
# ---------------------------------------------------------------------------
PRIMARY_KEYWORDS: list[str] = [
    "cancer",
    "oncology",
    "patient support",
    "caregiver",
    "arts therapy",
    "creative arts",
    "music therapy",
    "workshop",
    "community health",
    "health equity",
    "LGBTQ health",
    "minority health",
    "Virginia nonprofit",
    "Hampton Roads",
    "Norfolk Virginia",
    "general operating support",
    "capacity building",
    "nonprofit sustainability",
]

# ---------------------------------------------------------------------------
# Phase 3.1 — Search-form filter values. These map to GrantWatch's filter
# UI; selectors are kept in the scraper module so this file stays purely
# about *values*, not DOM details.
# ---------------------------------------------------------------------------
LOCATION_FILTERS: list[str] = ["Virginia", "National (Federal/Private)"]

ELIGIBILITY_FILTERS: list[str] = ["501(c)(3) Nonprofit", "Nonprofit"]

GRANT_TYPE_FILTERS: list[str] = [
    "Project Grants",
    "General Operating Support",
    "Program Grants",
]

# Grants whose type/description matches these terms are dropped entirely,
# regardless of score.
EXCLUDE_TERMS: list[str] = [
    "individual artist",
    "individuals only",
    "for-profit",
    "international applicants only",
    "basic research only",
]

# ---------------------------------------------------------------------------
# Phase 4 — Relevance scoring configuration.
# Each component is scored 0-100 internally, then combined with the weight
# below. The final 0-100 score drives tiering.
# ---------------------------------------------------------------------------
SCORING_WEIGHTS: dict[str, float] = {
    "keyword": 0.30,
    "geography": 0.25,
    "eligibility": 0.20,
    "urgency": 0.15,
    "amount": 0.10,
}

# Keyword categories used for the keyword-density component. Title matches
# count double relative to description matches.
RELEVANCE_KEYWORDS: list[str] = [
    "cancer",
    "oncology",
    "patient support",
    "caregiver",
    "arts therapy",
    "creative arts",
    "music therapy",
    "art therapy",
    "expressive arts",
    "workshop",
    "community health",
    "health equity",
    "lgbtq",
    "lgbt",
    "queer",
    "minority health",
    "underserved",
    "virginia",
    "hampton roads",
    "norfolk",
    "general operating",
    "unrestricted",
    "capacity building",
    "nonprofit sustainability",
    "advocacy",
    "support group",
    "wellness",
]

# Geography scoring (Phase 4.1)
GEOGRAPHY_VIRGINIA_TERMS: list[str] = [
    "virginia",
    "hampton roads",
    "norfolk",
    "tidewater",
    "chesapeake",
    "virginia beach",
    "portsmouth",
    "suffolk",
]
GEOGRAPHY_NATIONAL_TERMS: list[str] = [
    "national",
    "nationwide",
    "all states",
    "united states",
    "usa",
    "federal",
]

# Amount scoring "ideal range" (Phase 4.1)
AMOUNT_IDEAL_MIN = 5_000
AMOUNT_IDEAL_MAX = 500_000

# Urgency scoring windows, in days (Phase 4.1)
URGENCY_WINDOW_HIGH = 30   # within 30 days -> +15 (max)
URGENCY_WINDOW_MEDIUM = 90  # 31-90 days -> +10

# Phase 4.2 — minimum score to appear in the daily digest at all
RELEVANCE_THRESHOLD_DEFAULT = 60

# Phase 4.3 — tier cutoffs
TIER_1_MIN_SCORE = 80
TIER_2_MIN_SCORE = 60
