@echo off
setlocal EnableDelayedExpansion
title SentinelTrap AI - TN Police Cyber Crime Wing Launcher

cd /d "%~dp0"

if not exist ".env" (
    if exist ".env.example" (
        echo [INFO] Creating .env from .env.example...
        copy /Y ".env.example" ".env" >nul
    )
)

set "PYTHON_EXE=python"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=.venv\Scripts\python.exe"
)

echo ==============================================================
echo   SentinelTrap AI - TN Police Hackathon 2027 (Local Mode)
echo ==============================================================
echo Using Python: %PYTHON_EXE%
echo.

echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "SentinelTrap AI - FastAPI Backend" cmd /k "%PYTHON_EXE% -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Streamlit Officer Dashboard on http://127.0.0.1:8501 ...
start "SentinelTrap AI - Officer Dashboard" cmd /k "%PYTHON_EXE% -m streamlit run dashboard/app.py --server.port 8501 --server.address 127.0.0.1"

echo.
echo [READY] Both services launched in separate windows:
echo   - API Docs (Swagger): http://127.0.0.1:8000/docs
echo   - Officer Dashboard:  http://127.0.0.1:8501
echo.
echo Tip: Ensure Ollama is running ("ollama serve") for live LLM replies.
echo      If Ollama is paused, SentinelTrap AI automatically switches to
echo      smart multilingual demo fallback mode so your demo never crashes.
pause
