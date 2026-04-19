from __future__ import annotations

from ..config import MIN_JOBS_PER_SITE, TARGET_VALID_JOBS
from ..models import PlannedAction
from .researcher import JobResearcher


class QueryPlannerAgent:
    BYTEDANCE_EXPANSION_ACTION = (
        "Activated ByteDance campus seed expansion to satisfy multi-website coverage and provide a secondary retrieval path."
    )

    def plan_next_action(self, researcher: JobResearcher) -> PlannedAction:
        site_distribution = researcher.site_distribution()
        baidu_jobs = site_distribution.get("talent.baidu.com", 0)
        bytedance_jobs = site_distribution.get("jobs.bytedance.com", 0)
        baidu_available = researcher.site_is_available("talent.baidu.com")
        bytedance_available = researcher.site_is_available("jobs.bytedance.com")
        needs_bytedance_balance = bytedance_jobs < MIN_JOBS_PER_SITE and researcher.has_pending_queue("bytedance_ids")
        if needs_bytedance_balance and baidu_jobs >= MIN_JOBS_PER_SITE and bytedance_available:
            researcher.activate_bytedance_expansion(self.BYTEDANCE_EXPANSION_ACTION)
            action = PlannedAction(
                action_type="bytedance",
                site="jobs.bytedance.com",
                queue_name="bytedance_ids",
                notes=(
                    "Prioritize the underrepresented ByteDance source to improve multi-site balance. "
                    f"Current distribution: Baidu={baidu_jobs}, ByteDance={bytedance_jobs}. "
                    f"Availability: Baidu={baidu_available}, ByteDance={bytedance_available}."
                ),
            )
            researcher.record_planner_decision(action)
            return action

        if researcher.has_pending_queue("baidu_primary") and baidu_available:
            action = PlannedAction(
                action_type="baidu_primary",
                site="talent.baidu.com",
                queue_name="baidu_primary",
                notes=(
                    "Prioritize primary Baidu search batches before fallback paths. "
                    f"Current distribution: Baidu={baidu_jobs}, ByteDance={bytedance_jobs}. "
                    f"Availability: Baidu={baidu_available}, ByteDance={bytedance_available}."
                ),
            )
            researcher.record_planner_decision(action)
            return action

        needs_more_jobs = researcher.dataset.count() < TARGET_VALID_JOBS
        needs_more_websites = len(researcher.dataset.websites_used()) < 2
        if needs_more_jobs or needs_more_websites:
            researcher.activate_bytedance_expansion(self.BYTEDANCE_EXPANSION_ACTION)
            if researcher.has_pending_queue("bytedance_ids") and bytedance_available:
                action = PlannedAction(
                    action_type="bytedance",
                    site="jobs.bytedance.com",
                    queue_name="bytedance_ids",
                    notes=(
                        "Use ByteDance seed expansion to improve site coverage and fill remaining target gaps. "
                        f"Current distribution: Baidu={baidu_jobs}, ByteDance={bytedance_jobs}. "
                        f"Availability: Baidu={baidu_available}, ByteDance={bytedance_available}."
                    ),
                )
                researcher.record_planner_decision(action)
                return action

            researcher.ensure_fallback_baidu_tasks()
            if researcher.has_pending_queue("baidu_fallback") and baidu_available:
                action = PlannedAction(
                    action_type="baidu_fallback",
                    site="talent.baidu.com",
                    queue_name="baidu_fallback",
                    notes=(
                        "ByteDance path is exhausted, so switch to internship-oriented Baidu fallback batches. "
                        f"Current distribution: Baidu={baidu_jobs}, ByteDance={bytedance_jobs}. "
                        f"Availability: Baidu={baidu_available}, ByteDance={bytedance_available}."
                    ),
                )
                researcher.record_planner_decision(action)
                return action

        if researcher.has_pending_queue("baidu_fallback") and baidu_available:
            action = PlannedAction(
                action_type="baidu_fallback",
                site="talent.baidu.com",
                queue_name="baidu_fallback",
                notes=(
                    "Fallback Baidu queue still has remaining work. "
                    f"Current distribution: Baidu={baidu_jobs}, ByteDance={bytedance_jobs}. "
                    f"Availability: Baidu={baidu_available}, ByteDance={bytedance_available}."
                ),
            )
            researcher.record_planner_decision(action)
            return action

        if researcher.has_pending_queue("baidu_primary") or researcher.has_pending_queue("baidu_fallback") or researcher.has_pending_queue("bytedance_ids"):
            action = PlannedAction(
                action_type="idle",
                site="system",
                notes=(
                    "Pending work exists but all eligible sites are cooling down after recent failures. "
                    f"Availability: Baidu={baidu_available}, ByteDance={bytedance_available}."
                ),
            )
            researcher.record_planner_decision(action)
            return action

        action = PlannedAction(
            action_type="idle",
            site="system",
            notes="No pending queues remain for any configured source.",
        )
        researcher.record_planner_decision(action)
        return action
