# Setup Guide (Windows 11)

Follow these steps to set up and run the starter kit locally on Windows 11.

## Prerequisites
- **Python 3.10+** (`python --version`)
- **Node.js 18+** and **npm** (`node --version`, `npm --version`)
- **Git** (optional, for version control)
- **PostgreSQL** (optional; SQLite is used automatically by default)

---

## 1. Environment Configuration

Copy the root `.env.example` to `.env` (and optionally `backend/.env.example` to `backend/.env`):

```bat
copy .env.example .env
copy backend\.env.example backend\.env
```

By default:
- `DATABASE_URL=sqlite:///./hackathon.db` (zero-setup local database)
- `LLM_PROVIDER=mock` (works offline without any paid API key)

### Optional: Enabling Google Gemini (`google-genai`)
To use the native Google Gemini provider in `ai_modules/llm/client.py`:
1. Ensure `google-genai` is installed in `backend/venv` (`pip install google-genai`).
2. Set the following in `backend/.env` (**never** in `frontend/.env` or `VITE_*` variables):
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
3. Run the live integration test:
   ```bat
   cd backend
   venv\Scripts\activate
   pytest tests/test_gemini_integration.py -v
   ```
   *(This test is automatically skipped when `GEMINI_API_KEY` and `GEMINI_MODEL` are not set.)*

---

## 2. Backend Setup

```bat
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Optional: Install Full Local AI/RAG Stack
To enable Sentence Transformers, FAISS, and PyMuPDF PDF extraction:
```bat
pip install -r requirements-ai.txt
```
*(If skipped, the starter kit automatically uses built-in lightweight fallbacks.)*

### Start the Backend
```bat
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload
```
- API Root: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

---

## 3. Frontend Setup

Open a new terminal:
```bat
cd frontend
npm install
npm run dev
```
- Frontend URL: http://localhost:5173

---

## 4. Database Setup (PostgreSQL Optional)

SQLite works automatically on first backend startup. To switch to PostgreSQL:
1. Create a database (e.g. `hackathon_db`).
2. Uncomment `psycopg2-binary` in `backend/requirements.txt` and run `pip install psycopg2-binary`.
3. Update `DATABASE_URL` in `.env` / `backend/.env`:
   ```env
   DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/hackathon_db
   ```
4. Optionally run `database/schema.sql` and `database/seed.sql` (or let SQLAlchemy auto-create tables on startup).

---

## 5. Running Tests

### Backend & AI Module Tests
```bat
cd backend
venv\Scripts\activate
pytest
```

### Frontend Tests
```bat
cd frontend
npm test
```
