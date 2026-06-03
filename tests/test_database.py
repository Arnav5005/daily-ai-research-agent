from __future__ import annotations

from datetime import datetime, timezone

from paper_collector.models import Paper
from storage.database import Database


def test_database_prevents_resending_paper(tmp_path) -> None:
    database = Database(tmp_path / "agent.sqlite3")
    paper = Paper(
        paper_id="p1",
        title="Test Paper",
        authors=["A"],
        published_at=datetime.now(timezone.utc),
        source="test",
        paper_url="https://example.com",
        pdf_url="https://example.com/p.pdf",
        abstract="abstract",
        research_area="AI",
    )

    database.save_paper(paper)
    database.save_report_sent("2026-06-03", "Subject", "Body", ["p1"])

    assert database.report_sent("2026-06-03")
    assert database.already_sent_paper_ids() == {"p1"}
