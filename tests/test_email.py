"""Email template rendering tests (Phase 9.3)."""

from datetime import date, timedelta

from src.models.grant import Grant, GrantTier
from src.email_digest.digest_generator import render_digest, save_preview


def _grant(tier: GrantTier, score: int, days_to_deadline: int = 10) -> Grant:
    return Grant(
        id=f"id-{score}",
        title=f"Test Grant ({tier.value})",
        funder="Test Funder",
        amount_min=10_000,
        amount_max=20_000,
        amount_text="$10,000 - $20,000",
        deadline=date.today() + timedelta(days=days_to_deadline),
        description="A grant supporting cancer patient workshops. It is a great match.",
        eligibility_text="501(c)(3) nonprofit",
        eligibility_501c3=True,
        application_url="https://example.com/grant",
        score=score,
        tier=tier,
    )


def test_render_digest_with_grants():
    grants = [_grant(GrantTier.TIER_1, 90), _grant(GrantTier.TIER_2, 65)]
    html, text = render_digest(grants)

    assert "Cues for Cancer" in html
    assert "Tier 1" in html
    assert "Tier 2" in html
    assert "Test Grant (TIER_1)" in html
    assert "2 new grant" in text


def test_render_digest_empty():
    html, text = render_digest([])
    assert "No new grants" in html
    assert "No new grants" in text


def test_urgent_deadline_is_flagged_red():
    grants = [_grant(GrantTier.TIER_1, 95, days_to_deadline=5)]
    html, _ = render_digest(grants)
    assert "#d32f2f" in html  # red highlight applied


def test_save_preview_writes_file(tmp_path):
    html, _ = render_digest([_grant(GrantTier.TIER_1, 90)])
    output = tmp_path / "preview.html"
    path = save_preview(html, str(output))
    assert output.exists()
    assert path == str(output)
