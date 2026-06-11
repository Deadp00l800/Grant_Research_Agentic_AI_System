"""Pydantic data models for grants and scoring results."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl, field_validator


class DeadlineType(str, Enum):
    FIXED = "fixed"
    ROLLING = "rolling"
    UNKNOWN = "unknown"


class GrantTier(str, Enum):
    TIER_1 = "TIER_1"  # 80-100, immediate apply
    TIER_2 = "TIER_2"  # 60-79, monitor
    TIER_3 = "TIER_3"  # <60, logged only


class GrantStatus(str, Enum):
    NEW = "new"
    SEEN = "seen"
    APPLIED = "applied"
    DECLINED = "declined"


class RawGrant(BaseModel):
    """Grant data as scraped, before normalization/scoring."""

    title: str
    funder: str
    amount_text: Optional[str] = None
    deadline_text: Optional[str] = None
    description: str = ""
    eligibility_text: Optional[str] = None
    application_url: str
    posted_date_text: Optional[str] = None


class Grant(BaseModel):
    """Normalized, scored grant record."""

    id: str = Field(..., description="Stable unique id derived from application_url")
    title: str
    funder: str
    amount_min: Optional[float] = None
    amount_max: Optional[float] = None
    amount_text: Optional[str] = None
    deadline: Optional[date] = None
    deadline_type: DeadlineType = DeadlineType.UNKNOWN
    description: str = ""
    eligibility_text: Optional[str] = None
    eligibility_501c3: bool = False
    application_url: str
    posted_date: Optional[date] = None

    score: int = 0
    tier: GrantTier = GrantTier.TIER_3
    status: GrantStatus = GrantStatus.NEW

    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None

    @field_validator("score")
    @classmethod
    def clamp_score(cls, v: int) -> int:
        return max(0, min(100, v))


class ScoreBreakdown(BaseModel):
    """Transparency record of how a grant's score was computed."""

    keyword_score: float = 0.0
    geography_score: float = 0.0
    eligibility_score: float = 0.0
    urgency_score: float = 0.0
    amount_score: float = 0.0
    total: int = 0
