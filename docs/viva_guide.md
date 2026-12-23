# HireWise AI — College Viva & Architecture Notes

## Common Viva Questions & Simple Answers

### 1. Why did you use **LangGraph** instead of a single Gemini prompt?
A single prompt is hard to debug, control, and customize per outcome. With **LangGraph**, the screening pipeline is a clear **state machine** with separate nodes:
1. `extract_resume_text` → reads PDF/DOCX/TXT
2. `parse_candidate_profile` → extracts structured JSON (name, email, skills, experience, education)
3. `evaluate_candidate` → computes objective scores & reasoning against the Job Description
4. **Conditional edge (`route_by_status`)** → routes candidates down different branches (`Shortlisted`, `Under Review`, `Rejected`)
5. Branch node → generates either a 5-question interview kit, 3 clarification questions, or a polite rejection draft.

### 2. What role does **LangChain** play?
LangChain wraps the **Google Gemini API** (`ChatGoogleGenerativeAI`), manages reusable `ChatPromptTemplate` objects (`backend/app/ai/prompts/screening_prompts.py`), and enforces **structured JSON outputs** via `.with_structured_output(PydanticModel)` so the AI always returns reliable fields that match our database.

### 3. Why **FastAPI** and **SQLite**?
- **FastAPI** is fast, supports Python type hints + Pydantic validation automatically, and generates interactive API docs at `/docs`.
- **SQLite** requires zero separate database server installation and stores the entire database in a single local file (`backend/data/hirewise.db`) via SQLAlchemy ORM, making setup and demos effortless.

### 4. How do you handle AI bias and mistakes? (Ethics / Responsible AI)
- Every score includes a transparent **reasoning summary**, **matched skills**, and **missing skills**.
- Prompts instruct Gemini to evaluate strictly on job-relevant skills, experience, and projects.
- The system enforces a **Human-in-the-Loop** design: the AI only sets `ai_status`, while recruiters control `final_status` and can override decisions with notes anytime.

### 5. What happens if someone uploads an invalid file or API key is missing?
- Backend validates file extensions (`.pdf`, `.docx`, `.txt`), file size (5 MB max), and minimum readable text length.
- If `GOOGLE_API_KEY` is missing, `/health` returns `gemini_configured: false`, the frontend shows a clear setup banner, and screening endpoints return HTTP `503` with instructions.
