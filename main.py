"""
Main orchestration script (Phase 7.1).

Pipeline: login -> search -> normalize -> score -> diff -> email -> cleanup.

Usage:
    python main.py            # normal run (honors DRY_RUN from .env)
    python main.py --dry-run  # force dry-run regardless of .env
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from playwright.async_api import async_playwright

from src.auth.grantwatch_auth import (
    ManualInterventionRequired,
    login,
    save_session_state,
    session_state_exists,
)
from src.config.settings import settings
from src.email_digest.digest_generator import (
    render_digest,
    save_preview,
    send_email,
    send_health_warning,
)
from src.scoring.relevance_scorer import score_and_tier
from src.scraper.grantwatch_scraper import search_grants
from src.scraper.normalize import normalize_and_dedupe
from src.storage.database import GrantDatabase
from src.utils.logging_config import setup_logging

logger = logging.getLogger("grant_research.main")


async def run_pipeline(dry_run: bool) -> int:
    """Run the full pipeline once. Returns process exit code."""
    db = GrantDatabase(settings.database_path)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=settings.playwright_headless)

        context_kwargs = {}
        if session_state_exists(settings.session_state_path):
            context_kwargs["storage_state"] = settings.session_state_path
            logger.info("Reusing saved session state from %s", settings.session_state_path)

        context = await browser.new_context(**context_kwargs)

        try:
            page = await login(
                context,
                base_url=settings.grantwatch_base_url,
                email=settings.grantwatch_email,
                password=settings.grantwatch_password,
            )
        except ManualInterventionRequired as exc:
            logger.error("Manual intervention required: %s", exc)
            await browser.close()
            return 2
        except Exception:
            logger.exception("Login failed after retries.")
            await browser.close()
            return 1

        await save_session_state(context, settings.session_state_path)

        try:
            raw_grants = await search_grants(page, settings.grantwatch_base_url)
        except Exception:
            logger.exception("Scraping failed.")
            await browser.close()
            return 1

        await browser.close()

    # --- Normalize & score (Phases 3.3, 4) ---
    normalized = normalize_and_dedupe(raw_grants)
    for grant in normalized:
        score_and_tier(grant)

    relevant = [g for g in normalized if g.score >= settings.relevance_threshold]
    logger.info(
        "%d grants scraped, %d normalized, %d meet relevance threshold (%d)",
        len(raw_grants),
        len(normalized),
        len(relevant),
        settings.relevance_threshold,
    )

    # --- Diff against history (Phase 5) ---
    diff = db.diff_and_upsert(relevant)
    new_grants = sorted(diff.new_grants, key=lambda g: g.score, reverse=True)

    # --- Email digest (Phase 6) ---
    html, text = render_digest(new_grants)
    email_sent = False

    if dry_run:
        path = save_preview(html)
        logger.info("DRY_RUN enabled: digest written to %s (no email sent).", path)
    else:
        if not new_grants:
            logger.info("No new grants found; skipping email send.")
        else:
            try:
                send_email(
                    html_body=html,
                    text_body=text,
                    subject=f"{settings.email_subject_prefix} — {len(new_grants)} New Grant(s)",
                    smtp_host=settings.smtp_host,
                    smtp_port=settings.smtp_port,
                    smtp_username=settings.smtp_username,
                    smtp_password=settings.smtp_password,
                    use_tls=settings.smtp_use_tls,
                    from_addr=settings.email_from,
                    to_addrs=settings.email_to,
                )
                email_sent = True
            except Exception:
                logger.exception("Failed to send digest email after retries.")

    # --- Record run & data retention (Phases 5.1, 8.3) ---
    db.record_run(
        grants_found=len(relevant),
        new_grants_count=len(new_grants),
        email_sent=email_sent,
    )
    db.purge_old_grants(settings.data_retention_months)

    # --- Health check (Phase 7.4) ---
    empty_runs = db.consecutive_empty_runs()
    if empty_runs >= settings.health_check_max_empty_runs and not dry_run:
        logger.warning("No grants found for %d consecutive runs; sending health warning.", empty_runs)
        try:
            send_health_warning(
                message=(
                    f"No grants matching the relevance threshold have been found "
                    f"for {empty_runs} consecutive runs. This may indicate the "
                    "GrantWatch site structure changed, the search returned no "
                    "results, or login is failing silently. Please review logs."
                ),
                smtp_host=settings.smtp_host,
                smtp_port=settings.smtp_port,
                smtp_username=settings.smtp_username,
                smtp_password=settings.smtp_password,
                use_tls=settings.smtp_use_tls,
                from_addr=settings.email_from,
                to_addrs=settings.email_to,
                subject_prefix=settings.email_subject_prefix,
            )
        except Exception:
            logger.exception("Failed to send health warning email.")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Grant Research Agentic AI System")
    parser.add_argument("--dry-run", action="store_true", help="Force dry-run (no email sent)")
    args = parser.parse_args()

    setup_logging(settings.log_dir, settings.log_level)
    dry_run = args.dry_run or settings.dry_run

    logger.info("=== Starting grant research run (dry_run=%s) ===", dry_run)
    try:
        exit_code = asyncio.run(run_pipeline(dry_run))
    except Exception:
        logger.exception("Unhandled exception in pipeline.")
        exit_code = 1

    logger.info("=== Run complete (exit_code=%d) ===", exit_code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
