@echo off
setlocal
echo ============================================
echo Starting TCS AI Hackathon Starter Servers
echo ============================================

cd /d "%~dp0\.."

start "Hackathon Backend (FastAPI)" cmd /k "cd /d %CD%\backend && call venv\Scripts\activate.bat && uvicorn app.main:app --reload"
start "Hackathon Frontend (Vite)" cmd /k "cd /d %CD%\frontend && npm run dev"

echo.
echo Backend starting at:  http://localhost:8000 (Swagger: /docs)
echo Frontend starting at: http://localhost:5173
endlocal
