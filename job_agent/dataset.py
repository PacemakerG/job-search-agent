from __future__ import annotations

from typing import Any

from .models import JobRecord


class Dataset:
    def __init__(self, existing: list[dict[str, Any]] | None = None) -> None:
        self.records: list[JobRecord] = []
        self.url_keys: set[str] = set()
        self.identity_keys: set[str] = set()
        self.duplicates_removed = 0
        if existing:
            for raw in existing:
                self.add(JobRecord(**raw))

    def add(self, record: JobRecord) -> bool:
        identity_key = "|".join(
            [
                record.normalized_title.lower(),
                record.company.strip().lower(),
                record.location.strip().lower(),
            ]
        )
        url_key = record.job_url.strip()
        if url_key in self.url_keys or identity_key in self.identity_keys:
            self.duplicates_removed += 1
            return False
        self.records.append(record)
        self.url_keys.add(url_key)
        self.identity_keys.add(identity_key)
        return True

    def export_rows(self) -> list[dict[str, Any]]:
        return [record.export_dict() for record in self.records]

    def validate_required_fields(self) -> bool:
        required = {"title", "company", "location", "salary", "tech_tags", "requirements", "source", "job_url"}
        for row in self.export_rows():
            if set(row) != required:
                return False
            if any(row[field] in (None, "") for field in ["title", "company", "location", "salary", "requirements", "source", "job_url"]):
                return False
            if not isinstance(row["tech_tags"], list):
                return False
        return True

    def websites_used(self) -> set[str]:
        return {record.source for record in self.records}

    def count(self) -> int:
        return len(self.records)
