from __future__ import annotations

import time

from ..config import MAX_STALLED_BATCHES, SUBAGENT_NAME, TARGET_VALID_JOBS
from ..models import BatchResult
from ..state import PersistentState
from .researcher import JobResearcher


class SupervisorAgent:
    def __init__(self, state_store: PersistentState) -> None:
        self.state_store = state_store

    def bootstrap(self) -> JobResearcher:
        return JobResearcher(self.state_store)

    def restart_researcher(self) -> JobResearcher:
        self.state_store.data["restarts"] = self.state_store.data.get("restarts", 0) + 1
        self.state_store.save()
        return JobResearcher(self.state_store)

    def verify(self, researcher: JobResearcher) -> tuple[bool, list[str]]:
        failures: list[str] = []
        if researcher.dataset.count() < TARGET_VALID_JOBS:
            failures.append(f"valid job count {researcher.dataset.count()} < {TARGET_VALID_JOBS}")
        if len(researcher.dataset.websites_used()) < 2:
            failures.append("fewer than 2 websites used")
        if not researcher.dataset.validate_required_fields():
            failures.append("required fields are incomplete")
        return not failures, failures

    def has_no_remaining_work(self) -> bool:
        queues = self.state_store.data["queues"]
        return not (queues["baidu_primary"] or queues["baidu_fallback"] or queues["bytedance_ids"])

    def all_pending_sites_cooling_down(self, researcher: JobResearcher) -> bool:
        pending_sites: set[str] = set()
        queues = self.state_store.data["queues"]
        if queues["baidu_primary"] or queues["baidu_fallback"]:
            pending_sites.add("talent.baidu.com")
        if queues["bytedance_ids"]:
            pending_sites.add("jobs.bytedance.com")
        return bool(pending_sites) and all(not researcher.site_is_available(site) for site in pending_sites)

    def assess_progress(
        self,
        researcher: JobResearcher,
        last_batch: BatchResult | None,
        previous_count: int,
        stalled_batches: int,
    ) -> dict[str, object]:
        success, failures = self.verify(researcher)
        if success:
            researcher.export_outputs()
            return {
                "researcher": researcher,
                "failures": failures,
                "previous_count": researcher.dataset.count(),
                "stalled_batches": stalled_batches,
                "done": True,
                "stop_reason": "criteria_met",
            }

        current_count = researcher.dataset.count()
        progress_made = current_count > previous_count or (last_batch.new_valid_jobs > 0 if last_batch else False)
        next_stalled_batches = stalled_batches + 1 if not last_batch or not last_batch.worked or not progress_made else 0

        if next_stalled_batches >= MAX_STALLED_BATCHES or self.has_no_remaining_work():
            if self.has_no_remaining_work():
                self.state_store.data["fallback_actions"].append(
                    f"Master observed no pending work before completion; current failures: {', '.join(failures)}. Restarted {SUBAGENT_NAME} from saved state."
                )
            elif self.all_pending_sites_cooling_down(researcher):
                sleep_seconds = min(max(researcher.next_site_availability_delay(), 1.0), 5.0)
                time.sleep(sleep_seconds)
                return {
                    "researcher": researcher,
                    "failures": failures,
                    "previous_count": current_count,
                    "stalled_batches": 0,
                    "done": False,
                    "stop_reason": "waiting_for_site_cooldown",
                }
            restarted = self.restart_researcher()
            success, failures = self.verify(restarted)
            if success:
                restarted.export_outputs()
            return {
                "researcher": restarted,
                "failures": failures,
                "previous_count": restarted.dataset.count(),
                "stalled_batches": 0,
                "done": success,
                "stop_reason": "restarted_after_stall" if next_stalled_batches >= MAX_STALLED_BATCHES else "restarted_after_empty_queue",
            }

        return {
            "researcher": researcher,
            "failures": failures,
            "previous_count": current_count,
            "stalled_batches": next_stalled_batches,
            "done": False,
            "stop_reason": "continue",
        }
