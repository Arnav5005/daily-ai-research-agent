from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Paper:
    paper_id: str
    title: str
    authors: list[str]
    published_at: datetime
    source: str
    paper_url: str
    pdf_url: str
    abstract: str
    research_area: str
    metadata: dict[str, str] = field(default_factory=dict)
