from __future__ import annotations

from pathlib import Path

from ..config import GRAPH_RECURSION_LIMIT
from ..graph import build_master_workflow
from ..state import PersistentState
from ..utils import ensure_output_dir
from .evaluator import JDEvaluatorAgent
from .planner import QueryPlannerAgent
from .site_research import SiteResearchAgent
from .supervisor import SupervisorAgent


class MasterAgent:
    def __init__(self, state_path: Path) -> None:
        ensure_output_dir()
        self.state_store = PersistentState(state_path)
        self.supervisor = SupervisorAgent(self.state_store)
        self.planner = QueryPlannerAgent()
        self.evaluator = JDEvaluatorAgent()
        self.site_researcher = SiteResearchAgent(self.evaluator)
        self.workflow = build_master_workflow(
            supervisor=self.supervisor,
            planner=self.planner,
            site_researcher=self.site_researcher,
        )

    def run(self):
        final_state = self.workflow.invoke({}, config={"recursion_limit": GRAPH_RECURSION_LIMIT})
        return final_state["researcher"]
