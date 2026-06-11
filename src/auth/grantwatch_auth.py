"""
GrantWatch.com authentication module (Phase 2).

Handles login via Playwright, persists session state (cookies/local storage)
to avoid re-authenticating on every run, detects CAPTCHA/2FA challenges and
flags them for manual intervention, and retries with exponential backoff.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from playwright.async_api import BrowserContext, Page, TimeoutError as PlaywrightTimeoutError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

logger = logging.getLogger("grant_research.auth")


class ManualInterventionRequired(Exception):
    """Raised when GrantWatch presents a CAPTCHA, 2FA, or other blocker
    that automation cannot solve. The run should pause and notify a human.
    """


class LoginFailed(Exception):
    """Raised when login fails for a reason that retrying will not fix
    (e.g. invalid credentials)."""


# Selector fallback strategy: GrantWatch may change their markup, so each
# field has multiple candidate selectors tried in order (Phase 3.2 / 8.2).
EMAIL_SELECTORS = [
    "input[name='email']",
    "input#email",
    "input[type='email']",
    "input[name='username']",
]
PASSWORD_SELECTORS = [
    "input[name='password']",
    "input#password",
    "input[type='password']",
]
SUBMIT_SELECTORS = [
    "button[type='submit']",
    "input[type='submit']",
    "button:has-text('Log In')",
    "button:has-text('Sign In')",
]

# Phrases that indicate a CAPTCHA or 2FA challenge is present.
CAPTCHA_INDICATORS = ["captcha", "recaptcha", "hcaptcha", "verify you are human"]
TWO_FACTOR_INDICATORS = [
    "two-factor",
    "2fa",
    "verification code",
    "enter the code",
    "one-time password",
]


async def _first_visible_locator(page: Page, selectors: list[str], timeout: int = 5000):
    """Try each selector in order, returning the first that becomes visible.

    Implements the "selector fallback strategy" required by the spec so a
    minor GrantWatch markup change doesn't break the whole pipeline.
    """
    for selector in selectors:
        locator = page.locator(selector).first
        try:
            await locator.wait_for(state="visible", timeout=timeout)
            return locator
        except PlaywrightTimeoutError:
            continue
    raise LoginFailed(f"None of the expected selectors were found: {selectors}")


async def _detect_blockers(page: Page) -> None:
    """Raise ManualInterventionRequired if a CAPTCHA or 2FA prompt is visible."""
    content = (await page.content()).lower()

    for term in CAPTCHA_INDICATORS:
        if term in content:
            raise ManualInterventionRequired(
                f"CAPTCHA detected on {page.url}. Manual login required: "
                "log in manually in a real browser, then export storage_state "
                "to the SESSION_STATE_PATH file."
            )

    for term in TWO_FACTOR_INDICATORS:
        if term in content:
            raise ManualInterventionRequired(
                f"Two-factor authentication prompt detected on {page.url}. "
                "Manual login required: log in manually, then export "
                "storage_state to the SESSION_STATE_PATH file."
            )


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=30),
    retry=retry_if_exception_type((PlaywrightTimeoutError, LoginFailed)),
)
async def login(
    context: BrowserContext,
    base_url: str,
    email: str,
    password: str,
) -> Page:
    """Log into GrantWatch.com and return an authenticated Page.

    Retries up to 3 times with exponential backoff (2s, 4s, 8s, ...) on
    timeouts or transient login failures. CAPTCHA/2FA are NOT retried —
    they raise ManualInterventionRequired immediately so the run can pause
    and notify a human (Phase 2.1, 2.3).
    """
    page = await context.new_page()
    login_url = f"{base_url.rstrip('/')}/login"

    logger.info("Navigating to login page: %s", login_url)
    await page.goto(login_url, wait_until="domcontentloaded")
    await _detect_blockers(page)

    if await _is_logged_in(page):
        logger.info("Already authenticated via existing session state.")
        return page

    email_field = await _first_visible_locator(page, EMAIL_SELECTORS)
    password_field = await _first_visible_locator(page, PASSWORD_SELECTORS)

    await email_field.fill(email)
    await password_field.fill(password)

    submit_button = await _first_visible_locator(page, SUBMIT_SELECTORS)
    await submit_button.click()

    try:
        await page.wait_for_load_state("networkidle", timeout=15000)
    except PlaywrightTimeoutError:
        pass  # some SPAs never go fully idle; fall through to checks below

    await _detect_blockers(page)

    if not await _is_logged_in(page):
        raise LoginFailed("Login form submitted but session does not appear authenticated.")

    logger.info("Login successful.")
    return page


async def _is_logged_in(page: Page) -> bool:
    """Heuristic check for an authenticated session: look for a logout
    link/button or an account/dashboard element. Selector fallback applies.
    """
    indicators = [
        "a:has-text('Log Out')",
        "a:has-text('Logout')",
        "a:has-text('My Account')",
        "a[href*='logout']",
        "a[href*='dashboard']",
    ]
    for selector in indicators:
        try:
            if await page.locator(selector).first.is_visible(timeout=1000):
                return True
        except PlaywrightTimeoutError:
            continue
    return False


async def save_session_state(context: BrowserContext, session_state_path: str) -> None:
    """Persist cookies/local storage so future runs can skip login (Phase 2.2)."""
    Path(session_state_path).parent.mkdir(parents=True, exist_ok=True)
    await context.storage_state(path=session_state_path)
    logger.info("Session state saved to %s", session_state_path)


def session_state_exists(session_state_path: str) -> bool:
    return os.path.isfile(session_state_path) and os.path.getsize(session_state_path) > 0
