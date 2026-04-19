from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import SUBAGENT_NAME
from .utils import ensure_output_dir, now_iso


def default_site_health() -> dict[str, dict[str, Any]]:
    return {
        "talent.baidu.com": {
            "consecutive_failures": 0,
            "last_attempt_at": "",
            "last_success_at": "",
            "last_error": "",
            "cooldown_until_ts": 0.0,
        },
        "jobs.bytedance.com": {
            "consecutive_failures": 0,
            "last_attempt_at": "",
            "last_success_at": "",
            "last_error": "",
            "cooldown_until_ts": 0.0,
        },
    }


def default_state() -> dict[str, Any]:
    return {
        "subagent_name": SUBAGENT_NAME,
        "jobs": [],
        "used_keywords": [],
        "visited_urls": [],
        "visited_job_ids": [],
        "visited_websites": [],
        "failed_attempts": {},
        "dead_letters": [],
        "batch_history": [],
        "planner_history": [],
        "keyword_strategies_used": [],
        "fallback_actions": [],
        "restarts": 0,
        "last_heartbeat": now_iso(),
        "site_health": default_site_health(),
        "queues": {
            "baidu_primary": [],
            "baidu_fallback": [],
            "bytedance_ids": [],
        },
    }


class PersistentState:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return default_state()

        loaded = json.loads(self.path.read_text(encoding="utf-8"))
        state = default_state()
        for key, value in loaded.items():
            if key == "queues" and isinstance(value, dict):
                state["queues"] = {**state["queues"], **value}
            elif key == "site_health" and isinstance(value, dict):
                default_health = default_site_health()
                merged_health: dict[str, Any] = {}
                for site, site_state in default_health.items():
                    merged_health[site] = {**site_state, **(value.get(site) or {})}
                state["site_health"] = merged_health
            else:
                state[key] = value
        return state

    def save(self) -> None:
        ensure_output_dir()
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
