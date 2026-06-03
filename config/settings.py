from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    email_address: str = os.getenv("EMAIL_ADDRESS", "")
    email_password: str = os.getenv("EMAIL_PASSWORD", "")
    report_recipient: str = os.getenv("REPORT_RECIPIENT", "rpaper5005@gmail.com")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_models: list[str] = field(
        default_factory=lambda: [
            model.strip()
            for model in os.getenv(
                "OLLAMA_MODELS", "qwen3:8b,gemma3:latest,llama3.3:8b"
            ).split(",")
            if model.strip()
        ]
    )
    database_path: Path = Path(os.getenv("DATABASE_PATH", "data/research_agent.sqlite3"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    run_timezone: str = os.getenv("RUN_TIMEZONE", "Asia/Kolkata")
    target_hour: int = int(os.getenv("TARGET_HOUR", "7"))
    target_minute: int = int(os.getenv("TARGET_MINUTE", "0"))
    check_interval_minutes: int = int(os.getenv("CHECK_INTERVAL_MINUTES", "30"))
    lookback_hours: int = int(os.getenv("LOOKBACK_HOURS", "24"))
    max_candidates: int = int(os.getenv("MAX_CANDIDATES", "60"))

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.run_timezone)


settings = Settings()
