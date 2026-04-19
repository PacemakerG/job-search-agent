from __future__ import annotations

from typing import Any


AI_TAG_PATTERNS = {
    "LLM": ["大模型", "llm", "gpt", "bert", "transformer", "prompt", "agent", "rag", "reasoning"],
    "NLP": ["nlp", "自然语言", "语音", "文本", "语言模型"],
    "CV": ["cv", "计算机视觉", "图像", "视频", "视觉"],
    "Recommendation": ["推荐", "召回", "排序", "ctr", "cvr"],
    "Search": ["搜索", "检索", "rag"],
    "ML": ["机器学习", "深度学习", "模型训练", "推理", "模型压缩", "特征工程"],
    "Data Mining": ["数据挖掘", "数据科学", "用户增长"],
    "AIGC": ["aigc", "生成式", "内容生成"],
    "Multimodal": ["多模态", "跨模态"],
    "Agent": ["agent", "智能体"],
    "PyTorch": ["pytorch"],
    "TensorFlow": ["tensorflow"],
    "PaddlePaddle": ["paddle", "飞桨", "paddlepaddle"],
    "Python": ["python"],
    "Go": [" go ", "golang"],
    "Java": ["java"],
    "CUDA": ["cuda"],
    "RL": ["强化学习", "rl"],
}

STRONG_AI_TITLE_TERMS = [
    "算法工程师",
    "ai",
    "机器学习",
    "深度学习",
    "大模型",
    "llm",
    "nlp",
    "cv",
    "推荐算法",
    "多模态",
    "数据科学",
    "数据挖掘",
    "智能体",
]

ENGINEERING_TITLE_TERMS = ["工程师", "研发", "研究员", "研究实习生", "实习生"]
TITLE_EXCLUDE_TERMS = [
    "产品经理",
    "运营",
    "销售",
    "售前",
    "解决方案",
    "品牌",
    "财务",
    "法务",
    "行政",
    "hr",
    "设计",
    "前端",
    "后端",
    "测试",
]

HARD_EXCLUDE_TITLE_TERMS = ["测试工程师", "软件测试", "前端", "后端", "hr", "财务", "法务", "行政", "销售"]

STRICT_ENGINEERING_TITLE_TERMS = [
    "算法工程师",
    "研发工程师",
    "工程师",
    "研究员",
    "研究实习生",
    "数据科学实习生",
    "机器学习系统研发实习生",
]

EARLY_CAREER_TERMS = ["校招", "实习", "2026届", "2027届", "毕业生", "应届", "fresh graduate", "intern"]


def extract_tech_tags(*texts: str) -> list[str]:
    combined = " ".join(texts).lower()
    tags: list[str] = []
    for tag, patterns in AI_TAG_PATTERNS.items():
        if any(pattern.lower() in combined for pattern in patterns):
            tags.append(tag)
    return sorted(set(tags))


def relevance_score(title: str, requirements: str, description: str) -> int:
    title_lower = title.lower()
    text = f"{title}\n{requirements}\n{description}".lower()

    score = 0
    if any(term in title_lower for term in STRONG_AI_TITLE_TERMS):
        score += 5
    if any(term in title for term in ENGINEERING_TITLE_TERMS):
        score += 1
    for patterns in AI_TAG_PATTERNS.values():
        if any(pattern.lower() in text for pattern in patterns):
            score += 1
    if any(term in text for term in ["模型训练", "模型推理", "prompt", "rag", "推荐系统", "数据 pipeline", "data pipeline"]):
        score += 2
    return score


def is_ai_relevant(title: str, requirements: str, description: str) -> tuple[bool, int]:
    title_lower = title.lower()
    strong_title = any(term in title_lower for term in STRONG_AI_TITLE_TERMS)
    has_engineering_title = any(term.lower() in title_lower for term in STRICT_ENGINEERING_TITLE_TERMS)
    if any(term.lower() in title_lower for term in HARD_EXCLUDE_TITLE_TERMS):
        return False, 0
    if any(term.lower() in title_lower for term in TITLE_EXCLUDE_TERMS) and not has_engineering_title:
        return False, 0
    score = relevance_score(title, requirements, description)
    has_engineering_shape = strong_title or any(term in title for term in ENGINEERING_TITLE_TERMS)
    return has_engineering_shape and score >= 6, score


def is_early_career_friendly(record_source: str, metadata: dict[str, Any], title: str, requirements: str) -> bool:
    if record_source == "talent.baidu.com":
        recruit_type = metadata.get("recruit_type", "")
        return recruit_type in {"GRADUATE", "INTERN"}

    recruit_parent = metadata.get("recruit_parent_name", "")
    recruit_name = metadata.get("recruit_name", "")
    text = f"{title}\n{requirements}\n{recruit_parent}\n{recruit_name}".lower()
    return any(term.lower() in text for term in EARLY_CAREER_TERMS)
