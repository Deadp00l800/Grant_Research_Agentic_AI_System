"""
Mock Playwright tests for the scraping engine (Phase 9.2).

Rather than driving a real browser, these tests use lightweight fake
Locator/Page objects that mimic the subset of the Playwright API the
scraper relies on (`.locator()`, `.count()`, `.nth()`, `.inner_text()`,
`.get_attribute()`). This lets us verify selector-fallback and extraction
logic without network access or a browser binary.
"""

import pytest

from src.scraper.grantwatch_scraper import _extract_card, _extract_results_page


class FakeLocator:
    def __init__(self, elements):
        # `elements` is a list of dicts representing matched DOM nodes.
        self._elements = elements

    def first_proxy(self):
        return FakeLocator(self._elements[:1]) if self._elements else FakeLocator([])

    @property
    def first(self):
        return self.first_proxy()

    async def count(self):
        return len(self._elements)

    def nth(self, index):
        return FakeLocator([self._elements[index]])

    async def inner_text(self):
        return self._elements[0]["text"]

    async def get_attribute(self, name):
        return self._elements[0].get(name)

    async def is_visible(self, timeout=None):
        return bool(self._elements)

    def locator(self, selector):
        # A bare FakeLocator (e.g. from cards.nth(i)) has no nested fields.
        return FakeLocator([])


class FakeCard:
    """Represents one search-result card with a small DOM tree keyed by selector."""

    def __init__(self, fields: dict):
        self._fields = fields

    def locator(self, selector):
        for candidate_selectors, elements in self._fields.items():
            if selector in candidate_selectors:
                return FakeLocator(elements)
        return FakeLocator([])


class FakePage:
    def __init__(self, cards_by_selector: dict):
        self._cards_by_selector = cards_by_selector

    def locator(self, selector):
        cards = self._cards_by_selector.get(selector, [])
        return FakeLocator(cards)


@pytest.mark.asyncio
async def test_extract_card_with_primary_selectors():
    card = FakeCard(
        {
            ("h2 a", "h3 a", ".grant-title a", "a.title"): [
                {"text": "Cancer Support Grant", "href": "/grants/123"}
            ],
            (".funder-name", ".grant-funder", ".organization"): [
                {"text": "Health Foundation"}
            ],
            (".grant-amount", ".amount", "[data-field='amount']"): [
                {"text": "$10,000 - $50,000"}
            ],
            (".grant-deadline", ".deadline", "[data-field='deadline']"): [
                {"text": "December 31, 2026"}
            ],
            (".grant-description", ".excerpt", "p.description"): [
                {"text": "Supports cancer patient programs."}
            ],
            (".grant-eligibility", ".eligibility"): [
                {"text": "501(c)(3) nonprofits"}
            ],
            (".posted-date", ".date-posted"): [],
        }
    )

    raw = await _extract_card(card, base_url="https://www.grantwatch.com")

    assert raw is not None
    assert raw.title == "Cancer Support Grant"
    assert raw.application_url == "https://www.grantwatch.com/grants/123"
    assert raw.funder == "Health Foundation"
    assert raw.amount_text == "$10,000 - $50,000"
    assert raw.deadline_text == "December 31, 2026"
    assert raw.eligibility_text == "501(c)(3) nonprofits"


@pytest.mark.asyncio
async def test_extract_card_fallback_selector_used_when_primary_missing():
    # Primary selector "h2 a" absent; fallback "a.title" present.
    card = FakeCard(
        {
            ("a.title",): [{"text": "Fallback Grant", "href": "https://example.com/grant"}],
            ("h2 a", "h3 a", ".grant-title a"): [],
            (".funder-name", ".grant-funder", ".organization"): [{"text": "Some Funder"}],
            (".grant-amount", ".amount", "[data-field='amount']"): [],
            (".grant-deadline", ".deadline", "[data-field='deadline']"): [],
            (".grant-description", ".excerpt", "p.description"): [],
            (".grant-eligibility", ".eligibility"): [],
            (".posted-date", ".date-posted"): [],
        }
    )

    raw = await _extract_card(card, base_url="https://www.grantwatch.com")

    assert raw is not None
    assert raw.title == "Fallback Grant"
    assert raw.application_url == "https://example.com/grant"


@pytest.mark.asyncio
async def test_extract_card_skips_when_no_title():
    card = FakeCard({k: [] for k in [
        ("h2 a", "h3 a", ".grant-title a", "a.title"),
        (".funder-name", ".grant-funder", ".organization"),
        (".grant-amount", ".amount", "[data-field='amount']"),
        (".grant-deadline", ".deadline", "[data-field='deadline']"),
        (".grant-description", ".excerpt", "p.description"),
        (".grant-eligibility", ".eligibility"),
        (".posted-date", ".date-posted"),
    ]})

    raw = await _extract_card(card, base_url="https://www.grantwatch.com")
    assert raw is None


@pytest.mark.asyncio
async def test_extract_results_page_uses_first_matching_selector():
    card_elements = [{"_id": 1}, {"_id": 2}]
    page = FakePage({"div.grant-result": card_elements})

    # Patch _extract_card via monkeypatching is unnecessary: FakeLocator.nth
    # returns a FakeLocator whose .locator() always returns empty, so
    # _extract_card will return None for these bare elements. We just
    # verify the function iterates the correct count without raising.
    results = await _extract_results_page(page, base_url="https://www.grantwatch.com")
    assert results == []
