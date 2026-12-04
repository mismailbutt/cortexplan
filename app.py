import streamlit as st
from agent import StudyPlannerAgent, export_markdown_sheet

st.set_page_config(
    page_title="CortexPlan — Autonomous Revision Workbench",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2.5rem;
        max-width: 1180px;
    }
    .header-bar {
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 1rem;
        margin-bottom: 1.5rem;
    }
    .header-title {
        font-size: 1.75rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .header-sub {
        font-size: 0.95rem;
        color: #475569;
        margin-top: 0.25rem;
    }
    .metric-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 0.9rem 1rem;
    }
    .metric-label {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748b;
        margin-bottom: 0.2rem;
    }
    .metric-value {
        font-size: 1.35rem;
        font-weight: 700;
        color: #0f172a;
    }
    .term-pill {
        display: inline-block;
        background: #f1f5f9;
        border: 1px solid #cbd5e1;
        color: #1e293b;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-size: 0.82rem;
        margin: 0.2rem 0.25rem 0.2rem 0;
        font-weight: 500;
    }
    .step-row {
        border-left: 2px solid #0f172a;
        padding-left: 0.85rem;
        margin-bottom: 0.75rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

SAMPLE_NOTES = """An autonomous AI agent differs from a standard single-turn chatbot by operating in a goal-directed loop. Instead of immediately generating a final answer, the agent decomposes a high-level objective into smaller executable subtasks. During execution, it invokes external tools such as search functions, Python interpreters, or database queries to gather grounded context. After each tool call, a reflection or verification step inspects the intermediate output for missing constraints or factual errors. Finally, the orchestrator synthesizes a structured response only after quality thresholds are satisfied."""

if "notes_input" not in st.session_state:
    st.session_state.notes_input = ""
if "session_result" not in st.session_state:
    st.session_state.session_result = None

st.markdown(
    """
    <div class="header-bar">
        <p class="header-title">CortexPlan</p>
        <p class="header-sub">Autonomous study decomposition, active-recall generation, and self-audited revision planning.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("Session Parameters")
    session_title = st.text_input("Topic / Course Label", value="Agentic AI Architecture")
    study_minutes = st.slider("Available Window (Minutes)", min_value=15, max_value=120, value=40, step=5)
    focus_mode = st.selectbox(
        "Preparation Mode",
        options=["Viva / Oral Defense", "Written Exam / Problem Solving"],
    )
    st.divider()
    if st.button("Load Sample Lecture Notes", use_container_width=True):
        st.session_state.notes_input = SAMPLE_NOTES
        st.rerun()
    st.caption("Pipeline: Normalize → Extract Terms → Rank Salience → Build Recall → Audit")

notes_text = st.text_area(
    "Source Notes or Concept Summary",
    value=st.session_state.notes_input,
    height=175,
    placeholder="Paste lecture notes, documentation excerpts, or topic definitions...",
)
st.session_state.notes_input = notes_text

action_col1, action_col2 = st.columns([1, 4])
with action_col1:
    run_clicked = st.button("Generate Plan", type="primary", use_container_width=True)

if run_clicked:
    if len(notes_text.strip()) < 25:
        st.error("Please enter at least 2–3 sentences of study material so the agent can extract concepts.")
    else:
        agent = StudyPlannerAgent()
        st.session_state.session_result = agent.execute(notes_text, study_minutes, focus_mode)

result = st.session_state.session_result

if result is not None:
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">Coverage Score</div><div class="metric-value">{result.audit.coverage_score}/100</div></div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">Key Concepts</div><div class="metric-value">{len(result.key_terms)}</div></div>',
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">Recall Items</div><div class="metric-value">{len(result.quiz)}</div></div>',
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">Audit Status</div><div class="metric-value">{result.audit.status}</div></div>',
            unsafe_allow_html=True,
        )

    st.write("")
    tab_plan, tab_quiz, tab_trace = st.tabs(["Revision Brief & Schedule", "Active-Recall Check", "Agent Execution Log"])

    with tab_plan:
        left, right = st.columns([1.15, 1])
        with left:
            st.subheader("Core Takeaways")
            for idx, summary in enumerate(result.core_summaries, start=1):
                st.markdown(f"**{idx}.** {summary}")

            st.subheader("Extracted Domain Terms")
            pills_html = "".join(
                f'<span class="term-pill">{term} ({count})</span>' for term, count in result.key_terms
            )
            st.markdown(pills_html, unsafe_allow_html=True)

        with right:
            st.subheader("Time-Boxed Execution Plan")
            for block in result.schedule:
                with st.container(border=True):
                    st.markdown(f"**{block['window']}** — {block['topic']}")
                    st.caption(block["action"])

            md_content = export_markdown_sheet(session_title, result)
            st.download_button(
                label="Download Revision Sheet (.md)",
                data=md_content,
                file_name="revision_brief.md",
                mime="text/markdown",
                use_container_width=True,
            )

    with tab_quiz:
        st.subheader("Self-Test (Select Answers Below)")
        if not result.quiz:
            st.info("Add longer descriptive sentences to generate contextual fill-in questions.")
        else:
            user_answers = {}
            for q in result.quiz:
                st.markdown(f"**Question {q.id}:** {q.prompt}")
                user_answers[q.id] = st.radio(
                    f"Choose option for Q{q.id}",
                    options=q.options,
                    index=None,
                    key=f"quiz_radio_{q.id}",
                    label_visibility="collapsed",
                )
                st.write("")

            if st.button("Evaluate Responses"):
                correct_count = 0
                for q in result.quiz:
                    chosen = user_answers.get(q.id)
                    if chosen == q.correct_answer:
                        correct_count += 1
                        st.success(f"Q{q.id}: Correct ({q.correct_answer})")
                    else:
                        st.warning(f"Q{q.id}: Expected '{q.correct_answer}'. {q.explanation}")
                st.markdown(f"**Final Score: {correct_count} / {len(result.quiz)}**")

    with tab_trace:
        st.subheader("Autonomous Pipeline Trace")
        for step in result.plan_steps:
            st.markdown(
                f'<div class="step-row"><strong>{step["step"]}</strong><br><span style="color:#475569;">{step["detail"]}</span></div>',
                unsafe_allow_html=True,
            )
        st.subheader("Quality Audit Notes")
        for rec in result.audit.recommendations:
            st.write(f"- {rec}")