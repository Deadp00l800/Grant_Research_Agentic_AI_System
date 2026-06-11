"""
Data cleaning and normalization (Phase 3.3).

Converts RawGrant (free-text scraped fields) into a normalized Grant model:
amounts parsed to floats, deadlines parsed to ISO dates, rolling deadlines
flagged, and 501(c)(3) eligibility detected from free text.
"""

from __future__ import annotations

import logging
import re
from datetime import date, datetime

from dateutil import parser as date_parser

from src.config.search_config import EXCLUDE_TERMS
from src.models.grant import DeadlineType, Grant, RawGrant
from src.storage.database import make_grant_id

logger = logging.getLogger("grant_research.normalize")

_AMOUNT_RE = re.compile(r"\$?\s?([\d,]+(?:\.\d+)?)\s*([kKmM])?")
_ROLLING_TERMS = ("rolling", "ongoing", "continuous", "no deadline", "open")


def parse_amount_range(amount_text: str | None) -> tuple[float | None, float | None]:
    """Parse free-text amounts like "$5,000 - $50,000", "Up to $25K",
    "$10,000" into (min, max). Returns (None, None) if unparseable.
    """
    if not amount_text:
        return None, None

    text = amount_text.strip()
    if not text or text.lower() in ("varies", "n/a", "not specified", "see rfp"):
        return None, None

    matches = _AMOUNT_RE.findall(text)
    values: list[float] = []
    for number_str, suffix in matches:
        cleaned = number_str.replace(",", "")
        if not cleaned:
            continue
        try:
            value = float(cleaned)
        except ValueError:
            continue
        if suffix.lower() == "k":
            value *= 1_000
        elif suffix.lower() == "m":
            value *= 1_000_000
        values.append(value)

    if not values:
        return None, None
    if len(values) == 1:
        if "up to" in text.lower() or "maximum" in text.lower():
            return None, values[0]
        return values[0], values[0]

    return min(values), max(values)


def parse_deadline(deadline_text: str | None) -> tuple[date | None, DeadlineType]:
    """Parse a free-text deadline into (ISO date or None, DeadlineType)."""
    if not deadline_text:
        return None, DeadlineType.UNKNOWN

    text = deadline_text.strip()
    lower = text.lower()

    if any(term in lower for term in _ROLLING_TERMS):
        return None, DeadlineType.ROLLING

    try:
        parsed = date_parser.parse(text, fuzzy=True, default=datetime(date.today().year, 1, 1))
        return parsed.date(), DeadlineType.FIXED
    except (ValueError, OverflowError):
        logger.warning("Could not parse deadline text: %r", deadline_text)
        return None, DeadlineType.UNKNOWN


def detect_501c3(eligibility_text: str | None) -> bool:
    if not eligibility_text:
        return False
    lower = eligibility_text.lower()
    return "501(c)(3)" in lower or "501c3" in lower or "501 (c)(3)" in lower


def is_excluded(raw: RawGrant) -> bool:
    """Phase 3.1 exclusion filter: drop grants matching EXCLUDE_TERMS."""
    haystack = f"{raw.title} {raw.description} {raw.eligibility_text or ''}".lower()
    return any(term in haystack for term in EXCLUDE_TERMS)


def normalize_grant(raw: RawGrant) -> Grant | None:
    """Convert a RawGrant into a normalized Grant, or None if excluded."""
    if is_excluded(raw):
        logger.debug("Excluding grant (matched exclude term): %s", raw.title)
        return None

    amount_min, amount_max = parse_amount_range(raw.amount_text)
    deadline, deadline_type = parse_deadline(raw.deadline_text)
    posted_date, _ = parse_deadline(raw.posted_date_text) if raw.posted_date_text else (None, None)

    return Grant(
        id=make_grant_id(raw.application_url),
        title=raw.title.strip(),
        funder=raw.funder.strip(),
        amount_min=amount_min,
        amount_max=amount_max,
        amount_text=raw.amount_text,
        deadline=deadline,
        deadline_type=deadline_type,
        description=(raw.description or "").strip()[:300],
        eligibility_text=raw.eligibility_text,
        eligibility_501c3=detect_501c3(raw.eligibility_text),
        application_url=raw.application_url.strip(),
        posted_date=posted_date,
    )


def normalize_and_dedupe(raw_grants: list[RawGrant]) -> list[Grant]:
    """Normalize a list of RawGrants, dropping excluded grants and
    de-duplicating by application_url (Phase 3.3)."""
    seen_ids: set[str] = set()
    result: list[Grant] = []

    for raw in raw_grants:
        normalized = normalize_grant(raw)
        if normalized is None:
            continue
        if normalized.id in seen_ids:
            continue
        seen_ids.add(normalized.id)
        result.append(normalized)

    return result
