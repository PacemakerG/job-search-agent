from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .utils import normalize_title


@dataclass
class JobRecord:
    title: str
    company: str
    location: str
    salary: str
    tech_tags: list[str]
    requirements: str
    source: str
    job_url: str
    relevance_score: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def normalized_title(self) -> str:
        return normalize_title(self.title, self.location)

    def export_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "salary": self.salary,
            "tech_tags": self.tech_tags,
            "requirements": self.requirements,
            "source": self.source,
            "job_url": self.job_url,
        }


@dataclass
class BatchResult:
    worked: bool
    site: str
    label: str
    new_valid_jobs: int
    duplicate_hits: int
    notes: str = ""


@dataclass
class JobCandidate:
    title: str
    company: str
    location: str
    salary: str
    requirements: str
    description: str
    source: str
    job_url: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class JobEvaluation:
    accepted: bool
    relevance_score: int
    tech_tags: list[str]
    requirements_summary: str
    confidence: float
    early_career_friendly: bool
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PlannedAction:
    action_type: str
    site: str
    queue_name: str | None = None
    notes: str = ""
