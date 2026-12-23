# HireWise AI — Intelligent Candidate Screening & Recruitment Automation System

HireWise AI is a beginner-friendly, full-stack college project that automates initial candidate screening using **FastAPI**, **SQLite**, **Google Gemini API**, **LangChain**, **LangGraph**, **React**, **TypeScript**, and **Tailwind CSS**.

## Features Implemented
- **Job Management:** Create, edit, and delete jobs with required/nice-to-have skills and custom score thresholds.
- **Resume Upload & Parsing:** Upload multiple `PDF`, `DOCX`, or `TXT` resumes with automatic text extraction — or click **Load** on the 3 built-in sample resumes in `backend/data/sample_resumes/` for quick demos.
- **LangGraph Multi-Step Screening Workflow:**
  1. Extract clean text from the resume.
  2. Parse structured candidate profile (name, email, phone, skills, experience, education) using Gemini + Pydantic.
  3. Score candidate fit (`overall_score`, `skills_score`, `experience_score`) with matched/missing skills and transparent reasoning.
  4. Conditionally route based on job cutoffs (**Shortlisted** / **Under Review** / **Rejected**).
  5. Generate tailored interview/clarification questions and polite draft emails.
- **Human-in-the-Loop Review:** Recruiters can always override the AI recommendation and save interview notes.
- **Dashboard & Analytics:** Live KPI cards, score distribution chart (`recharts`), pipeline status breakdown, and filterable/sortable candidate table.

---

## Prerequisites on Your PC
1. **Python 3.11–3.13** *(Anaconda Python was detected at `C:\Users\boyah\anaconda3\python.exe`)*
2. **Node.js 20 LTS or 22 LTS** *(download from https://nodejs.org — includes `npm`)*
3. **Google Gemini API Key** *(free tier at https://aistudio.google.com)*

---

## Step 1: Backend Setup (FastAPI + SQLite + LangGraph)

Open PowerShell inside `c:\Users\boyah\OneDrive\Desktop\HireWise-AI\backend`:

```powershell
# 1. Create a virtual environment using your Python installation
C:\Users\boyah\anaconda3\python.exe -m venv .venv

# 2. Install backend dependencies into the virtual environment
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Copy the env template and paste your Google Gemini API key
Copy-Item .env.example .env
notepad .env
```

Set `GOOGLE_API_KEY=<your_key>` inside `backend/.env` and save.

Start the FastAPI backend server:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

- Health check: http://127.0.0.1:8000/health
- Interactive Swagger API Docs: http://127.0.0.1:8000/docs

---

## Step 2: Frontend Setup (React + TypeScript + Vite + Tailwind CSS)

Open a **second** PowerShell window inside `c:\Users\boyah\OneDrive\Desktop\HireWise-AI\frontend`:

```powershell
# 1. Install frontend packages
npm install

# 2. Start the Vite dev server
npm run dev
```

Open http://localhost:5173 in your browser. Vite automatically proxies `/api` and `/health` requests to `http://127.0.0.1:8000`.

---

## Step 3: Running Backend Tests

From `backend/`:

```powershell
.\.venv\Scripts\pytest.exe
```

---

## Quick Demo Walkthrough (Great for College Presentation!)
1. Go to **Jobs** → click **New Job** (e.g., *Junior Full-Stack Developer*, required skills: `Python, FastAPI, React, TypeScript, SQL`, thresholds `75` / `50`).
2. Go to **Upload & Screen** → click **Load** on all 3 built-in sample resumes:
   - `strong_fullstack_python.txt` (scores high → **Shortlisted** + 5 interview questions + invite email)
   - `borderline_junior_dev.txt` (scores mid → **Under Review** + 3 clarification questions + hold email)
   - `mismatch_marketing_profile.txt` (scores low → **Rejected** + polite rejection email)
3. Open **Candidates** → click **Screen** (or upload with auto-screen checked).
4. Open each **Report** to show the score breakdown, skill chips, reasoning, editable email draft with **Copy Email**, and **Human-in-the-Loop** status override.
5. Return to **Dashboard** to display live KPIs and the score distribution bar chart!

---

## Folder Structure
```text
HireWise-AI/
├── backend/
│   ├── app/
│   │   ├── api/        # FastAPI route handlers
│   │   ├── core/       # Settings & .env config
│   │   ├── db/         # SQLite engine & SQLAlchemy models
│   │   ├── schemas/    # Pydantic API & AI output schemas
│   │   ├── services/   # Resume parser, screening coordinator, serializers
│   │   ├── ai/
│   │   │   ├── prompts/ # Gemini prompt templates
│   │   │   └── graph/   # LangGraph state, nodes, compiled workflow
│   │   └── utils/      # JSON, filename, text cleanup helpers
│   ├── data/
│   │   ├── uploads/        # Uploaded resumes (ignored by Git)
│   │   └── sample_resumes/ # 3 ready-made demo resumes
│   └── tests/          # pytest unit tests
├── frontend/
│   └── src/
│       ├── components/ # Layout, modals, badges, score bars
│       ├── pages/      # Dashboard, Jobs, Upload, Candidates, Detail
│       ├── services/   # Typed API client
│       ├── types/      # TypeScript interfaces
│       └── utils/      # Formatting helpers
└── docs/               # Viva guide & project notes
```

> **Note:** Remember never to commit `backend/.env` or personal resumes in `backend/data/uploads/` to GitHub — both are already excluded in `.gitignore`.

---

## Deploying as a Single App on Vercel

This repository includes a root [vercel.json](vercel.json) using **Vercel Services** so both the **React (Vite) frontend** and **FastAPI backend** deploy under **one Vercel project and one domain**:

- `/api/*`, `/health`, `/docs`, `/openapi.json` → routed to `backend/` (`app.main:app`)
- All other routes (`/`, `/jobs`, `/upload`, `/candidates`, ...) → routed to `frontend/` (Vite `dist/`)

### Setup Steps on Vercel
1. Import this GitHub repository in Vercel (**keep Root Directory at the repository root**, NOT `frontend` or `backend`).
2. Add Environment Variables under **Project Settings → Environment Variables**:
   - `GOOGLE_API_KEY` = your Google AI Studio API key
   - `GEMINI_MODEL` = `gemini-3.5-flash-lite` *(optional — already the default)*
   - *(Do **not** set `DATABASE_URL=sqlite:///./data/hirewise.db` on Vercel; when unset, the app automatically uses writable `/tmp/hirewise-data/hirewise.db`.)*
3. Deploy!

> **Important demo note:** Vercel's serverless filesystem (`/tmp`) is **ephemeral**, so SQLite records and uploaded resumes may reset on cold starts or redeploys. This works great for a live college demo; for permanent cloud persistence later, point `DATABASE_URL` to a hosted PostgreSQL database (such as Neon or Supabase).

## Deploying the Backend on Render with SQLite

For persistent SQLite and resume storage, create a Render persistent disk mounted at `/var/data` and set the backend environment variable `DATA_DIR=/var/data`. The backend stores the database at `/var/data/hirewise.db` and uploaded resumes under `/var/data/uploads/`. Leave `DATABASE_URL` unset to use this path-derived SQLite URL; if you set it explicitly, point it to the same database file.

Use `backend` as the service root directory, `pip install -r requirements.txt` as the build command, and `uvicorn app.main:app --host 0.0.0.0 --port $PORT` as the start command.
