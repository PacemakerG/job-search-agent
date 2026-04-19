from __future__ import annotations

import csv
import json
from dataclasses import asdict
from typing import Any

from ..adapters import BaiduCampusAdapter, ByteDanceCampusAdapter
from ..config import (
    BAIDU_FALLBACK_BATCHES,
    BAIDU_KEYWORD_BATCHES,
    CONFIG_PATH,
    JOBS_CSV_PATH,
    JOBS_JSON_PATH,
    MASTER_MONITOR_INTERVAL_SECONDS,
    REPORT_PATH,
    SITE_FAILURE_COOLDOWN_AFTER,
    SITE_FAILURE_COOLDOWN_SECONDS,
    TASK_MAX_ATTEMPTS,
    TARGET_VALID_JOBS,
)
from ..dataset import Dataset
from ..models import BatchResult, JobRecord, PlannedAction
from ..state import PersistentState
from ..utils import ensure_output_dir, markdown_list, now_iso, now_ts


class JobResearcher:
    def __init__(self, state: PersistentState) -> None:
        self.state = state
        self.dataset = Dataset(existing=state.data.get("jobs") or [])
        self.baidu = BaiduCampusAdapter()
        self.bytedance = ByteDanceCampusAdapter(self._load_bytedance_seeds())
        self._hydrate_queues()

    def _load_bytedance_seeds(self) -> list[dict[str, str]]:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    def _hydrate_queues(self) -> None:
        queues = self.state.data["queues"]
        for queue_name in ("baidu_primary", "baidu_fallback", "bytedance_ids"):
            queues[queue_name] = [
                {
                    **task,
                    "attempts": int(task.get("attempts", 0)),
                }
                for task in queues[queue_name]
            ]
        if self.criteria_met():
            self.state.data["queues"] = queues
            return
        if not queues["baidu_primary"]:
            queues["baidu_primary"] = [
                {
                    "keyword": batch["keyword"],
                    "label": batch["label"],
                    "recruit_type": batch["recruit_type"],
                    "page": 1,
                    "total_pages": None,
                    "attempts": 0,
                }
                for batch in BAIDU_KEYWORD_BATCHES
            ]
        if not queues["bytedance_ids"]:
            queues["bytedance_ids"] = [
                {"job_id": job_id, "label": label, "attempts": 0}
                for job_id, label in self.bytedance.seed_job_ids()
            ]
        self.state.data["queues"] = queues

    @property
    def visited_job_ids(self) -> set[str]:
        return set(self.state.data.get("visited_job_ids") or [])

    @property
    def visited_urls(self) -> set[str]:
        return set(self.state.data.get("visited_urls") or [])

    def has_pending_queue(self, queue_name: str) -> bool:
        return bool(self.state.data["queues"][queue_name])

    def site_distribution(self) -> dict[str, int]:
        distribution: dict[str, int] = {}
        for record in self.dataset.records:
            distribution[record.source] = distribution.get(record.source, 0) + 1
        return distribution

    def site_health(self, site: str) -> dict[str, Any]:
        health = self.state.data.get("site_health") or {}
        return health.setdefault(
            site,
            {
                "consecutive_failures": 0,
                "last_attempt_at": "",
                "last_success_at": "",
                "last_error": "",
                "cooldown_until_ts": 0.0,
            },
        )

    def site_is_available(self, site: str) -> bool:
        return float(self.site_health(site).get("cooldown_until_ts", 0.0) or 0.0) <= now_ts()

    def site_health_summary(self) -> dict[str, dict[str, Any]]:
        summary: dict[str, dict[str, Any]] = {}
        for site, health in (self.state.data.get("site_health") or {}).items():
            summary[site] = {
                "consecutive_failures": health.get("consecutive_failures", 0),
                "cooldown_remaining_seconds": max(0, int((health.get("cooldown_until_ts", 0.0) or 0.0) - now_ts())),
                "last_success_at": health.get("last_success_at", ""),
                "last_error": health.get("last_error", ""),
            }
        return summary

    def next_site_availability_delay(self) -> float:
        cooldowns = [
            max(0.0, float(health.get("cooldown_until_ts", 0.0) or 0.0) - now_ts())
            for health in (self.state.data.get("site_health") or {}).values()
            if float(health.get("cooldown_until_ts", 0.0) or 0.0) > now_ts()
        ]
        return min(cooldowns) if cooldowns else 0.0

    def _touch_heartbeat(self) -> None:
        self.state.data["last_heartbeat"] = now_iso()

    def _record_keyword(self, label: str) -> None:
        used = set(self.state.data["used_keywords"])
        if label not in used:
            self.state.data["used_keywords"].append(label)
        strategies = set(self.state.data["keyword_strategies_used"])
        if label not in strategies:
            self.state.data["keyword_strategies_used"].append(label)

    def _add_job(self, record: JobRecord) -> bool:
        added = self.dataset.add(record)
        if added:
            self.state.data["jobs"] = [asdict(job) for job in self.dataset.records]
            visited_urls = self.visited_urls
            visited_urls.add(record.job_url)
            self.state.data["visited_urls"] = sorted(visited_urls)
            visited_websites = set(self.state.data["visited_websites"])
            visited_websites.add(record.source)
            self.state.data["visited_websites"] = sorted(visited_websites)
        return added

    def _mark_failure(self, key: str, message: str) -> None:
        failures = self.state.data["failed_attempts"]
        failures[key] = failures.get(key, 0) + 1
        if failures[key] == 1:
            self.state.data["fallback_actions"].append(message)

    def mark_failure(self, key: str, message: str) -> None:
        self._mark_failure(key, message)

    def record_keyword(self, label: str) -> None:
        self._record_keyword(label)

    def add_job_record(self, record: JobRecord) -> bool:
        return self._add_job(record)

    def _append_batch_history(self, result: BatchResult) -> None:
        self.state.data["batch_history"].append(
            {
                "timestamp": now_iso(),
                "site": result.site,
                "label": result.label,
                "new_valid_jobs": result.new_valid_jobs,
                "duplicate_hits": result.duplicate_hits,
                "notes": result.notes,
                "total_valid_jobs": self.dataset.count(),
                "website_coverage": len(self.dataset.websites_used()),
            }
        )

    def record_planner_decision(self, action: PlannedAction) -> None:
        self.state.data["planner_history"].append(
            {
                "timestamp": now_iso(),
                "action_type": action.action_type,
                "site": action.site,
                "notes": action.notes,
                "site_distribution": self.site_distribution(),
                "site_health": self.site_health_summary(),
                "total_valid_jobs": self.dataset.count(),
            }
        )

    def record_site_attempt(self, site: str) -> None:
        health = self.site_health(site)
        health["last_attempt_at"] = now_iso()

    def record_site_success(self, site: str) -> None:
        health = self.site_health(site)
        health["consecutive_failures"] = 0
        health["last_attempt_at"] = now_iso()
        health["last_success_at"] = now_iso()
        health["last_error"] = ""
        health["cooldown_until_ts"] = 0.0

    def record_site_failure(self, site: str, message: str) -> None:
        health = self.site_health(site)
        health["consecutive_failures"] = int(health.get("consecutive_failures", 0)) + 1
        health["last_attempt_at"] = now_iso()
        health["last_error"] = message
        if int(health["consecutive_failures"]) >= SITE_FAILURE_COOLDOWN_AFTER:
            health["cooldown_until_ts"] = now_ts() + SITE_FAILURE_COOLDOWN_SECONDS

    def requeue_or_dead_letter(
        self,
        queue_name: str,
        task: dict[str, Any],
        site: str,
        failure_key: str,
        message: str,
    ) -> str:
        attempts = int(task.get("attempts", 0)) + 1
        updated_task = {
            **task,
            "attempts": attempts,
            "last_error": message,
            "last_attempt_at": now_iso(),
        }
        self.mark_failure(failure_key, message)
        self.record_site_failure(site, message)
        if attempts < TASK_MAX_ATTEMPTS:
            self.state.data["queues"][queue_name].append(updated_task)
            return f"{message} | requeued attempt {attempts}/{TASK_MAX_ATTEMPTS}"

        self.state.data["dead_letters"].append(
            {
                "timestamp": now_iso(),
                "site": site,
                "queue_name": queue_name,
                "task": updated_task,
                "failure_key": failure_key,
                "message": message,
            }
        )
        return f"{message} | sent to dead-letter after {attempts} attempts"

    def snapshot(self) -> dict[str, Any]:
        return {
            "valid_jobs": self.dataset.count(),
            "websites_used": sorted(self.dataset.websites_used()),
            "duplicates_removed": self.dataset.duplicates_removed,
            "last_heartbeat": self.state.data["last_heartbeat"],
        }

    def criteria_met(self) -> bool:
        return (
            self.dataset.count() >= TARGET_VALID_JOBS
            and len(self.dataset.websites_used()) >= 2
            and self.dataset.validate_required_fields()
        )

    def prepare_iteration(self) -> None:
        self._touch_heartbeat()
        self.state.save()

    def complete_iteration(self, result: BatchResult) -> None:
        self._append_batch_history(result)
        self._touch_heartbeat()
        self.state.save()

    def activate_bytedance_expansion(self, action: str) -> None:
        if action not in self.state.data["fallback_actions"]:
            self.state.data["fallback_actions"].append(action)

    def ensure_fallback_baidu_tasks(self) -> None:
        queue = self.state.data["queues"]["baidu_fallback"]
        if not queue:
            queue.extend(
                {"keyword": batch["keyword"], "label": batch["label"], "recruit_type": batch["recruit_type"], "page": 1, "total_pages": None}
                for batch in BAIDU_FALLBACK_BATCHES
            )
            self.state.data["fallback_actions"].append("Added Baidu internship fallback keyword batches because primary campus batches alone were not sufficient.")

    def export_outputs(self) -> None:
        ensure_output_dir()
        rows = sorted(
            self.dataset.export_rows(),
            key=lambda row: (row["source"], row["company"], row["location"], row["title"]),
        )
        JOBS_JSON_PATH.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        with JOBS_CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["title", "company", "location", "salary", "tech_tags", "requirements", "source", "job_url"],
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        **row,
                        "tech_tags": "|".join(row["tech_tags"]),
                    }
                )

        batch_history = self.state.data["batch_history"]
        planner_history = self.state.data["planner_history"]
        keyword_strategies = self.state.data["keyword_strategies_used"]
        fallback_actions = self.state.data["fallback_actions"] or ["None"]
        site_distribution = self.site_distribution()
        site_health = self.site_health_summary()
        dead_letters = self.state.data.get("dead_letters") or []
        avg_confidence = "n/a"
        confidences = [
            float(record.metadata["evaluation_confidence"])
            for record in self.dataset.records
            if "evaluation_confidence" in record.metadata
        ]
        if confidences:
            avg_confidence = str(round(sum(confidences) / len(confidences), 3))
        report = f"""# Job Collection Report

- Total valid jobs: {self.dataset.count()}
- Websites used: {len(self.dataset.websites_used())}
- Website list: {", ".join(sorted(self.dataset.websites_used()))}
- Site distribution: {", ".join(f"{site}={count}" for site, count in sorted(site_distribution.items()))}
- Duplicates removed: {self.dataset.duplicates_removed}
- Dead-letter tasks: {len(dead_letters)}
- Average evaluation confidence: {avg_confidence}
- Master monitor interval: {MASTER_MONITOR_INTERVAL_SECONDS} seconds (checked after each completed batch in this local run)

## Keyword strategies used
{markdown_list(keyword_strategies)}

## Relevance judgment
- Accepted only campus, internship, or fresh-graduate friendly jobs.
- Required AI-oriented engineering signals in title or JD, such as AI, ML, LLM, NLP, CV, recommendation, search, multimodal, data mining, algorithm, or model training/inference.
- Rejected obviously non-AI roles such as generic product, operations, sales, HR, finance, frontend, backend, and test roles unless the title itself was clearly AI-engineering focused.

## Duplicate removal
- Removed duplicates by identical job URL.
- Removed duplicates by normalized title + company + location.

## Fallback actions
{markdown_list(fallback_actions)}

## Site health
{markdown_list([f"{site} | failures={data['consecutive_failures']} | cooldown={data['cooldown_remaining_seconds']}s | last_success={data['last_success_at'] or 'n/a'} | last_error={data['last_error'] or 'n/a'}" for site, data in sorted(site_health.items())])}

## Planner decisions
{markdown_list([f"{item['timestamp']} | {item['site']} | {item['action_type']} | {item['notes']}" for item in planner_history[-10:]]) or "- None"}

## Dead letters
{markdown_list([f"{item['timestamp']} | {item['site']} | {item['queue_name']} | {item['message']}" for item in dead_letters[-10:]]) or "- None"}

## Batch summary
{markdown_list([f"{item['timestamp']} | {item['site']} | {item['label']} | +{item['new_valid_jobs']} valid | {item['notes']}" for item in batch_history[-20:]])}
"""
        REPORT_PATH.write_text(report, encoding="utf-8")
        self.state.save()
