from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from paper_collector.models import Paper
from storage.database import Database
from summarizer.ollama_client import OllamaClient


LOGGER = logging.getLogger(__name__)

TOPIC_WEIGHTS = {
    "agent": 1.2,
    "reasoning": 1.15,
    "retrieval": 1.05,
    "rag": 1.05,
    "tool": 1.0,
    "memory": 1.0,
    "reinforcement": 1.05,
    "robot": 1.0,
    "multimodal": 1.05,
    "inference": 1.05,
    "distributed": 0.95,
    "synthetic": 0.95,
    "alignment": 1.0,
    "safety": 1.0,
    "llm": 1.1,
    "large language model": 1.15,
}


@dataclass(frozen=True)
class RankingScore:
    novelty: float
    technical_depth: float
    engineering_usefulness: float
    industry_impact: float
    open_source_potential: float
    community_attention: float
    total_score: float
    rationale: str


@dataclass(frozen=True)
class RankedPaper:
    paper: Paper
    score: RankingScore


class PaperRanker:
    def __init__(self, database: Database, ollama: OllamaClient) -> None:
        self.database = database
        self.ollama = ollama

    def select_top_two(self, papers: list[Paper]) -> list[RankedPaper]:
        ranked = [RankedPaper(paper=paper, score=self.score_paper(paper)) for paper in papers]
        ranked.sort(key=lambda item: item.score.total_score, reverse=True)
        selected = ranked[:2]
        for item in ranked:
            self.database.save_score(item.paper.paper_id, item.score)
        LOGGER.info("Selected %d top papers", len(selected))
        return selected

    def score_paper(self, paper: Paper) -> RankingScore:
        heuristic = self._heuristic_score(paper)
        try:
            assisted = self._ollama_score(paper)
            return self._merge_scores(heuristic, assisted)
        except Exception as exc:
            LOGGER.warning("Local LLM ranking assist failed for %s: %s", paper.paper_id, exc)
            return heuristic

    def _heuristic_score(self, paper: Paper) -> RankingScore:
        text = f"{paper.title} {paper.abstract}".lower()
        topic_boost = sum(weight for token, weight in TOPIC_WEIGHTS.items() if token in text)
        novelty = 5.0 + min(3.0, len(re.findall(r"\b(new|novel|first|state-of-the-art|sota)\b", text)))
        technical = 5.0 + min(3.0, len(re.findall(r"\b(theorem|benchmark|architecture|training|optimization|algorithm)\b", text)))
        engineering = 4.5 + min(3.5, len(re.findall(r"\b(code|open-source|github|system|inference|serving|tool)\b", text)))
        impact = 4.5 + min(3.5, topic_boost)
        open_source = 4.0 + min(4.0, len(re.findall(r"\b(code|github|dataset|open-source|release)\b", text)))
        community = 4.0 + min(2.5, len(re.findall(r"\b(benchmark|leaderboard|hugging face|github)\b", text)))
        total = (
            novelty * 0.22
            + technical * 0.22
            + engineering * 0.18
            + impact * 0.18
            + open_source * 0.12
            + community * 0.08
        )
        return RankingScore(
            novelty=novelty,
            technical_depth=technical,
            engineering_usefulness=engineering,
            industry_impact=impact,
            open_source_potential=open_source,
            community_attention=community,
            total_score=round(total, 3),
            rationale="Deterministic weighted heuristic based on topic priority and research signals.",
        )

    def _ollama_score(self, paper: Paper) -> RankingScore:
        prompt = f"""
Score this AI research candidate from 1 to 10 on each dimension.
Return strict JSON only with keys: novelty, technical_depth, engineering_usefulness,
industry_impact, open_source_potential, community_attention, rationale.

Title: {paper.title}
Area: {paper.research_area}
Abstract: {paper.abstract[:5000]}
"""
        data = self.ollama.generate_json(
            prompt,
            system="You are a rigorous AI research program committee reviewer.",
        )
        values = {
            "novelty": float(data.get("novelty", 5)),
            "technical_depth": float(data.get("technical_depth", 5)),
            "engineering_usefulness": float(data.get("engineering_usefulness", 5)),
            "industry_impact": float(data.get("industry_impact", 5)),
            "open_source_potential": float(data.get("open_source_potential", 5)),
            "community_attention": float(data.get("community_attention", 5)),
        }
        total = (
            values["novelty"] * 0.22
            + values["technical_depth"] * 0.22
            + values["engineering_usefulness"] * 0.18
            + values["industry_impact"] * 0.18
            + values["open_source_potential"] * 0.12
            + values["community_attention"] * 0.08
        )
        return RankingScore(
            **values,
            total_score=round(total, 3),
            rationale=str(data.get("rationale", "Local LLM assisted score."))[:1000],
        )

    def _merge_scores(self, heuristic: RankingScore, assisted: RankingScore) -> RankingScore:
        def avg(left: float, right: float) -> float:
            return round((left * 0.45) + (right * 0.55), 3)

        merged = {
            "novelty": avg(heuristic.novelty, assisted.novelty),
            "technical_depth": avg(heuristic.technical_depth, assisted.technical_depth),
            "engineering_usefulness": avg(
                heuristic.engineering_usefulness, assisted.engineering_usefulness
            ),
            "industry_impact": avg(heuristic.industry_impact, assisted.industry_impact),
            "open_source_potential": avg(
                heuristic.open_source_potential, assisted.open_source_potential
            ),
            "community_attention": avg(
                heuristic.community_attention, assisted.community_attention
            ),
        }
        total = (
            merged["novelty"] * 0.22
            + merged["technical_depth"] * 0.22
            + merged["engineering_usefulness"] * 0.18
            + merged["industry_impact"] * 0.18
            + merged["open_source_potential"] * 0.12
            + merged["community_attention"] * 0.08
        )
        return RankingScore(
            **merged,
            total_score=round(total, 3),
            rationale=f"{assisted.rationale} Heuristic cross-check included.",
        )
