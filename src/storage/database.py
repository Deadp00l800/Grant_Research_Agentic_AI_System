"""
SQLite-backed historical tracking and diff engine (Phase 5).

Schema:
    grants: one row per unique grant (deduplicated by application_url -> id)
    runs:   one row per execution of the pipeline, for auditing/health checks
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterator, Optional

from src.models.grant import Grant, GrantStatus, GrantTier

logger = logging.getLogger("grant_research.storage")

SCHEMA = """
CREATE TABLE IF NOT EXISTS grants (
    id              TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    funder          TEXT NOT NULL,
    amount_min      REAL,
    amount_max      REAL,
    amount_text     TEXT,
    deadline        TEXT,
    deadline_type   TEXT,
    description     TEXT,
    eligibility_text TEXT,
    eligibility_501c3 INTEGER NOT NULL DEFAULT 0,
    application_url TEXT NOT NULL,
    posted_date     TEXT,
    score           INTEGER NOT NULL DEFAULT 0,
    tier            TEXT NOT NULL DEFAULT 'TIER_3',
    status          TEXT NOT NULL DEFAULT 'new',
    first_seen      TEXT NOT NULL,
    last_seen       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_timestamp   TEXT NOT NULL,
    grants_found    INTEGER NOT NULL DEFAULT 0,
    new_grants_count INTEGER NOT NULL DEFAULT 0,
    email_sent      INTEGER NOT NULL DEFAULT 0,
    notes           TEXT
);
"""


def make_grant_id(application_url: str) -> str:
    """Stable unique id derived from the application URL (Phase 3.3 dedup)."""
    return hashlib.sha256(application_url.strip().lower().encode("utf-8")).hexdigest()[:16]


@dataclass
class DiffResult:
    new_grants: list[Grant]
    updated_grants: list[Grant]
    unchanged_grants: list[Grant]


class GrantDatabase:
    def __init__(self, db_path: str = "data/grants.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    # ------------------------------------------------------------------
    # Diff logic (Phase 5.2)
    # ------------------------------------------------------------------
    def diff_and_upsert(self, scraped_grants: list[Grant]) -> DiffResult:
        """Compare scraped grants against the database.

        - Grants never seen before -> new_grants (status=new)
        - Grants seen before but with changed deadline/amount -> updated_grants
        - Otherwise -> unchanged_grants

        All grants are upserted with last_seen refreshed to now.
        """
        now = datetime.utcnow()
        new_grants: list[Grant] = []
        updated_grants: list[Grant] = []
        unchanged_grants: list[Grant] = []

        with self._connect() as conn:
            for grant in scraped_grants:
                grant.id = make_grant_id(grant.application_url)
                row = conn.execute(
                    "SELECT * FROM grants WHERE id = ?", (grant.id,)
                ).fetchone()

                if row is None:
                    grant.first_seen = now
                    grant.last_seen = now
                    grant.status = GrantStatus.NEW
                    new_grants.append(grant)
                    self._insert(conn, grant)
                    continue

                grant.first_seen = datetime.fromisoformat(row["first_seen"])
                grant.last_seen = now

                changed = (
                    str(row["deadline"]) != str(grant.deadline)
                    or row["amount_min"] != grant.amount_min
                    or row["amount_max"] != grant.amount_max
                )

                # Preserve manual status changes (applied/declined) made by staff
                existing_status = GrantStatus(row["status"])
                if existing_status in (GrantStatus.APPLIED, GrantStatus.DECLINED):
                    grant.status = existing_status
                else:
                    grant.status = GrantStatus.SEEN

                if changed:
                    updated_grants.append(grant)
                else:
                    unchanged_grants.append(grant)

                self._update(conn, grant)

        logger.info(
            "Diff complete: %d new, %d updated, %d unchanged",
            len(new_grants),
            len(updated_grants),
            len(unchanged_grants),
        )
        return DiffResult(new_grants, updated_grants, unchanged_grants)

    def _insert(self, conn: sqlite3.Connection, g: Grant) -> None:
        conn.execute(
            """
            INSERT INTO grants (
                id, title, funder, amount_min, amount_max, amount_text,
                deadline, deadline_type, description, eligibility_text,
                eligibility_501c3, application_url, posted_date, score,
                tier, status, first_seen, last_seen
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            self._row_values(g),
        )

    def _update(self, conn: sqlite3.Connection, g: Grant) -> None:
        conn.execute(
            """
            UPDATE grants SET
                title=?, funder=?, amount_min=?, amount_max=?, amount_text=?,
                deadline=?, deadline_type=?, description=?, eligibility_text=?,
                eligibility_501c3=?, application_url=?, posted_date=?, score=?,
                tier=?, status=?, first_seen=?, last_seen=?
            WHERE id=?
            """,
            self._row_values(g)[1:] + (g.id,),
        )

    @staticmethod
    def _row_values(g: Grant) -> tuple:
        return (
            g.id,
            g.title,
            g.funder,
            g.amount_min,
            g.amount_max,
            g.amount_text,
            g.deadline.isoformat() if g.deadline else None,
            g.deadline_type.value,
            g.description,
            g.eligibility_text,
            int(g.eligibility_501c3),
            g.application_url,
            g.posted_date.isoformat() if g.posted_date else None,
            g.score,
            g.tier.value,
            g.status.value,
            g.first_seen.isoformat() if g.first_seen else datetime.utcnow().isoformat(),
            g.last_seen.isoformat() if g.last_seen else datetime.utcnow().isoformat(),
        )

    # ------------------------------------------------------------------
    # Run logging (Phase 5.1 / 7.4)
    # ------------------------------------------------------------------
    def record_run(
        self,
        grants_found: int,
        new_grants_count: int,
        email_sent: bool,
        notes: str = "",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (run_timestamp, grants_found, new_grants_count, email_sent, notes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    datetime.utcnow().isoformat(),
                    grants_found,
                    new_grants_count,
                    int(email_sent),
                    notes,
                ),
            )

    def consecutive_empty_runs(self) -> int:
        """Count consecutive most-recent runs that found zero grants (Phase 7.4)."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT grants_found FROM runs ORDER BY id DESC LIMIT 10"
            ).fetchall()
        count = 0
        for row in rows:
            if row["grants_found"] == 0:
                count += 1
            else:
                break
        return count

    # ------------------------------------------------------------------
    # Data retention (Phase 8.3)
    # ------------------------------------------------------------------
    def purge_old_grants(self, retention_months: int = 18) -> int:
        """Delete grants whose deadline (or last_seen if no deadline) is
        older than `retention_months` months ago. Returns rows deleted."""
        cutoff = (datetime.utcnow() - timedelta(days=retention_months * 30)).date().isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                DELETE FROM grants
                WHERE COALESCE(deadline, last_seen) < ?
                """,
                (cutoff,),
            )
            deleted = cur.rowcount
        if deleted:
            logger.info("Purged %d grants older than %s months", deleted, retention_months)
        return deleted

    def get_grant(self, grant_id: str) -> Optional[Grant]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM grants WHERE id = ?", (grant_id,)).fetchone()
        return self._row_to_grant(row) if row else None

    @staticmethod
    def _row_to_grant(row: sqlite3.Row) -> Grant:
        return Grant(
            id=row["id"],
            title=row["title"],
            funder=row["funder"],
            amount_min=row["amount_min"],
            amount_max=row["amount_max"],
            amount_text=row["amount_text"],
            deadline=date.fromisoformat(row["deadline"]) if row["deadline"] else None,
            deadline_type=row["deadline_type"],
            description=row["description"] or "",
            eligibility_text=row["eligibility_text"],
            eligibility_501c3=bool(row["eligibility_501c3"]),
            application_url=row["application_url"],
            posted_date=date.fromisoformat(row["posted_date"]) if row["posted_date"] else None,
            score=row["score"],
            tier=GrantTier(row["tier"]),
            status=GrantStatus(row["status"]),
            first_seen=datetime.fromisoformat(row["first_seen"]),
            last_seen=datetime.fromisoformat(row["last_seen"]),
        )
