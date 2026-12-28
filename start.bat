@echo off
title FIELDWORK OS Launcher
cd /d "%~dp0"

echo ========================================
echo         FIELDWORK OS LAUNCHER
echo ========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found.
    pause
    exit /b 1
)

echo Checking Ollama...

ollama list >nul 2>&1

if errorlevel 1 (
    echo Starting Ollama...
    start "Ollama Server" cmd /k ollama serve
    timeout /t 3 /nobreak >nul
)

echo Starting FastAPI backend...

start "FIELDWORK Backend" cmd /k .venv\Scripts\python.exe -m uvicorn app.main:app --reload

echo Starting Streamlit frontend...

start "FIELDWORK Frontend" cmd /k .venv\Scripts\python.exe -m streamlit run app/frontend/dashboard.py --server.address 127.0.0.1 --server.port 8501 --server.enableStaticServing true --server.headless true

echo.
echo FIELDWORK OS is starting...
echo.

timeout /t 3 /nobreak >nul

start "" "http://127.0.0.1:8501"

exit