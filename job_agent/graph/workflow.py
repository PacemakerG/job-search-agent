from __future__ import annotations

from typing import Literal

try:
    from langgraph.graph import END, START, StateGraph
except ModuleNotFoundError as exc:  # pragma: no cover - import failure only happens without dependencies installed
    raise ModuleNotFoundError("langgraph is required. Install dependencies with `pip install -r requirements.txt`.") from exc

from ..agents.planner import QueryPlannerAgent
from ..agents.site_research import SiteResearchAgent
from ..agents.supervisor import SupervisorAgent
from .state import MasterGraphState

def build_master_workflow(
    supervisor: SupervisorAgent,
    planner: QueryPlannerAgent,
    site_researcher: SiteResearchAgent,
):
    def bootstrap(_: MasterGraphState) -> MasterGraphState:
        researcher = supervisor.bootstrap()
        success, failures = supervisor.verify(researcher)
        if success:
            researcher.export_outputs()
        return {
            "researcher": researcher,
            "planned_action": None,
            "last_batch": None,
            "failures": failures,
            "previous_count": researcher.dataset.count(),
            "stalled_batches": 0,
            "done": success,
            "stop_reason": "criteria_met_from_checkpoint" if success else "bootstrap_incomplete",
        }

    def plan_next_action(state: MasterGraphState) -> MasterGraphState:
        researcher = state["researcher"]
        planned_action = planner.plan_next_action(researcher)
        return {
            "researcher": researcher,
            "planned_action": planned_action,
            "stop_reason": planned_action.action_type,
        }

    def execute_action(state: MasterGraphState) -> MasterGraphState:
        researcher = state["researcher"]
        planned_action = state["planned_action"]
        batch = site_researcher.execute(researcher, planned_action)
        return {
            "researcher": researcher,
            "planned_action": planned_action,
            "last_batch": batch,
            "stop_reason": "batch_executed",
        }

    def evaluate_progress(state: MasterGraphState) -> MasterGraphState:
        return supervisor.assess_progress(
            researcher=state["researcher"],
            last_batch=state["last_batch"],
            previous_count=state["previous_count"],
            stalled_batches=state["stalled_batches"],
        )

    def route_after_bootstrap(state: MasterGraphState) -> Literal["plan_next_action", "finish"]:
        return "finish" if state["done"] else "plan_next_action"

    def route_after_evaluation(state: MasterGraphState) -> Literal["plan_next_action", "finish"]:
        return "finish" if state["done"] else "plan_next_action"

    builder = StateGraph(MasterGraphState)
    builder.add_node("bootstrap", bootstrap)
    builder.add_node("plan_next_action", plan_next_action)
    builder.add_node("execute_action", execute_action)
    builder.add_node("evaluate_progress", evaluate_progress)
    builder.add_edge(START, "bootstrap")
    builder.add_conditional_edges(
        "bootstrap",
        route_after_bootstrap,
        {
            "plan_next_action": "plan_next_action",
            "finish": END,
        },
    )
    builder.add_edge("plan_next_action", "execute_action")
    builder.add_edge("execute_action", "evaluate_progress")
    builder.add_conditional_edges(
        "evaluate_progress",
        route_after_evaluation,
        {
            "plan_next_action": "plan_next_action",
            "finish": END,
        },
    )
    return builder.compile()
