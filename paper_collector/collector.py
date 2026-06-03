from __future__ import annotations

import logging
from datetime import datetime, timedelta

from config.settings import settings
from paper_collector.arxiv_collector import ArxivCollector
from paper_collector.feed_collector import FeedCollector
from paper_collector.models import Paper
from storage.database import Database


LOGGER = logging.getLogger(__name__)


class PaperCollector:
    def __init__(self, database: Database) -> None:
        self.database = database
        self.collectors = [ArxivCollector(), FeedCollector()]

    def collect_recent(self, now: datetime) -> list[Paper]:
        since = now - timedelta(hours=settings.lookback_hours)
        all_papers: list[Paper] = []
        for collector in self.collectors:
            try:
                all_papers.extend(collector.collect(since, settings.max_candidates))
            except Exception as exc:
                LOGGER.exception("Collector %s failed: %s", collector.__class__.__name__, exc)
        unique = self._deduplicate(all_papers)
        sent = self.database.already_sent_paper_ids()
        fresh = [paper for paper in unique if paper.paper_id not in sent]
        for paper in fresh:
            self.database.save_paper(paper)
        LOGGER.info("Collected %d unique unsent candidates", len(fresh))
        return fresh

    def _deduplicate(self, papers: list[Paper]) -> list[Paper]:
        seen: set[str] = set()
        unique: list[Paper] = []
        for paper in papers:
            key = self._canonical_key(paper)
            if key in seen:
                continue
            seen.add(key)
            unique.append(paper)
        return unique

    @staticmethod
    def _canonical_key(paper: Paper) -> str:
        normalized_title = "".join(ch.lower() for ch in paper.title if ch.isalnum())
        return normalized_title or paper.paper_id
