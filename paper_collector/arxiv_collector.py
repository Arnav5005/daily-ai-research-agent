from __future__ import annotations

import logging
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

import feedparser
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from paper_collector.models import Paper


LOGGER = logging.getLogger(__name__)
ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "cs.RO", "stat.ML"]


class ArxivCollector:
    base_url = "https://export.arxiv.org/api/query"

    @retry(wait=wait_exponential(multiplier=1, min=2, max=30), stop=stop_after_attempt(3))
    def collect(self, since: datetime, max_results: int = 80) -> list[Paper]:
        query = " OR ".join(f"cat:{category}" for category in ARXIV_CATEGORIES)
        params = urlencode(
            {
                "search_query": query,
                "start": 0,
                "max_results": max_results,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
        )
        response = requests.get(f"{self.base_url}?{params}", timeout=30)
        response.raise_for_status()
        parsed = feedparser.parse(response.text)
        papers: list[Paper] = []
        lower_bound = since - timedelta(minutes=5)
        for entry in parsed.entries:
            published = parsedate_to_datetime(entry.published)
            if published.tzinfo is None:
                published = published.replace(tzinfo=since.tzinfo)
            if published < lower_bound:
                continue
            paper_id = entry.id.rsplit("/", 1)[-1]
            authors = [author.name for author in getattr(entry, "authors", [])]
            tags = [tag.term for tag in getattr(entry, "tags", [])]
            pdf_url = next(
                (
                    link.href
                    for link in getattr(entry, "links", [])
                    if getattr(link, "type", "") == "application/pdf"
                ),
                entry.id.replace("/abs/", "/pdf/"),
            )
            papers.append(
                Paper(
                    paper_id=paper_id,
                    title=" ".join(entry.title.split()),
                    authors=authors,
                    published_at=published,
                    source="arXiv",
                    paper_url=entry.id,
                    pdf_url=pdf_url,
                    abstract=" ".join(entry.summary.split()),
                    research_area=", ".join(tags[:3]) or "AI",
                    metadata={"categories": ",".join(tags)},
                )
            )
        LOGGER.info("Collected %d recent arXiv papers", len(papers))
        return papers
