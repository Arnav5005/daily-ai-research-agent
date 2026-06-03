from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def initialize(self) -> None:
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with sqlite3.connect(self.path) as conn:
            conn.executescript(schema)

    def report_sent(self, report_date: str) -> bool:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT status FROM reports WHERE report_date = ?", (report_date,)
            ).fetchone()
            return bool(row and row["status"] == "sent")

    def mark_report_running(self, report_date: str, subject: str) -> bool:
        with self.connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO reports(report_date, subject, body, status)
                    VALUES (?, ?, '', 'running')
                    """,
                    (report_date, subject),
                )
                return True
            except sqlite3.IntegrityError:
                row = conn.execute(
                    "SELECT status FROM reports WHERE report_date = ?", (report_date,)
                ).fetchone()
                if not row or row["status"] in {"sent", "running"}:
                    return False
                if row["status"] == "failed":
                    conn.execute(
                        """
                        UPDATE reports
                        SET status = 'running',
                            subject = ?,
                            error = NULL,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE report_date = ?
                        """,
                        (subject, report_date),
                    )
                    return True
                return False

    def save_report_sent(
        self, report_date: str, subject: str, body: str, paper_ids: list[str]
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO reports(report_date, subject, body, status, sent_at)
                VALUES (?, ?, ?, 'sent', CURRENT_TIMESTAMP)
                ON CONFLICT(report_date) DO UPDATE SET
                    subject = excluded.subject,
                    body = excluded.body,
                    status = 'sent',
                    sent_at = CURRENT_TIMESTAMP,
                    error = NULL,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (report_date, subject, body),
            )
            for paper_id in paper_ids:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO sent_papers(paper_id, report_date)
                    VALUES (?, ?)
                    """,
                    (paper_id, report_date),
                )

    def save_report_failed(self, report_date: str, subject: str, error: str) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO reports(report_date, subject, body, status, error)
                VALUES (?, ?, '', 'failed', ?)
                ON CONFLICT(report_date) DO UPDATE SET
                    status = 'failed',
                    error = excluded.error,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (report_date, subject, error),
            )

    def save_delivery(
        self, report_date: str, recipient: str, subject: str, status: str, error: str = ""
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO delivery_history(
                    report_date, recipient, subject, status, provider, error
                ) VALUES (?, ?, ?, ?, 'gmail_smtp', ?)
                """,
                (report_date, recipient, subject, status, error),
            )

    def save_paper(self, paper: object) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO papers(
                    paper_id, title, authors, published_at, source,
                    paper_url, pdf_url, abstract, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    paper.paper_id,
                    paper.title,
                    ", ".join(paper.authors),
                    paper.published_at.isoformat(),
                    paper.source,
                    paper.paper_url,
                    paper.pdf_url,
                    paper.abstract,
                    json.dumps(paper.metadata, ensure_ascii=True),
                ),
            )

    def already_sent_paper_ids(self) -> set[str]:
        with self.connect() as conn:
            rows = conn.execute("SELECT paper_id FROM sent_papers").fetchall()
            return {row["paper_id"] for row in rows}

    def save_score(self, paper_id: str, score: object) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO ranking_scores(
                    paper_id, novelty, technical_depth, engineering_usefulness,
                    industry_impact, open_source_potential, community_attention,
                    total_score, rationale
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    paper_id,
                    score.novelty,
                    score.technical_depth,
                    score.engineering_usefulness,
                    score.industry_impact,
                    score.open_source_potential,
                    score.community_attention,
                    score.total_score,
                    score.rationale,
                ),
            )
