from __future__ import annotations

import argparse

from config.settings import settings
from logging_config.setup import configure_logging
from scheduler.daily_runner import DailyResearchRunner
from scheduler.service import run_daemon


def main() -> None:
    parser = argparse.ArgumentParser(description="Local daily AI research agent")
    parser.add_argument("--daemon", action="store_true", help="Run periodic background checks")
    parser.add_argument("--check-due", action="store_true", help="Run only if today's report is due")
    args = parser.parse_args()
    configure_logging(settings.log_level)

    if args.daemon:
        run_daemon()
        return

    runner = DailyResearchRunner.from_settings(settings)
    if args.check_due:
        runner.run_if_due()
    else:
        runner.run_once()


if __name__ == "__main__":
    main()
