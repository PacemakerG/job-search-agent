from __future__ import annotations

import re

from ..heuristics import extract_tech_tags, is_ai_relevant, is_early_career_friendly
from ..models import JobCandidate, JobEvaluation, JobRecord
from ..utils import collapse_text

SUMMARY_HINT_TERMS = [
    "熟悉",
    "掌握",
    "了解",
    "具备",
    "经验",
    "算法",
    "模型",
    "训练",
    "推理",
    "检索",
    "推荐",
    "搜索",
    "多模态",
    "python",
    "pytorch",
    "tensorflow",
    "cuda",
]


class JDEvaluatorAgent:
    def evaluate(self, candidate: JobCandidate) -> JobEvaluation:
        tech_tags = extract_tech_tags(candidate.title, candidate.requirements, candidate.description)
        relevant, score = is_ai_relevant(candidate.title, candidate.requirements, candidate.description)
        early_career_friendly = is_early_career_friendly(
            candidate.source,
            candidate.metadata,
            candidate.title,
            candidate.requirements,
        )
        online_status_ok = candidate.metadata.get("channel_online_status") in (None, 1)
        accepted = relevant and early_career_friendly and online_status_ok

        reasons: list[str] = [f"relevance_score={score}"]
        if tech_tags:
            reasons.append(f"tech_tags={', '.join(tech_tags[:6])}")
        if early_career_friendly:
            reasons.append("matched early-career signals")
        if not online_status_ok:
            reasons.append("channel is not online")

        confidence = min(0.99, 0.45 + score * 0.04 + min(len(tech_tags), 5) * 0.03 + (0.08 if early_career_friendly else 0.0))
        return JobEvaluation(
            accepted=accepted,
            relevance_score=score,
            tech_tags=tech_tags,
            requirements_summary=self._summarize_requirements(candidate, tech_tags),
            confidence=round(confidence, 3),
            early_career_friendly=early_career_friendly,
            reasons=reasons,
        )

    def to_record(self, candidate: JobCandidate, evaluation: JobEvaluation) -> JobRecord:
        metadata = {
            **candidate.metadata,
            "evaluation_confidence": evaluation.confidence,
            "evaluation_reasons": evaluation.reasons,
            "raw_requirements": candidate.requirements,
            "raw_description_excerpt": collapse_text(candidate.description)[:240],
        }
        return JobRecord(
            title=candidate.title,
            company=candidate.company,
            location=candidate.location,
            salary=candidate.salary,
            tech_tags=evaluation.tech_tags,
            requirements=evaluation.requirements_summary,
            source=candidate.source,
            job_url=candidate.job_url,
            relevance_score=evaluation.relevance_score,
            metadata=metadata,
        )

    def _summarize_requirements(self, candidate: JobCandidate, tech_tags: list[str]) -> str:
        fragments = self._candidate_fragments(candidate.requirements, candidate.description)
        if not fragments and tech_tags:
            return f"核心方向：{' / '.join(tech_tags[:4])}"
        if not fragments:
            fallback_text = collapse_text(candidate.requirements or candidate.description)
            return fallback_text[:140] if fallback_text else "未公开"
        return "；".join(fragments[:3])

    def _candidate_fragments(self, requirements: str, description: str) -> list[str]:
        fragments: list[tuple[int, str]] = []
        for raw in self._split_fragments(requirements) + self._split_fragments(description):
            normalized = collapse_text(raw)
            if not normalized or len(normalized) < 6:
                continue
            score = 0
            lowered = normalized.lower()
            if any(term in lowered for term in SUMMARY_HINT_TERMS):
                score += 2
            if re.search(r"(llm|nlp|cv|rag|推荐|搜索|多模态|模型|算法|python|pytorch|tensorflow|cuda)", lowered):
                score += 2
            if len(normalized) <= 36:
                score += 1
            fragments.append((score, normalized))

        ordered = sorted(fragments, key=lambda item: (-item[0], len(item[1])))
        deduped: list[str] = []
        for _, fragment in ordered:
            if any(fragment in existing or existing in fragment for existing in deduped):
                continue
            deduped.append(fragment)
        return deduped

    def _split_fragments(self, text: str) -> list[str]:
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        pieces = re.split(r"[\n;；•·]+", normalized)
        return [piece.strip(" -:：\t") for piece in pieces if piece.strip()]
