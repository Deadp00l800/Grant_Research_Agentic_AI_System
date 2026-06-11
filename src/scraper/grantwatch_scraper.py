"""
GrantWatch.com search & scraping engine (Phase 3).

For each configured keyword, runs a search on GrantWatch, paginates through
results, and extracts raw grant fields. Applies rate limiting (max 1 request
per 2 seconds) and a selector-fallback strategy so minor markup changes don't
break extraction (Phase 8.2 / spec constraints).
"""

from __future__ import annotations

import asyncio
import logging

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError

from src.config.search_config import PRIMARY_KEYWORDS
from src.models.grant import RawGrant

logger = logging.getLogger("grant_research.scraper")

# Minimum delay between page loads/searches (Phase 3.2 rate limiting).
RATE_LIMIT_SECONDS = 2.0

MAX_PAGES_PER_KEYWORD = 5

# Selector fallback chains (Phase 8.2: handle GrantWatch UI changes gracefully).
SEARCH_INPUT_SELECTORS = [
    "input[name='search']",
    "input#search",
    "input[type='search']",
    "input[placeholder*='Search']",
]
SEARCH_SUBMIT_SELECTORS = [
    "button[type='submit']",
    "button:has-text('Search')",
    "input[type='submit']",
]
RESULT_CARD_SELECTORS = [
    "div.grant-result",
    "div.search-result",
    "article.grant-listing",
    "li.grant-item",
]
NEXT_PAGE_SELECTORS = [
    "a[rel='next']",
    "a.next",
    "a:has-text('Next')",
    "li.next a",
]

# Field selector fallback chains, scoped within a result card.
FIELD_SELECTORS = {
    "title": ["h2 a", "h3 a", ".grant-title a", "a.title"],
    "funder": [".funder-name", ".grant-funder", ".organization"],
    "amount": [".grant-amount", ".amount", "[data-field='amount']"],
    "deadline": [".grant-deadline", ".deadline", "[data-field='deadline']"],
    "description": [".grant-description", ".excerpt", "p.description"],
    "eligibility": [".grant-eligibility", ".eligibility"],
    "posted_date": [".posted-date", ".date-posted"],
}


async def _text_or_none(card, selectors: list[str]) -> str | None:
    for selector in selectors:
        try:
            locator = card.locator(selector).first
            if await locator.count() > 0:
                text = (await locator.inner_text()).strip()
                if text:
                    return text
        except PlaywrightTimeoutError:
            continue
    return None


async def _href_or_none(card, selectors: list[str], base_url: str) -> str | None:
    for selector in selectors:
        try:
            locator = card.locator(selector).first
            if await locator.count() > 0:
                href = await locator.get_attribute("href")
                if href:
                    if href.startswith("http"):
                        return href
                    return f"{base_url.rstrip('/')}/{href.lstrip('/')}"
        except PlaywrightTimeoutError:
            continue
    return None


async def _extract_card(card, base_url: str) -> RawGrant | None:
    title = await _text_or_none(card, FIELD_SELECTORS["title"])
    application_url = await _href_or_none(card, FIELD_SELECTORS["title"], base_url)

    if not title or not application_url:
        logger.debug("Skipping card with missing title/url")
        return None

    funder = await _text_or_none(card, FIELD_SELECTORS["funder"]) or "Unknown Funder"
    amount = await _text_or_none(card, FIELD_SELECTORS["amount"])
    deadline = await _text_or_none(card, FIELD_SELECTORS["deadline"])
    description = await _text_or_none(card, FIELD_SELECTORS["description"]) or ""
    eligibility = await _text_or_none(card, FIELD_SELECTORS["eligibility"])
    posted_date = await _text_or_none(card, FIELD_SELECTORS["posted_date"])

    return RawGrant(
        title=title,
        funder=funder,
        amount_text=amount,
        deadline_text=deadline,
        description=description[:300],
        eligibility_text=eligibility,
        application_url=application_url,
        posted_date_text=posted_date,
    )


async def _run_search(page: Page, base_url: str, keyword: str) -> None:
    """Navigate to the search page and submit the keyword query."""
    search_url = f"{base_url.rstrip('/')}/search.php"
    await page.goto(search_url, wait_until="domcontentloaded")

    for selector in SEARCH_INPUT_SELECTORS:
        locator = page.locator(selector).first
        try:
            await locator.wait_for(state="visible", timeout=5000)
            await locator.fill(keyword)
            break
        except PlaywrightTimeoutError:
            continue
    else:
        raise RuntimeError(f"Could not find search input on {search_url}")

    for selector in SEARCH_SUBMIT_SELECTORS:
        locator = page.locator(selector).first
        try:
            await locator.wait_for(state="visible", timeout=2000)
            await locator.click()
            break
        except PlaywrightTimeoutError:
            continue
    else:
        await page.keyboard.press("Enter")

    await page.wait_for_load_state("domcontentloaded")


async def _extract_results_page(page: Page, base_url: str) -> list[RawGrant]:
    for selector in RESULT_CARD_SELECTORS:
        cards = page.locator(selector)
        count = await cards.count()
        if count > 0:
            results: list[RawGrant] = []
            for i in range(count):
                card = cards.nth(i)
                grant = await _extract_card(card, base_url)
                if grant:
                    results.append(grant)
            return results
    logger.warning("No result cards found using any known selector on %s", page.url)
    return []


async def _go_to_next_page(page: Page) -> bool:
    for selector in NEXT_PAGE_SELECTORS:
        locator = page.locator(selector).first
        try:
            if await locator.count() > 0 and await locator.is_visible():
                await locator.click()
                await page.wait_for_load_state("domcontentloaded")
                return True
        except PlaywrightTimeoutError:
            continue
    return False


async def search_grants(page: Page, base_url: str, keywords: list[str] | None = None) -> list[RawGrant]:
    """Run searches for each keyword, paginate, and collect raw grants.

    Rate-limited to one request per RATE_LIMIT_SECONDS (Phase 3.2). Returns
    a flat (un-deduplicated) list — deduplication happens in normalize.py.
    """
    keywords = keywords or PRIMARY_KEYWORDS
    all_raw: list[RawGrant] = []

    for keyword in keywords:
        logger.info("Searching GrantWatch for keyword: %r", keyword)
        try:
            await _run_search(page, base_url, keyword)
        except Exception:
            logger.exception("Search failed for keyword %r; skipping.", keyword)
            continue

        await asyncio.sleep(RATE_LIMIT_SECONDS)

        for page_num in range(1, MAX_PAGES_PER_KEYWORD + 1):
            results = await _extract_results_page(page, base_url)
            logger.info("Keyword %r page %d: %d results", keyword, page_num, len(results))
            all_raw.extend(results)

            if page_num < MAX_PAGES_PER_KEYWORD:
                advanced = await _go_to_next_page(page)
                if not advanced:
                    break
                await asyncio.sleep(RATE_LIMIT_SECONDS)
            else:
                break

    logger.info("Scraping complete: %d raw grant records collected.", len(all_raw))
    return all_raw
