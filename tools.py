from __future__ import annotations

import math
import random
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

STOPWORDS = {
    "the", "and", "is", "in", "to", "of", "a", "for", "that", "on", "with",
    "as", "are", "by", "this", "be", "or", "from", "at", "an", "it", "which",
    "can", "into", "their", "they", "these", "used", "using", "also", "such",
    "has", "have", "had", "more", "most", "other", "than", "when", "where",
    "what", "how", "why", "its", "we", "our", "you", "your", "between", "each",
}


@dataclass
class QuizItem:
    id: int
    prompt: str
    options: List[str]
    correct_answer: str
    explanation: str


@dataclass
class AuditReport:
    word_count: int
    sentence_count: int
    estimated_read_min: float
    coverage_score: int
    status: str
    recommendations: List[str] = field(default_factory=list)


@dataclass
class StudySessionOutput:
    plan_steps: List[Dict[str, str]]
    key_terms: List[Tuple[str, int]]
    core_summaries: List[str]
    quiz: List[QuizItem]
    schedule: List[Dict[str, str]]
    audit: AuditReport


def clean_sentences(text: str) -> List[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    raw_sentences = re.split(r"(?<=[.!?])\s+|\n+", normalized)
    return [s.strip(" -•\t") for s in raw_sentences if len(s.strip()) >= 20]


def extract_key_terms(text: str, top_k: int = 8) -> List[Tuple[str, int]]:
    tokens = re.findall(r"\b[a-zA-Z][a-zA-Z0-9\-]{2,}\b", text.lower())
    filtered = [t for t in tokens if t not in STOPWORDS]
    counts = Counter(filtered)
    return counts.most_common(top_k)


def rank_sentences(sentences: List[str], key_terms: List[Tuple[str, int]], limit: int = 5) -> List[str]:
    if not sentences:
        return []
    term_weights = {term: freq for term, freq in key_terms}
    scored: List[Tuple[float, int, str]] = []

    for idx, sentence in enumerate(sentences):
        words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9\-]{2,}\b", sentence.lower())
        if not words:
            continue
        score = sum(term_weights.get(w, 0) for w in words) / math.sqrt(len(words))
        scored.append((score, idx, sentence))

    top_scored = sorted(scored, key=lambda x: x[0], reverse=True)[:limit]
    ordered_by_flow = sorted(top_scored, key=lambda x: x[1])
    return [item[2] for item in ordered_by_flow]


def build_active_recall_quiz(sentences: List[str], key_terms: List[Tuple[str, int]], max_q: int = 4) -> List[QuizItem]:
    if not sentences or not key_terms:
        return []

    term_pool = [t for t, _ in key_terms]
    quiz_items: List[QuizItem] = []
    used_terms = set()

    for sentence in sentences:
        if len(quiz_items) >= max_q:
            break
        for term in term_pool:
            if term in used_terms:
                continue
            pattern = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
            if pattern.search(sentence):
                masked = pattern.sub("________", sentence, count=1)
                distractors = [t for t in term_pool if t.lower() != term.lower()]
                fallback_distractors = ["latency", "abstraction", "heuristic", "throughput", "indexing"]
                for fb in fallback_distractors:
                    if fb not in distractors and fb.lower() != term.lower():
                        distractors.append(fb)

                rng = random.Random(len(sentence) + len(term))
                chosen_distractors = rng.sample(distractors, k=min(3, len(distractors)))
                options = [term] + chosen_distractors
                rng.shuffle(options)

                quiz_items.append(
                    QuizItem(
                        id=len(quiz_items) + 1,
                        prompt=f"Complete the statement from your notes: \"{masked}\"",
                        options=options,
                        correct_answer=term,
                        explanation=f"Original context: {sentence}",
                    )
                )
                used_terms.add(term)
                break

    return quiz_items


def build_revision_schedule(summaries: List[str], total_minutes: int, focus_mode: str) -> List[Dict[str, str]]:
    if not summaries:
        return []

    quiz_reserve = 10 if total_minutes >= 30 else 5
    study_minutes = max(10, total_minutes - quiz_reserve)
    block_size = max(5, study_minutes // len(summaries))

    blocks: List[Dict[str, str]] = []
    elapsed = 0

    for i, summary in enumerate(summaries, start=1):
        start = elapsed
        end = elapsed + block_size
        elapsed = end
        short_focus = summary[:85] + ("..." if len(summary) > 85 else "")
        method = (
            "Write a 2-sentence explanation from memory"
            if focus_mode == "Viva / Oral Defense"
            else "Solve 1 applied example and note edge cases"
        )
        blocks.append(
            {
                "window": f"{start:02d}–{end:02d} min",
                "topic": short_focus,
                "action": method,
            }
        )

    blocks.append(
        {
            "window": f"{elapsed:02d}–{elapsed + quiz_reserve:02d} min",
            "topic": "Self-Assessment Checkpoint",
            "action": "Complete the active-recall quiz without referring to notes.",
        }
    )
    return blocks


def run_quality_audit(
    raw_text: str,
    sentences: List[str],
    key_terms: List[Tuple[str, int]],
    quiz: List[QuizItem],
) -> AuditReport:
    words = raw_text.split()
    word_count = len(words)
    sentence_count = len(sentences)
    read_min = round(max(0.2, word_count / 200.0), 1)

    score = 40
    if word_count >= 60:
        score += 20
    if word_count >= 140:
        score += 15
    if len(key_terms) >= 5:
        score += 15
    if len(quiz) >= 3:
        score += 10
    score = min(100, score)

    recommendations: List[str] = []
    if word_count < 60:
        recommendations.append("Notes are short (< 60 words). Add definitions or examples for deeper quiz coverage.")
    if len(quiz) < 3:
        recommendations.append("Include clearer subject-verb statements so the agent can generate at least 3 recall items.")
    if not recommendations:
        recommendations.append("Coverage is balanced across concept density, summary flow, and recall items.")

    status = "Ready for Revision" if score >= 75 else "Needs More Context"
    return AuditReport(
        word_count=word_count,
        sentence_count=sentence_count,
        estimated_read_min=read_min,
        coverage_score=score,
        status=status,
        recommendations=recommendations,
    )
