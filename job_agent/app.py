from __future__ import annotations

import json

from .agents.master import MasterAgent
from .config import JOBS_CSV_PATH, JOBS_JSON_PATH, REPORT_PATH, STATE_PATH


def main() -> None:
    master = MasterAgent(STATE_PATH)
    researcher = master.run()
    snapshot = researcher.snapshot()
    print(
        json.dumps(
            {
                "valid_jobs": snapshot["valid_jobs"],
                "websites_used": snapshot["websites_used"],
                "jobs_json": str(JOBS_JSON_PATH),
                "jobs_csv": str(JOBS_CSV_PATH),
                "report": str(REPORT_PATH),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
