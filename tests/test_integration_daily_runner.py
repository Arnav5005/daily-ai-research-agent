from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

from config.settings import Settings
from paper_collector.models import Paper
from paper_ranker.ranker import PaperRanker
from scheduler.daily_runner import DailyResearchRunner
from storage.database import Database
from summarizer.report_builder import ReportBuilder


class FakeCollector:
    def collect_recent(self, now: datetime) -> list[Paper]:
        return [
            Paper(
                paper_id=f"p{index}",
                title=f"Novel Agent Paper {index}",
                authors=["Researcher"],
                published_at=datetime.now(timezone.utc),
                source="test",
                paper_url=f"https://example.com/{index}",
                pdf_url=f"https://example.com/{index}.pdf",
                abstract="Novel LLM agent reasoning, tool use, memory, benchmark, open-source code.",
                research_area="cs.AI",
            )
            for index in range(3)
        ]


class FakeOllama:
    def ensure_ready(self) -> str:
        return "qwen3:8b"

    def generate_json(self, prompt: str, system: str = "") -> dict[str, object]:
        return {
            "novelty": 8,
            "technical_depth": 8,
            "engineering_usefulness": 8,
            "industry_impact": 8,
            "open_source_potential": 7,
            "community_attention": 6,
            "rationale": "Strong local test candidate.",
        }

    def generate(self, prompt: str, system: str = "", temperature: float = 0.2) -> str:
        return "Executive Summary\nA concise local-only research summary."


class FakeSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, recipient: str, subject: str, body: str) -> None:
        self.sent.append((recipient, subject, body))


def test_daily_runner_sends_and_records_one_report(tmp_path) -> None:
    settings = replace(Settings(), database_path=tmp_path / "agent.sqlite3")
    database = Database(settings.database_path)
    ollama = FakeOllama()
    sender = FakeSender()
    runner = DailyResearchRunner(
        settings=settings,
        database=database,
        collector=FakeCollector(),
        ranker=PaperRanker(database, ollama),
        report_builder=ReportBuilder(ollama),
        sender=sender,
        ollama=ollama,
    )

    did_send = runner.run_once(datetime(2026, 6, 3, 11, 30, tzinfo=settings.tz))
    second_send = runner.run_once(datetime(2026, 6, 3, 12, 0, tzinfo=settings.tz))

    assert did_send
    assert not second_send
    assert len(sender.sent) == 1
    assert database.report_sent("2026-06-03")
