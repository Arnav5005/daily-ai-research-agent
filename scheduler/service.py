from __future__ import annotations

import logging
import time
from datetime import datetime

from config.settings import settings
from scheduler.daily_runner import DailyResearchRunner


LOGGER = logging.getLogger(__name__)


def run_daemon() -> None:
    runner = DailyResearchRunner.from_settings(settings)
    LOGGER.info("Starting lightweight scheduler loop")
    while True:
        try:
            runner.run_if_due(datetime.now(settings.tz))
        except Exception as exc:
            LOGGER.error("Scheduled check failed: %s", exc)
        time.sleep(settings.check_interval_minutes * 60)
