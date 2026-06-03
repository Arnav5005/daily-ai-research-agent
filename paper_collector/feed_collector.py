from __future__ import annotations

import logging
import re
from datetime import datetime
from email.utils import parsedate_to_datetime

import feedparser
import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from paper_collector.models import Paper


LOGGER = logging.getLogger(__name__)

RESEARCH_FEEDS: dict[str, str] = {
    "Hugging Face Papers": "https://huggingface.co/papers/rss",
    "OpenAI Research": "https://openai.com/research/rss.xml",
    "Anthropic Research": "https://www.anthropic.com/news/rss.xml",
    "Google DeepMind Research": "https://deepmind.google/discover/blog/rss.xml",
    "Meta AI Research": "https://ai.meta.com/research/publications/rss/",
    "NVIDIA Research": "https://research.nvidia.com/rss.xml",
    "Apple ML Research": "https://machinelearning.apple.com/rss.xml",
    "Microsoft Research": "https://www.microsoft.com/en-us/research/feed/",
}

MARKETING_TERMS = re.compile(
    r"\b(launch|announc|press release|webinar|event|product update|customer story)\b",
    re.IGNORECASE,
)
RESEARCH_TERMS = re.compile(
    r"\b(paper|arxiv|research|model|training|benchmark|algorithm|dataset|inference)\b",
    re.IGNORECASE,
)


class FeedCollector:
    @retry(wait=wait_exponential(multiplier=1, min=2, max=20), stop=stop_after_attempt(2))
    def _fetch(self, url: str) -> str:
        response = requests.get(url, timeout=25, headers={"User-Agent": "local-ai-research-agent/1.0"})
        response.raise_for_status()
        return response.text

    def collect(self, since: datetime, max_results: int = 80) -> list[Paper]:
        papers: list[Paper] = []
        for source, url in RESEARCH_FEEDS.items():
            try:
                parsed = feedparser.parse(self._fetch(url))
            except Exception as exc:  # pragma: no cover - network-dependent
                LOGGER.warning("Skipping %s feed after fetch failure: %s", source, exc)
                continue
            for entry in parsed.entries[:max_results]:
                paper = self._entry_to_paper(source, entry, since)
                if paper:
                    papers.append(paper)
        LOGGER.info("Collected %d recent research-feed papers/posts", len(papers))
        return papers

    def _entry_to_paper(self, source: str, entry: object, since: datetime) -> Paper | None:
        published_raw = getattr(entry, "published", "") or getattr(entry, "updated", "")
        if not published_raw:
            return None
        published = parsedate_to_datetime(published_raw)
        if published.tzinfo is None:
            published = published.replace(tzinfo=since.tzinfo)
        if published < since:
            return None
        title = " ".join(getattr(entry, "title", "").split())
        summary_html = getattr(entry, "summary", "")
        summary = BeautifulSoup(summary_html, "html.parser").get_text(" ", strip=True)
        combined = f"{title} {summary}"
        if MARKETING_TERMS.search(combined) and not RESEARCH_TERMS.search(combined):
            return None
        if not RESEARCH_TERMS.search(combined):
            return None
        link = getattr(entry, "link", "")
        paper_id = f"{source}:{link or title}".lower()
        return Paper(
            paper_id=paper_id,
            title=title,
            authors=[source],
            published_at=published,
            source=source,
            paper_url=link,
            pdf_url=self._find_pdf(entry),
            abstract=summary[:3000],
            research_area="AI Research",
            metadata={"feed_source": source},
        )

    def _find_pdf(self, entry: object) -> str:
        for link in getattr(entry, "links", []):
            href = getattr(link, "href", "")
            if href.endswith(".pdf") or getattr(link, "type", "") == "application/pdf":
                return href
        return ""
