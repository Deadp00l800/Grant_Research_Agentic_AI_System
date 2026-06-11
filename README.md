# Grant Research Agentic AI System — Cues for Cancer

An automated, agentic grant research system for **Cues for Cancer** (501(c)(3),
Norfolk, VA). It logs into [GrantWatch.com](https://www.grantwatch.com),
searches for grants relevant to cancer advocacy / creative-arts / community
health / Virginia nonprofits, scores each grant for relevance, tracks history
in SQLite to avoid duplicate alerts, and emails a daily HTML digest of new,
relevant opportunities.

---

## 1. Project Structure (Phase 1.1)

```
Grant_Research_Agentic_AI_System/
├── main.py                      # Pipeline orchestrator (login -> search -> score -> diff -> email)
├── scheduler.py                 # APScheduler daemon (daily 6:00 AM ET)
├── requirements.txt
├── .env.example                 # Copy to .env and fill in real values
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
├── data/                         # SQLite DB, session state, digest previews (gitignored)
├── logs/                         # Rotating daily logs, 30-day retention (gitignored)
├── .github/workflows/
│   └── daily_grant_search.yml    # GitHub Actions scheduling option
├── src/
│   ├── auth/grantwatch_auth.py        # Phase 2: login, session persistence, CAPTCHA/2FA detection
│   ├── scraper/grantwatch_scraper.py  # Phase 3: search + pagination + extraction
│   ├── scraper/normalize.py           # Phase 3.3: amount/date parsing, dedupe, exclusions
│   ├── scoring/relevance_scorer.py    # Phase 4: 0-100 relevance scoring + tiering
│   ├── storage/database.py            # Phase 5: SQLite schema + diff engine + retention
│   ├── email_digest/digest_generator.py  # Phase 6: HTML/text digest + SMTP delivery
│   ├── email_digest/templates/digest.html.j2
│   ├── models/grant.py                # Pydantic models (RawGrant, Grant, ScoreBreakdown)
│   ├── config/search_config.py        # Keywords, filters, scoring weights
│   ├── config/settings.py             # .env-driven settings (Pydantic)
│   └── utils/logging_config.py        # Rotating logger setup
└── tests/                        # Phase 9: pytest unit/integration/e2e tests
```

---

## 2. Setup (Phase 1)

### 2.1 Prerequisites
- Python 3.11+
- Git

### 2.2 Install dependencies

```bash
cd Grant_Research_Agentic_AI_System
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
```

### 2.3 Configure secrets

```bash
cp .env.example .env
```

Edit `.env` and replace every `[BRACKETED_PLACEHOLDER]`:

| Variable | Description |
|---|---|
| `GRANTWATCH_EMAIL` / `GRANTWATCH_PASSWORD` | Your GrantWatch.com login |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` | SMTP server (Gmail: use an [App Password](https://myaccount.google.com/apppasswords)) |
| `EMAIL_FROM` / `EMAIL_TO` | Sender and recipient(s), comma-separated |
| `DRY_RUN` | `true` while testing — writes `data/digest_preview.html` instead of emailing |
| `RELEVANCE_THRESHOLD` | Minimum score (0-100) to include a grant (default 60) |

**Never commit `.env`.** It is already in `.gitignore`.

### 2.4 First run (dry run)

```bash
python main.py --dry-run
```

This logs into GrantWatch (or prompts for manual login if a CAPTCHA/2FA is
detected — see Phase 2.3 below), searches all configured keywords, scores
results, stores them in `data/grants.db`, and writes the digest to
`data/digest_preview.html`. Open that file in a browser to preview the email.

---

## 3. Authentication (Phase 2)

`src/auth/grantwatch_auth.py`:

- Fills the email/password fields using a **selector fallback chain**
  (multiple candidate CSS selectors per field) so minor GrantWatch UI
  changes don't break login (Phase 8.2).
- After a successful login, saves cookies/local storage to
  `data/session_state.json` (`SESSION_STATE_PATH`). Subsequent runs reuse
  this file and skip the login form entirely if the session is still valid.
- Retries login up to 3 times with exponential backoff (2s, 4s, 8s) on
  timeouts.
- **CAPTCHA / 2FA detection**: if the page contains text matching common
  CAPTCHA or two-factor indicators, the run raises
  `ManualInterventionRequired` and exits with code `2` **without retrying**
  (retrying won't solve a CAPTCHA). See "Manual Login Fallback" below.

### Manual Login Fallback

If you see exit code `2` / a `ManualInterventionRequired` log entry:

1. On a machine with a GUI, run with `PLAYWRIGHT_HEADLESS=false` and
   manually complete the login (including CAPTCHA/2FA) in the opened browser.
2. After reaching the dashboard, the script will save
   `data/session_state.json` automatically (it calls
   `save_session_state` right after `login()` returns).
3. Copy `data/session_state.json` to your server/Pi/VPS at the path
   configured in `SESSION_STATE_PATH`.
4. Future runs will reuse this session until it expires.

---

## 4. Grant Discovery & Scraping (Phase 3)

`src/scraper/grantwatch_scraper.py` runs a separate search for each keyword
in `src/config/search_config.py` (`PRIMARY_KEYWORDS`), paginates up to 5
pages per keyword, and extracts: title, funder, amount, deadline,
description (first 300 chars), eligibility, application URL, and posted date.

- **Rate limiting**: `RATE_LIMIT_SECONDS = 2.0` — at least 2 seconds between
  page loads (Phase 3.2 / 8.2 TOS compliance).
- **Selector fallback**: every field has multiple candidate selectors tried
  in order (`FIELD_SELECTORS` dict).
- **Normalization** (`src/scraper/normalize.py`):
  - Amounts like `"$5,000 - $50,000"`, `"Up to $25K"` → `(min, max)` floats.
  - Deadlines parsed to ISO dates; `"rolling"`/`"ongoing"` → `DeadlineType.ROLLING`.
  - Deduplication by a hash of `application_url`.
  - Grants matching `EXCLUDE_TERMS` (individual-only, for-profit,
    international-only, etc.) are dropped.

---

## 5. Relevance Scoring (Phase 4)

`src/scoring/relevance_scorer.py` computes a 0-100 score from five weighted
components defined in `src/config/search_config.py`:

| Component | Weight | Logic |
|---|---|---|
| Keyword density | 30% | Title matches count double vs. description matches |
| Geography | 25% | Virginia/Hampton Roads terms > National terms > other |
| Eligibility | 20% | Confirmed 501(c)(3) > generic "nonprofit" mention > none |
| Deadline urgency | 15% | ≤30 days > 31-90 days > >90 days/unknown |
| Amount appropriateness | 10% | $5K-$500K ideal range |

**Tiers**:
- **Tier 1 (80-100)**: Immediate apply — featured as full cards in the email.
- **Tier 2 (60-79)**: Strong match — condensed list in the email.
- **Tier 3 (<60)**: Logged in SQLite but not emailed.

Only grants scoring ≥ `RELEVANCE_THRESHOLD` (default 60) are diffed/emailed.

---

## 6. Historical Tracking & Diff Engine (Phase 5)

`src/storage/database.py` creates two SQLite tables in `data/grants.db`:

- **`grants`**: one row per grant (deduped by URL hash), with `score`,
  `tier`, `status` (`new`/`seen`/`applied`/`declined`), `first_seen`,
  `last_seen`.
- **`runs`**: one row per pipeline execution — `grants_found`,
  `new_grants_count`, `email_sent`, for auditing and health checks.

On each run, `diff_and_upsert()`:
- Marks never-before-seen grants as **new** (these go in the email).
- Marks grants whose `deadline`/`amount` changed since last run as
  **updated** (logged, not re-emailed).
- Leaves manually-set `applied`/`declined` statuses untouched.

---

## 7. Email Digest (Phase 6)

`src/email_digest/digest_generator.py` + `templates/digest.html.j2`:

- Branded HTML email (Cues for Cancer purple header), with Tier 1 grants as
  full cards (title linked to application URL, funder, amount, deadline —
  highlighted red if <14 days, score, 2-sentence summary) and Tier 2 grants
  as a condensed list.
- Plain-text fallback generated alongside the HTML for clients that block HTML.
- SMTP delivery retries up to 3 times with exponential backoff.
- **Test mode**: `DRY_RUN=true` (or `python main.py --dry-run`) writes
  `data/digest_preview.html` instead of sending — open it in any browser.

---

## 8. Scheduling (Phase 7)

### Option A — System cron (Linux/Mac)

```bash
crontab -e
```

Add (runs daily at 6:00 AM ET — adjust `TZ` or the hour for your server's timezone):

```cron
TZ=America/New_York
0 6 * * * cd /path/to/Grant_Research_Agentic_AI_System && /path/to/.venv/bin/python main.py >> logs/cron.log 2>&1
```

### Option B — Python `schedule`/APScheduler daemon

```bash
python scheduler.py
```

Runs continuously (e.g. under `systemd`, `pm2`, or `tmux`) and fires the
pipeline every day at 06:00 `America/New_York` via APScheduler's `CronTrigger`.

Example `systemd` unit (`/etc/systemd/system/grant-research.service`):

```ini
[Unit]
Description=Cues for Cancer Grant Research Scheduler
After=network-online.target

[Service]
Type=simple
WorkingDirectory=/path/to/Grant_Research_Agentic_AI_System
ExecStart=/path/to/.venv/bin/python scheduler.py
Restart=on-failure
EnvironmentFile=/path/to/Grant_Research_Agentic_AI_System/.env

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now grant-research.service
```

### Option C — GitHub Actions

`.github/workflows/daily_grant_search.yml` runs the pipeline daily via a
cron trigger (10:00 UTC ≈ 6:00 AM ET) on `ubuntu-latest`. Configure these
**repository secrets**: `GRANTWATCH_EMAIL`, `GRANTWATCH_PASSWORD`,
`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `EMAIL_FROM`,
`EMAIL_TO`. The database and session state are cached between runs via
`actions/cache`.

> Note: GitHub Actions cron is UTC and does not adjust for daylight saving
> time. Adjust the cron expression seasonally, or trigger manually via the
> "Run workflow" button (`workflow_dispatch`).

### Logging & Health Checks (Phase 7.3 / 7.4)

- Logs rotate daily in `logs/grant_research.log`, keeping 30 days of history.
- If 3 consecutive runs find zero qualifying grants, a warning email is sent
  automatically (configurable via `HEALTH_CHECK_MAX_EMPTY_RUNS`) — this
  usually indicates GrantWatch changed its page structure or login is failing.

---

## 9. Security & Compliance (Phase 8)

- All credentials live in `.env` (gitignored), loaded via `python-dotenv`.
  Nothing is hardcoded.
- Rate limiting (2s between requests) and a max-pages-per-search cap respect
  GrantWatch's infrastructure.
- Selector fallback chains throughout the scraper/auth modules tolerate
  minor markup changes without crashing the whole pipeline.
- `purge_old_grants()` automatically deletes grant records older than
  `DATA_RETENTION_MONTHS` (default 18) on every run.
- Every pipeline run is recorded in the `runs` table and the rotating log
  files for audit purposes.

---

## 10. Testing (Phase 9)

```bash
pip install -r requirements.txt   # includes pytest, pytest-asyncio
pytest
```

- `tests/test_scoring.py` — relevance scoring unit tests.
- `tests/test_normalize.py` — amount/date parsing, dedupe, exclusions.
- `tests/test_scraper.py` — mock-Playwright extraction + selector fallback.
- `tests/test_database.py` — diff engine, retention, health-check counters.
- `tests/test_email.py` — HTML/text digest rendering.
- `tests/test_e2e_dry_run.py` — full pipeline (minus browser/network) in dry-run mode.

---

## 11. Deployment Options (Phase 10)

### 11.1 Local machine + cron
See Option A above. Simplest for a single staff laptop that's always on.

### 11.2 Raspberry Pi / home server
1. Install Python 3.11 (`pyenv` or Raspberry Pi OS Bookworm ships 3.11+).
2. Follow Section 2 setup steps (Playwright will install an ARM-compatible
   Chromium).
3. Use Option A (cron) or Option B (`systemd` service) above.

### 11.3 VPS (DigitalOcean / Linode / AWS EC2 t3.micro)
1. Provision a small Ubuntu 22.04+ instance.
2. `apt update && apt install -y python3.11 python3.11-venv git`
3. `git clone <your-repo>` and follow Section 2.
4. `python -m playwright install --with-deps chromium` (the `--with-deps`
   flag installs required system libraries).
5. Use the `systemd` service from Option B for resilience across reboots.

### 11.4 Docker

```bash
docker compose up -d --build       # starts the scheduler daemon
docker compose run --rm grant-research python main.py --dry-run   # one-off dry run
docker compose logs -f             # tail logs
```

`docker-compose.yml` mounts `./data` and `./logs` so the SQLite database,
session state, and logs persist across container restarts.
