from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from config.settings import Settings
from scheduler.daily_runner import DailyResearchRunner


class StubDb:
    def __init__(self, sent: bool = False) -> None:
        self.sent = sent

    def report_sent(self, report_date: str) -> bool:
        return self.sent


def test_run_if_due_waits_until_7am() -> None:
    settings = replace(Settings(), target_hour=7, target_minute=0)
    runner = DailyResearchRunner(
        settings=settings,
        database=StubDb(),
        collector=None,
        ranker=None,
        report_builder=None,
        sender=None,
        ollama=None,
    )

    assert not runner.run_if_due(datetime(2026, 6, 3, 6, 59, tzinfo=settings.tz))


def test_run_if_due_skips_already_sent() -> None:
    settings = Settings()
    runner = DailyResearchRunner(
        settings=settings,
        database=StubDb(sent=True),
        collector=None,
        ranker=None,
        report_builder=None,
        sender=None,
        ollama=None,
    )

    assert not runner.run_if_due(datetime(2026, 6, 3, 11, 30, tzinfo=settings.tz))
