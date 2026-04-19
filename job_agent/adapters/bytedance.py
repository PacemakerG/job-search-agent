from __future__ import annotations

import requests

from ..config import BYTEDANCE_BASE, BYTEDANCE_DETAIL_API, HTTP_TIMEOUT_SECONDS
from ..heuristics import is_ai_relevant, is_early_career_friendly
from ..http import build_retry_session
from ..models import JobCandidate
from ..utils import clean_multiline, collapse_text, format_salary, parse_job_id_from_url


class ByteDanceCampusAdapter:
    def __init__(self, seeds: list[dict[str, str]]) -> None:
        self.seed_specs = seeds
        self.session = build_retry_session()

    def seed_job_ids(self) -> list[tuple[str, str]]:
        ids: list[tuple[str, str]] = []
        for seed in self.seed_specs:
            job_url = seed["job_url"]
            job_id = parse_job_id_from_url(job_url)
            if job_id:
                ids.append((job_id, seed["query_label"]))
        return ids

    def fetch_detail(self, job_id: str) -> tuple[dict, list[dict]]:
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Referer": f"{BYTEDANCE_BASE}/campus/position/{job_id}/detail",
            "accept-language": "zh-CN,zh;q=0.9",
        }
        response = self.session.get(
            BYTEDANCE_DETAIL_API.format(job_id=job_id),
            params={"portal_type": 3, "with_recommend": "true"},
            headers=headers,
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("code") != 0:
            raise RuntimeError(f"ByteDance detail request failed for {job_id}: {payload}")
        data = payload["data"]
        return data["job_post_detail"], data.get("recommend_job_post_List") or []

    def _city_name(self, detail: dict) -> str:
        city_info = detail.get("city_info") or {}
        name = city_info.get("i18n_name") or city_info.get("name")
        if name:
            return str(name)
        city_list = detail.get("city_list") or []
        if city_list:
            return " / ".join(item.get("i18n_name") or item.get("name") for item in city_list if item)
        return "未注明"

    def _recruit_metadata(self, detail: dict) -> dict[str, object]:
        recruit = detail.get("recruit_type") or {}
        parent = recruit.get("parent") or {}
        return {
            "recruit_name": recruit.get("i18n_name") or recruit.get("name", ""),
            "recruit_parent_name": parent.get("i18n_name") or parent.get("name", ""),
            "channel_online_status": detail.get("channel_online_status"),
        }

    def to_candidate(self, detail: dict, query_label: str) -> JobCandidate:
        title = collapse_text(detail.get("title", ""))
        requirements = clean_multiline(detail.get("requirement", "")) or "未公开"
        description = clean_multiline(detail.get("description", ""))
        metadata = self._recruit_metadata(detail)
        metadata["query_label"] = query_label
        job_info = detail.get("job_post_info") or {}
        return JobCandidate(
            title=title,
            company="字节跳动",
            location=self._city_name(detail),
            salary=format_salary(job_info.get("min_salary"), job_info.get("max_salary"), job_info.get("currency")),
            requirements=requirements,
            description=description,
            source="jobs.bytedance.com",
            job_url=f"{BYTEDANCE_BASE}/campus/position/{detail['id']}/detail",
            metadata=metadata,
        )

    def related_job_ids(self, related_jobs: list[dict]) -> list[str]:
        ids: list[str] = []
        for item in related_jobs:
            metadata = self._recruit_metadata(item)
            title = collapse_text(item.get("title", ""))
            requirements = clean_multiline(item.get("requirement", ""))
            description = clean_multiline(item.get("description", ""))
            relevant, _ = is_ai_relevant(title, requirements, description)
            if not relevant:
                continue
            if not is_early_career_friendly("jobs.bytedance.com", metadata, title, requirements):
                continue
            if item.get("id"):
                ids.append(str(item["id"]))
        return ids
