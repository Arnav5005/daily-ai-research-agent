from __future__ import annotations

from datetime import datetime, timezone

from paper_collector.models import Paper
from paper_ranker.ranker import PaperRanker


class FakeDb:
    def save_score(self, paper_id: str, score: object) -> None:
        self.last = (paper_id, score)


class FailingOllama:
    def generate_json(self, prompt: str, system: str = "") -> dict[str, object]:
        raise RuntimeError("offline")


def test_ranker_selects_high_signal_agent_paper() -> None:
    low = Paper(
        paper_id="low",
        title="A Small Survey of AI Education",
        authors=["A"],
        published_at=datetime.now(timezone.utc),
        source="test",
        paper_url="https://example.com/low",
        pdf_url="",
        abstract="A survey with minor observations.",
        research_area="AI",
    )
    high = Paper(
        paper_id="high",
        title="Novel Agentic Reasoning System with Tool Use and Memory",
        authors=["B"],
        published_at=datetime.now(timezone.utc),
        source="test",
        paper_url="https://example.com/high",
        pdf_url="",
        abstract="We present a new benchmark, architecture, open-source code, inference system, and GitHub release for LLM agents.",
        research_area="cs.AI",
    )
    ranker = PaperRanker(FakeDb(), FailingOllama())

    selected = ranker.select_top_two([low, high])

    assert selected[0].paper.paper_id == "high"
    assert len(selected) == 2
