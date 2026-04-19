from __future__ import annotations

import math

from ..models import BatchResult, PlannedAction
from .evaluator import JDEvaluatorAgent
from .researcher import JobResearcher


class SiteResearchAgent:
    def __init__(self, evaluator: JDEvaluatorAgent) -> None:
        self.evaluator = evaluator

    def execute(self, researcher: JobResearcher, action: PlannedAction) -> BatchResult:
        researcher.prepare_iteration()
        if action.action_type == "baidu_primary":
            result = self._run_baidu_task(researcher, "baidu_primary")
        elif action.action_type == "baidu_fallback":
            result = self._run_baidu_task(researcher, "baidu_fallback")
        elif action.action_type == "bytedance":
            result = self._run_bytedance_task(researcher)
        else:
            result = BatchResult(False, action.site, action.action_type, 0, 0, action.notes or "no pending work")
        researcher.complete_iteration(result)
        return result

    def _run_baidu_task(self, researcher: JobResearcher, queue_name: str) -> BatchResult:
        queue = researcher.state.data["queues"][queue_name]
        if not queue:
            return BatchResult(False, "talent.baidu.com", queue_name, 0, 0, "queue empty")

        task = queue.pop(0)
        label = task["label"]
        keyword = task["keyword"]
        recruit_type = task["recruit_type"]
        page = task["page"]
        researcher.record_keyword(label)
        researcher.record_site_attempt("talent.baidu.com")

        try:
            items, total = researcher.baidu.fetch_page(keyword, recruit_type, page)
        except Exception as exc:  # noqa: BLE001
            notes = researcher.requeue_or_dead_letter(
                queue_name=queue_name,
                task=task,
                site="talent.baidu.com",
                failure_key=f"baidu:{label}:{page}",
                message=f"Baidu batch failed for {label}: {exc}",
            )
            return BatchResult(True, "talent.baidu.com", label, 0, 0, notes)

        total_pages = int(math.ceil(total / 20))
        task["total_pages"] = total_pages
        duplicates = 0
        new_valid = 0
        for item in items:
            candidate = researcher.baidu.to_candidate(item, label, recruit_type)
            evaluation = self.evaluator.evaluate(candidate)
            if not evaluation.accepted:
                continue
            record = self.evaluator.to_record(candidate, evaluation)
            if researcher.add_job_record(record):
                new_valid += 1
            else:
                duplicates += 1

        researcher.record_site_success("talent.baidu.com")
        if page >= total_pages:
            pass
        else:
            task["page"] = page + 1
            task["attempts"] = 0
            queue.insert(0, task)
        return BatchResult(True, "talent.baidu.com", label, new_valid, duplicates, f"page {page}/{total_pages}")

    def _run_bytedance_task(self, researcher: JobResearcher) -> BatchResult:
        queue: list[dict[str, str]] = researcher.state.data["queues"]["bytedance_ids"]
        if not queue:
            return BatchResult(False, "jobs.bytedance.com", "seed-queue", 0, 0, "queue empty")

        task = queue.pop(0)
        job_id = task["job_id"]
        label = task["label"]
        if job_id in researcher.visited_job_ids:
            return BatchResult(True, "jobs.bytedance.com", label, 0, 1, "already visited")

        visited_job_ids = researcher.visited_job_ids
        visited_job_ids.add(job_id)
        researcher.state.data["visited_job_ids"] = sorted(visited_job_ids)
        researcher.record_keyword(label)
        researcher.record_site_attempt("jobs.bytedance.com")

        try:
            detail, related_jobs = researcher.bytedance.fetch_detail(job_id)
        except Exception as exc:  # noqa: BLE001
            notes = researcher.requeue_or_dead_letter(
                queue_name="bytedance_ids",
                task=task,
                site="jobs.bytedance.com",
                failure_key=f"bytedance:{job_id}",
                message=f"ByteDance detail fetch failed for {job_id}: {exc}",
            )
            return BatchResult(True, "jobs.bytedance.com", label, 0, 0, notes)

        duplicates = 0
        new_valid = 0
        candidate = researcher.bytedance.to_candidate(detail, label)
        evaluation = self.evaluator.evaluate(candidate)
        if evaluation.accepted:
            record = self.evaluator.to_record(candidate, evaluation)
            if researcher.add_job_record(record):
                new_valid += 1
            else:
                duplicates += 1

        researcher.record_site_success("jobs.bytedance.com")
        existing_queue_ids = {item["job_id"] for item in queue}
        for related_id in researcher.bytedance.related_job_ids(related_jobs):
            if related_id in visited_job_ids or related_id in existing_queue_ids:
                continue
            queue.append({"job_id": related_id, "label": f"{label} related", "attempts": 0})

        return BatchResult(True, "jobs.bytedance.com", label, new_valid, duplicates, f"related queued: {len(queue)}")
