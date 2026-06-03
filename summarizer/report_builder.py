from __future__ import annotations

import logging
from dataclasses import dataclass

from paper_ranker.ranker import RankedPaper
from summarizer.ollama_client import OllamaClient


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class Report:
    subject: str
    body: str
    paper_ids: list[str]


class ReportBuilder:
    def __init__(self, ollama: OllamaClient) -> None:
        self.ollama = ollama

    def build(self, report_date: str, ranked_papers: list[RankedPaper]) -> Report:
        if len(ranked_papers) != 2:
            raise ValueError(f"Expected exactly 2 papers, got {len(ranked_papers)}")
        subject = f"Daily AI Research Brief - {report_date}"
        paper_sections = [self._paper_section(item, index + 1) for index, item in enumerate(ranked_papers)]
        impact = self._industry_impact(ranked_papers)
        body = "\n\n".join(
            [
                subject,
                "Selected using local collection, SQLite deduplication, weighted ranking, and Ollama-only analysis.",
                *paper_sections,
                impact,
            ]
        )
        return Report(subject=subject, body=body, paper_ids=[item.paper.paper_id for item in ranked_papers])

    def _paper_section(self, ranked: RankedPaper, index: int) -> str:
        paper = ranked.paper
        prompt = f"""
Write a high-quality research brief for an AI engineer. Use these exact headings:
Executive Summary
Why It Matters
Technical Breakdown
Core Innovations
Key Findings
Applications
Limitations
Difficulty Score (1-10)
Reading Time Estimate
Actionable Takeaways for AI Engineers

Be specific, concise, and do not invent unavailable facts. If a detail is unknown,
say it is not clear from the metadata.

Title: {paper.title}
Authors: {", ".join(paper.authors)}
Publication Date: {paper.published_at.date().isoformat()}
Research Area: {paper.research_area}
URL: {paper.paper_url}
PDF: {paper.pdf_url}
Abstract: {paper.abstract[:7000]}
Ranking score: {ranked.score.total_score}
Ranking rationale: {ranked.score.rationale}
"""
        summary = self.ollama.generate(
            prompt,
            system="You summarize AI research papers for senior software engineers.",
        )
        metadata = "\n".join(
            [
                f"## Paper {index}: {paper.title}",
                f"Title: {paper.title}",
                f"Authors: {', '.join(paper.authors) or 'Unknown'}",
                f"Publication Date: {paper.published_at.date().isoformat()}",
                f"Research Area: {paper.research_area}",
                f"Paper URL: {paper.paper_url}",
                f"PDF URL: {paper.pdf_url or 'Not available'}",
                f"Weighted Ranking Score: {ranked.score.total_score}/10",
            ]
        )
        return f"{metadata}\n\n{summary}"

    def _industry_impact(self, ranked_papers: list[RankedPaper]) -> str:
        joined = "\n\n".join(
            f"{item.paper.title}\n{item.paper.abstract[:2500]}" for item in ranked_papers
        )
        prompt = f"""
Based on these two selected AI research papers, write the final report section with
exact headings:
Industry Impact
Engineer Notes

Under Industry Impact answer:
- Which industries may benefit?
- Which startups could emerge?
- Which products could be built?

Under Engineer Notes answer:
- Should a software engineer read these papers?
- Why does it matter?

Papers:
{joined}
"""
        return self.ollama.generate(
            prompt,
            system="You connect AI research to engineering and product impact.",
        )
