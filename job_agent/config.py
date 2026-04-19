from __future__ import annotations

import os
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
ROOT = PACKAGE_ROOT.parent

CONFIG_PATH = Path(os.getenv("JOB_AGENT_CONFIG_PATH", ROOT / "config" / "bytedance_seed_urls.json")).resolve()
OUTPUT_DIR = Path(os.getenv("JOB_AGENT_OUTPUT_DIR", ROOT / "outputs")).resolve()
STATE_PATH = OUTPUT_DIR / "state.json"
JOBS_JSON_PATH = OUTPUT_DIR / "jobs.json"
JOBS_CSV_PATH = OUTPUT_DIR / "jobs.csv"
REPORT_PATH = OUTPUT_DIR / "report.md"

SUBAGENT_NAME = "JobResearcher"
TARGET_VALID_JOBS = int(os.getenv("JOB_AGENT_TARGET_VALID_JOBS", "50"))
MAX_STALLED_BATCHES = int(os.getenv("JOB_AGENT_MAX_STALLED_BATCHES", "5"))
MASTER_MONITOR_INTERVAL_SECONDS = int(os.getenv("JOB_AGENT_MONITOR_INTERVAL_SECONDS", "300"))
GRAPH_RECURSION_LIMIT = int(os.getenv("JOB_AGENT_GRAPH_RECURSION_LIMIT", "1000"))
MIN_JOBS_PER_SITE = int(os.getenv("JOB_AGENT_MIN_JOBS_PER_SITE", "5"))
HTTP_TIMEOUT_SECONDS = int(os.getenv("JOB_AGENT_HTTP_TIMEOUT_SECONDS", "20"))
HTTP_RETRY_TOTAL = int(os.getenv("JOB_AGENT_HTTP_RETRY_TOTAL", "3"))
HTTP_RETRY_BACKOFF_FACTOR = float(os.getenv("JOB_AGENT_HTTP_RETRY_BACKOFF_FACTOR", "1.0"))
TASK_MAX_ATTEMPTS = int(os.getenv("JOB_AGENT_TASK_MAX_ATTEMPTS", "3"))
SITE_FAILURE_COOLDOWN_AFTER = int(os.getenv("JOB_AGENT_SITE_FAILURE_COOLDOWN_AFTER", "2"))
SITE_FAILURE_COOLDOWN_SECONDS = int(os.getenv("JOB_AGENT_SITE_FAILURE_COOLDOWN_SECONDS", "120"))

BAIDU_BASE = "https://talent.baidu.com"
BAIDU_LIST_PAGE = f"{BAIDU_BASE}/jobs/list"
BAIDU_LIST_API = f"{BAIDU_BASE}/httservice/getPostListNew"
BYTEDANCE_BASE = "https://jobs.bytedance.com"
BYTEDANCE_DETAIL_API = f"{BYTEDANCE_BASE}/api/v1/job/posts/{{job_id}}"

BAIDU_KEYWORD_BATCHES = [
    {"label": "AI Engineer 校招", "keyword": "AI", "recruit_type": "GRADUATE"},
    {"label": "算法工程师 校招", "keyword": "算法", "recruit_type": "GRADUATE"},
    {"label": "机器学习工程师 校招", "keyword": "机器学习", "recruit_type": "GRADUATE"},
    {"label": "大模型 工程师 校招", "keyword": "大模型", "recruit_type": "GRADUATE"},
    {"label": "LLM Engineer 校招", "keyword": "LLM", "recruit_type": "GRADUATE"},
    {"label": "NLP 算法 校招", "keyword": "NLP", "recruit_type": "GRADUATE"},
    {"label": "CV 算法 校招", "keyword": "CV", "recruit_type": "GRADUATE"},
    {"label": "推荐算法 校招", "keyword": "推荐", "recruit_type": "GRADUATE"},
    {"label": "数据智能 工程师 校招", "keyword": "数据挖掘", "recruit_type": "GRADUATE"},
    {"label": "智能体 算法 校招", "keyword": "智能体", "recruit_type": "GRADUATE"},
]

BAIDU_FALLBACK_BATCHES = [
    {"label": "AIGC 工程师 实习", "keyword": "AIGC", "recruit_type": "INTERN"},
    {"label": "大模型 实习", "keyword": "大模型", "recruit_type": "INTERN"},
    {"label": "推荐算法 实习", "keyword": "推荐", "recruit_type": "INTERN"},
    {"label": "机器学习 实习", "keyword": "机器学习", "recruit_type": "INTERN"},
]
