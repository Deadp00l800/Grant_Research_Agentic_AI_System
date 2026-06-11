"""
Email digest generation and delivery (Phase 6).

Renders an HTML (with plain-text fallback) digest of new grants using
Jinja2, then either sends it via SMTP (with retry) or writes it to a local
file when DRY_RUN is enabled.
"""

from __future__ import annotations

import logging
import smtplib
from datetime import date, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Sequence

from jinja2 import Environment, FileSystemLoader, select_autoescape
from tenacity import retry, stop_after_attempt, wait_exponential

from src.models.grant import Grant, GrantTier

logger = logging.getLogger("grant_research.email")

TEMPLATE_DIR = Path(__file__).parent / "templates"


def _format_amount(grant: Grant) -> str:
    if grant.amount_min is None and grant.amount_max is None:
        return grant.amount_text or "Not specified"
    if grant.amount_min == grant.amount_max:
        return f"${grant.amount_min:,.0f}"
    if grant.amount_min is None:
        return f"Up to ${grant.amount_max:,.0f}"
    if grant.amount_max is None:
        return f"${grant.amount_min:,.0f}+"
    return f"${grant.amount_min:,.0f} - ${grant.amount_max:,.0f}"


def _format_deadline(grant: Grant) -> tuple[str, bool]:
    """Returns (display_text, is_urgent)."""
    if grant.deadline is None:
        return "Rolling / Not specified", False

    days_remaining = (grant.deadline - date.today()).days
    display = grant.deadline.strftime("%B %d, %Y")
    urgent = 0 <= days_remaining < 14
    return display, urgent


def _summarize(description: str) -> str:
    """First two sentences (or up to ~200 chars) of the description."""
    if not description:
        return "No description provided."
    sentences = description.replace("\n", " ").split(". ")
    summary = ". ".join(sentences[:2]).strip()
    if not summary.endswith("."):
        summary += "."
    return summary[:300]


def _grant_view(grant: Grant) -> dict:
    deadline_display, deadline_urgent = _format_deadline(grant)
    return {
        "title": grant.title,
        "funder": grant.funder,
        "amount_display": _format_amount(grant),
        "deadline_display": deadline_display,
        "deadline_urgent": deadline_urgent,
        "score": grant.score,
        "summary": _summarize(grant.description),
        "application_url": grant.application_url,
    }


def render_digest(new_grants: Sequence[Grant]) -> tuple[str, str]:
    """Render (html_body, plain_text_body) for the given new grants."""
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("digest.html.j2")

    tier1 = [g for g in new_grants if g.tier == GrantTier.TIER_1]
    tier2 = [g for g in new_grants if g.tier == GrantTier.TIER_2]

    context = {
        "report_date": date.today().strftime("%B %d, %Y"),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M %Z") or datetime.now().isoformat(),
        "new_grants_count": len(new_grants),
        "tier1_count": len(tier1),
        "tier2_count": len(tier2),
        "tier1_grants": [_grant_view(g) for g in tier1],
        "tier2_grants": [_grant_view(g) for g in tier2],
    }

    html = template.render(**context)
    text = _render_plain_text(tier1, tier2, context)
    return html, text


def _render_plain_text(tier1: list[Grant], tier2: list[Grant], context: dict) -> str:
    lines = [
        "CUES FOR CANCER — DAILY GRANT DIGEST",
        f"Date: {context['report_date']}",
        "",
        f"{context['new_grants_count']} new grants found "
        f"({context['tier1_count']} Tier 1, {context['tier2_count']} Tier 2)",
        "",
    ]

    if tier1:
        lines.append("=== TIER 1 — IMMEDIATE APPLY ===")
        for g in tier1:
            deadline_display, _ = _format_deadline(g)
            lines += [
                f"- {g.title}",
                f"  Funder: {g.funder}",
                f"  Amount: {_format_amount(g)}",
                f"  Deadline: {deadline_display}",
                f"  Score: {g.score}/100",
                f"  Apply: {g.application_url}",
                f"  {_summarize(g.description)}",
                "",
            ]

    if tier2:
        lines.append("=== TIER 2 — STRONG MATCH ===")
        for g in tier2:
            deadline_display, _ = _format_deadline(g)
            lines.append(
                f"- {g.title} ({g.funder}) | {_format_amount(g)} | "
                f"Deadline: {deadline_display} | Score: {g.score}/100 | {g.application_url}"
            )
        lines.append("")

    if not tier1 and not tier2:
        lines.append("No new grants matched our relevance criteria today.")

    lines.append("--")
    lines.append("Cues for Cancer | Norfolk, VA | 501(c)(3) Nonprofit")
    lines.append(f"Generated automatically at {context['generated_at']}")
    return "\n".join(lines)


def save_preview(html: str, output_path: str = "data/digest_preview.html") -> str:
    """Write the HTML digest to a local file for DRY_RUN/test mode (Phase 6.4)."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    logger.info("Digest preview saved to %s", output_path)
    return output_path


@retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=20))
def send_email(
    html_body: str,
    text_body: str,
    subject: str,
    smtp_host: str,
    smtp_port: int,
    smtp_username: str,
    smtp_password: str,
    use_tls: bool,
    from_addr: str,
    to_addrs: list[str],
) -> None:
    """Send the digest via SMTP, retrying up to 3 times (Phase 6.3)."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = ", ".join(to_addrs)

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    logger.info("Connecting to SMTP server %s:%d", smtp_host, smtp_port)
    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        if use_tls:
            server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(from_addr, to_addrs, msg.as_string())

    logger.info("Email sent to %s", ", ".join(to_addrs))


def send_health_warning(
    message: str,
    smtp_host: str,
    smtp_port: int,
    smtp_username: str,
    smtp_password: str,
    use_tls: bool,
    from_addr: str,
    to_addrs: list[str],
    subject_prefix: str,
) -> None:
    """Send a plain-text warning email (Phase 7.4 health check)."""
    text_body = (
        "Grant Research Agentic AI System — Health Warning\n\n"
        f"{message}\n\n"
        "Please check the system logs for details."
    )
    send_email(
        html_body=f"<pre>{text_body}</pre>",
        text_body=text_body,
        subject=f"{subject_prefix} — Health Warning",
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_username=smtp_username,
        smtp_password=smtp_password,
        use_tls=use_tls,
        from_addr=from_addr,
        to_addrs=to_addrs,
    )
