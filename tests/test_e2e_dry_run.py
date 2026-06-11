"""
End-to-end dry-run test (Phase 9.4).

Exercises normalize -> score -> diff -> render_digest -> save_preview
without any network access, Playwright browser, or email sending —
mirroring what `python main.py --dry-run` does after scraping.
"""

from src.email_digest.digest_generator import render_digest, save_preview
from src.models.grant import RawGrant
from src.scoring.relevance_scorer import score_and_tier
from src.scraper.normalize import normalize_and_dedupe
from src.storage.database import GrantDatabase

RAW_GRANTS = [
    RawGrant(
        title="Cancer Patient Support & Creative Arts Workshop Grant",
        funder="Virginia Health Foundation",
        amount_text="$10,000 - $50,000",
        deadline_text="July 1, 2026",
        description="Funding for community-based creative arts and music therapy "
        "workshops supporting cancer patients and caregivers in Hampton Roads, Virginia.",
        eligibility_text="Open to 501(c)(3) nonprofit organizations.",
        application_url="https://www.grantwatch.com/grants/cancer-arts-1",
    ),
    RawGrant(
        title="International Robotics Research Fellowship",
        funder="Global Tech Institute",
        amount_text="$1,000,000",
        deadline_text="Rolling",
        description="Individual research fellowship for robotics PhD candidates internationally.",
        eligibility_text="Individuals only; international applicants only.",
        application_url="https://www.grantwatch.com/grants/robotics-1",
    ),
]


def test_end_to_end_dry_run_produces_digest(tmp_path):
    db = GrantDatabase(str(tmp_path / "grants.db"))

    normalized = normalize_and_dedupe(RAW_GRANTS)
    # The robotics grant should be excluded (individuals/international only).
    assert len(normalized) == 1

    for grant in normalized:
        score_and_tier(grant)

    relevant = [g for g in normalized if g.score >= 60]
    assert len(relevant) == 1
    assert relevant[0].title.startswith("Cancer Patient Support")

    diff = db.diff_and_upsert(relevant)
    assert len(diff.new_grants) == 1

    html, text = render_digest(diff.new_grants)
    assert "Cancer Patient Support" in html
    assert "1 new grant" in text

    output_path = save_preview(html, str(tmp_path / "preview.html"))
    assert (tmp_path / "preview.html").exists()

    db.record_run(grants_found=len(relevant), new_grants_count=len(diff.new_grants), email_sent=False)
    assert db.consecutive_empty_runs() == 0

    # Second run with the same data should produce zero new grants.
    diff2 = db.diff_and_upsert(relevant)
    assert len(diff2.new_grants) == 0
    assert len(diff2.unchanged_grants) == 1
