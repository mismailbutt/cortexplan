# CortexPlan

CortexPlan is a modular study planning and active-recall web app built for the DevFest Agentic AI Buildathon. It turns raw notes and a time limit into ranked key points, a time-boxed study schedule, an interactive quiz, a readiness check, and a downloadable Markdown study sheet.

## Why Students Use It
- **Fast Start Under Pressure:** Turns rough notes into a clear revision plan before exams or vivas.
- **Focused Concept & Time Planning:** Highlights key terms and core lines, splits study time into blocks, and reserves time for self-testing.
- **Active Recall & Export:** Grades fill-in-the-blank practice questions with explanations and exports a `.md` study sheet.

## Engineering & Architecture
- **Modular Structure:** Separates UI (`app.py`), workflow orchestration (`agent.py`), and text/quiz/audit utilities (`tools.py`).
- **Self-Auditing Pipeline:** Cleans text, extracts terms, ranks key statements, builds practice questions, and checks input readiness in a structured flow.

## Quick Start
```bash
pip install -r requirements.txt
streamlit run app.py