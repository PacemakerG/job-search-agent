from __future__ import annotations

import re
import time
from typing import Any

from .config import OUTPUT_DIR


def ensure_output_dir() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def now_ts() -> float:
    return time.time()


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())


def collapse_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def clean_multiline(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line.strip()).strip()


def parse_job_id_from_url(url: str) -> str | None:
    match = re.search(r"/position/(\d+)/detail", url)
    return match.group(1) if match else None


def format_salary(min_salary: Any = None, max_salary: Any = None, currency: Any = None) -> str:
    if min_salary in (None, "", 0) and max_salary in (None, "", 0):
        return "未公开"

    parts: list[str] = []
    if min_salary not in (None, "", 0):
        parts.append(str(min_salary))
    if max_salary not in (None, "", 0):
        if parts:
            parts[-1] = f"{parts[-1]}-{max_salary}"
        else:
            parts.append(str(max_salary))
    if currency:
        parts.append(str(currency))
    return " ".join(parts) if parts else "未公开"


def normalize_title(title: str, location: str = "") -> str:
    result = collapse_text(title)
    result = re.sub(r"\(J\d+\)$", "", result, flags=re.IGNORECASE).strip()
    location_tokens: list[str] = []
    if location:
        location_tokens.append(location)
        if location.endswith("市"):
            location_tokens.append(location[:-1])
    for token in location_tokens:
        prefix = f"{token}-"
        if result.startswith(prefix):
            result = result[len(prefix) :].strip()
    return result


def markdown_list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)
