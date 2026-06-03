from __future__ import annotations

from datetime import datetime, timezone

import pytest

from summarizer.report_builder import ReportBuilder


class FakeOllama:
    def generate(self, prompt: str, system: str = "", temperature: float = 0.2) -> str:
        return "Executive Summary\nLocal summary."


def test_report_builder_requires_exactly_two_papers() -> None:
    builder = ReportBuilder(FakeOllama())

    with pytest.raises(ValueError):
        builder.build("2026-06-03", [])
