from __future__ import annotations

import logging
from datetime import datetime

from config.settings import Settings
from email_sender.gmail_sender import GmailSender
from paper_collector.collector import PaperCollector
from paper_ranker.ranker import PaperRanker
from storage.database import Database
from summarizer.ollama_client import OllamaClient
from summarizer.report_builder import ReportBuilder


LOGGER = logging.getLogger(__name__)


class DailyResearchRunner:
    def __init__(
        self,
        settings: Settings,
        database: Database,
        collector: PaperCollector,
        ranker: PaperRanker,
        report_builder: ReportBuilder,
        sender: GmailSender,
        ollama: OllamaClient,
    ) -> None:
        self.settings = settings
        self.database = database
        self.collector = collector
        self.ranker = ranker
        self.report_builder = report_builder
        self.sender = sender
        self.ollama = ollama

    @classmethod
    def from_settings(cls, settings: Settings) -> "DailyResearchRunner":
        database = Database(settings.database_path)
        ollama = OllamaClient(settings.ollama_base_url, settings.ollama_models)
        return cls(
            settings=settings,
            database=database,
            collector=PaperCollector(database),
            ranker=PaperRanker(database, ollama),
            report_builder=ReportBuilder(ollama),
            sender=GmailSender(settings.email_address, settings.email_password),
            ollama=ollama,
        )

    def run_if_due(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(self.settings.tz)
        report_date = now.date().isoformat()
        subject = f"Daily AI Research Brief - {report_date}"
        if self.database.report_sent(report_date):
            LOGGER.info("Report already sent for %s; doing nothing", report_date)
            return False
        if not self._scheduled_time_has_arrived(now):
            LOGGER.info("Scheduled time has not arrived for %s", report_date)
            return False
        return self.run_once(now)

    def run_once(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(self.settings.tz)
        report_date = now.date().isoformat()
        subject = f"Daily AI Research Brief - {report_date}"
        if self.database.report_sent(report_date):
            LOGGER.info("Report already sent for %s; doing nothing", report_date)
            return False
        if not self.database.mark_report_running(report_date, subject):
            LOGGER.info("Another run already owns report date %s", report_date)
            return False
        try:
            self.ollama.ensure_ready()
            candidates = self.collector.collect_recent(now)
            ranked = self.ranker.select_top_two(candidates)
            report = self.report_builder.build(report_date, ranked)
            self.sender.send(self.settings.report_recipient, report.subject, report.body)
            self.database.save_report_sent(report_date, report.subject, report.body, report.paper_ids)
            self.database.save_delivery(
                report_date, self.settings.report_recipient, report.subject, "sent"
            )
            return True
        except Exception as exc:
            LOGGER.exception("Daily report failed: %s", exc)
            self.database.save_report_failed(report_date, subject, str(exc))
            self.database.save_delivery(
                report_date, self.settings.report_recipient, subject, "failed", str(exc)
            )
            raise

    def _scheduled_time_has_arrived(self, now: datetime) -> bool:
        scheduled = now.replace(
            hour=self.settings.target_hour,
            minute=self.settings.target_minute,
            second=0,
            microsecond=0,
        )
        return now >= scheduled
