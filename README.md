# TCS AI Hackathon Starter Kit

A complete, reusable full-stack foundation built for a **4-hour AI hackathon**. It provides a working React + Tailwind frontend, FastAPI + SQLAlchemy backend (PostgreSQL with SQLite fallback), modular AI engineering packages (LLM, RAG, Agents, Workflows, Reliability, Evaluation), tests, and Windows 11 setup scripts—ready to adapt to any problem statement.

## Tech Stack
- **Frontend:** React 18, Vite, JavaScript, Tailwind CSS, React Router, Axios, Vitest
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Uvicorn, Pytest
- **Database:** PostgreSQL (primary) / SQLite (zero-config local fallback)
- **AI Engineering:** Provider-independent LLM client (with offline mock), Sentence Transformers + FAISS + PyMuPDF RAG pipeline (with built-in lightweight fallbacks), bounded Agent & Deterministic Workflow engine, Reliability guardrails, and 6-dimension Evaluation suite.

## Quick Start (Windows 11)

### Option A: Automated Scripts
```bat
scripts\setup.bat
scripts\run.bat
```

### Option B: Manual Commands
**Backend:**
```bat
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Frontend (new terminal):**
```bat
cd frontend
npm install
npm run dev
```

- **Frontend:** http://localhost:5173
- **Backend Swagger Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/health

## Documentation
- [Setup Guide](docs/SETUP.md)
- [API Guide](docs/API_GUIDE.md)
- [AI Architecture & Concepts](docs/AI_ARCHITECTURE.md)
- [4-Hour Hackathon Playbook](docs/HACKATHON_GUIDE.md)
