# PhishGuard AI

**PhishGuard AI** is an AI-powered **Email & Website Phishing Detection, Investigation, and Organisational SOC Platform**. It helps employees report suspicious emails and websites in seconds while giving security teams explainable threat analysis, campaign correlation, brand protection, and real-time browser protection.

---

## What PhishGuard AI Does

### 1. Multi-Signal Phishing Investigation
- **Email & `.eml` Analysis:** Submit structured email details (sender, display name, reply-to, subject, body, headers) or upload raw `.eml` files (up to 2 MB, safely parsed without executing attachments).
- **Identity & Header Inspection:** Detects display-name spoofing, reply-to mismatches, and suspicious sender/header anomalies.
- **URL & Infrastructure Enrichment:** Extracts embedded links and inspects domain and infrastructure indicators.
- **Semantic & ML Risk Scoring:** Identifies social-engineering and urgency patterns alongside ML-based phishing classification.
- **Explainable Reports & Evidence Correlation:** Combines all signals into a unified risk verdict with human-readable explanations and supporting evidence.

### 2. Employee & Security Admin (SOC) Web App
- **Employee Portal:**
  - Report suspicious emails or `.eml` files (`/`)
  - Track personal submissions (`/my-reports`) and inspect detailed email/website analysis reports (`/reports`, `/analysis/email/:analysisId`, `/analysis/website/:analysisId`)
  - Manage and connect the browser extension (`/extension`)
- **Security Administrator (SOC) Portal:**
  - Organisation-wide threat dashboard and trends (`/admin`)
  - Triage all reported emails and correlated phishing campaigns (`/admin/reports`)
  - **BrandShield:** Monitor targeted brand impersonation intelligence (`/admin/brandshield`)
  - **Threat Intel:** Manage and refresh threat intelligence sources (`/admin/intel`)
  - **Security Alerts:** Track and update security alert statuses (`/admin/alerts`)

### 3. Chrome Browser Extension (Manifest V3)
- Located in [`extension/`](extension/), the **PhishGuard AI - Website & Email Threat Assistant** runs on websites, **Gmail** (`mail.google.com`), and **Outlook Web** (`outlook.live.com`, `outlook.office.com`, `outlook.office365.com`).
- Lets users inspect and report suspicious pages or emails directly to the PhishGuard AI backend.

---

## Tech Stack
- **Frontend:** React 18, Vite, Tailwind CSS, React Router, Axios, Recharts, Vitest
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Uvicorn, Pytest
- **Database:** PostgreSQL (primary) / SQLite (zero-config local fallback)
- **Browser Extension:** Chrome Manifest V3 (Popup, Background Service Worker, Content Scripts for Web, Gmail & Outlook)
- **AI & Analysis Modules:** Modular LLM client, RAG pipeline, semantic & ML classifiers, graph/evidence correlators, and reliability/evaluation tooling

---

## Quick Start (Windows)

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

- **Web App:** http://localhost:5173
- **Backend Swagger Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/health

### Loading the Chrome Extension
1. Open `chrome://extensions/` in Chrome and enable **Developer mode**.
2. Click **Load unpacked** and select the [`extension/`](extension/) folder.
3. Ensure the backend is running on `http://localhost:8000` (or `http://127.0.0.1:8000`).

---

## Project Structure
```text
├── ai_modules/       # LLM client, RAG, agents, workflows, reliability & evaluation
├── backend/          # FastAPI app, routes, phishing investigation & SOC services
├── database/         # Database schemas / setup assets
├── docs/             # Setup, API, and architecture documentation
├── extension/        # Chrome Manifest V3 extension (Web, Gmail, Outlook)
├── frontend/         # React + Tailwind Employee & SOC Admin web app
└── scripts/          # Windows setup and run scripts
```

## Documentation
- [Setup Guide](docs/SETUP.md)
- [API Guide](docs/API_GUIDE.md)
- [AI Architecture & Concepts](docs/AI_ARCHITECTURE.md)
