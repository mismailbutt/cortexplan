from __future__ import annotations

from tools import (
    StudySessionOutput,
    build_active_recall_quiz,
    build_revision_schedule,
    clean_sentences,
    extract_key_terms,
    rank_sentences,
    run_quality_audit,
)


class StudyPlannerAgent:
    """Deterministic multi-step study orchestration agent with self-audit."""

    def execute(self, raw_notes: str, minutes: int, focus_mode: str) -> StudySessionOutput:
        sentences = clean_sentences(raw_notes)
        key_terms = extract_key_terms(raw_notes, top_k=8)
        summaries = rank_sentences(sentences, key_terms, limit=5)
        quiz = build_active_recall_quiz(summaries or sentences, key_terms, max_q=4)
        schedule = build_revision_schedule(summaries, minutes, focus_mode)
        audit = run_quality_audit(raw_notes, sentences, key_terms, quiz)

        plan_steps = [
            {
                "step": "01. Corpus Normalization",
                "detail": f"Segmented input into {audit.sentence_count} valid statements ({audit.word_count} words).",
            },
            {
                "step": "02. Term Frequency Extraction",
                "detail": f"Isolated {len(key_terms)} high-signal domain terms after stopword filtering.",
            },
            {
                "step": "03. Salience Ranking & Synthesis",
                "detail": f"Selected top {len(summaries)} representative statements preserving logical order.",
            },
            {
                "step": "04. Active-Recall Construction",
                "detail": f"Built {len(quiz)} contextual cloze questions with distractor sampling.",
            },
            {
                "step": "05. Self-Audit & Schedule Allocation",
                "detail": f"Allocated {minutes} minutes ({focus_mode}) — Coverage Score: {audit.coverage_score}/100.",
            },
        ]

        return StudySessionOutput(
            plan_steps=plan_steps,
            key_terms=key_terms,
            core_summaries=summaries,
            quiz=quiz,
            schedule=schedule,
            audit=audit,
        )


def export_markdown_sheet(title: str, result: StudySessionOutput) -> str:
    lines = [
        f"# {title or 'Revision Brief'}",
        "",
        f"**Coverage Score:** {result.audit.coverage_score}/100 | **Estimated Read:** {result.audit.estimated_read_min} min",
        "",
        "## Core Takeaways",
    ]
    for s in result.core_summaries:
        lines.append(f"- {s}")

    lines.extend(["", "## Time-Boxed Plan"])
    for block in result.schedule:
        lines.append(f"- **{block['window']}** — {block['topic']} (*{block['action']}*)")

    lines.extend(["", "## Practice Check"])
    for q in result.quiz:
        lines.append(f"{q.id}. {q.prompt}")
        lines.append(f"   - **Answer:** {q.correct_answer}")

    return "\n".join(lines)