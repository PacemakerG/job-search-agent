from __future__ import annotations

from typing import Any

import requests

from ..config import BAIDU_BASE, BAIDU_LIST_API, BAIDU_LIST_PAGE, HTTP_TIMEOUT_SECONDS
from ..http import build_retry_session
from ..models import JobCandidate
from ..utils import clean_multiline, collapse_text


class BaiduCampusAdapter:
    def __init__(self) -> None:
        self.sessions: dict[str, requests.Session] = {}

    def _session(self, recruit_type: str) -> requests.Session:
        if recruit_type not in self.sessions:
            session = build_retry_session()
            session.get(
                f"{BAIDU_LIST_PAGE}?recruitType={recruit_type}",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=HTTP_TIMEOUT_SECONDS,
            )
            self.sessions[recruit_type] = session
        return self.sessions[recruit_type]

    def fetch_page(self, keyword: str, recruit_type: str, page: int) -> tuple[list[dict[str, Any]], int]:
        session = self._session(recruit_type)
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
            "Referer": f"{BAIDU_LIST_PAGE}?recruitType={recruit_type}",
            "Origin": BAIDU_BASE,
            "X-Requested-With": "XMLHttpRequest",
        }
        payload = {
            "recruitType": recruit_type,
            "workPlace": "",
            "pageSize": "20",
            "keyWord": keyword,
            "postType": "",
            "curPage": str(page),
            "projectType": "",
        }
        response = session.post(BAIDU_LIST_API, data=payload, headers=headers, timeout=HTTP_TIMEOUT_SECONDS)
        response.raise_for_status()
        data = response.json()
        if data.get("status") != "ok":
            raise RuntimeError(f"Baidu request failed: {data.get('message', 'unknown error')}")
        body = data["data"]
        total = int(body["total"])
        return body["list"], total

    def to_candidate(self, item: dict[str, Any], keyword_label: str, recruit_type: str) -> JobCandidate:
        title = collapse_text(item.get("name", ""))
        location = collapse_text(item.get("workPlace", "")) or "未注明"
        requirements = clean_multiline(item.get("serviceCondition", "")) or "未公开"
        description = clean_multiline(item.get("workContent", ""))
        metadata = {
            "recruit_type": recruit_type,
            "keyword_label": keyword_label,
            "keyword": keyword_label,
        }
        return JobCandidate(
            title=title,
            company="百度",
            location=location,
            salary="未公开",
            requirements=requirements,
            description=description,
            source="talent.baidu.com",
            job_url=f"{BAIDU_BASE}/jobs/detail/{recruit_type}/{item['postId']}",
            metadata=metadata,
        )
