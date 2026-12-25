@echo off
setlocal
echo ============================================
echo TCS AI Hackathon Starter - Windows Setup
echo ============================================

cd /d "%~dp0\.."

if not exist ".env" (
    copy ".env.example" ".env"
    echo Created .env from .env.example
)

if not exist "backend\.env" (
    copy "backend\.env.example" "backend\.env"
    echo Created backend\.env from backend\.env.example
)

echo.
echo [1/2] Setting up Python backend virtual environment...
cd backend
if not exist "venv" (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt
if errorlevel 1 (
    echo Backend dependency installation failed.
    exit /b 1
)
deactivate
cd ..

echo.
echo [2/2] Installing frontend dependencies...
cd frontend
call npm install
if errorlevel 1 (
    echo Frontend dependency installation failed.
    exit /b 1
)
cd ..

echo.
echo Setup complete! Run scripts\run.bat to start both servers.
endlocal
