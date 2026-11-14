@echo off
setlocal enabledelayedexpansion
title Arogya Mithra - Clinical Copilot Launcher

echo ===============================================================================
echo                AROGYA MITHRA - OUTPATIENT CLINICAL AI COPILOT
echo                         System Startup Launcher
echo ===============================================================================
echo.

:: Get directory of this batch file (root of project)
set "PROJECT_ROOT=%~dp0"
cd /d "%PROJECT_ROOT%"

:: Check if virtual environment exists
if not exist "%PROJECT_ROOT%\.venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at .venv\Scripts\python.exe!
    echo Please ensure the Python 3.12 virtual environment is present.
    pause
    exit /b 1
)

echo [1/2] Launching Arogya Mithra Backend API Server (FastAPI / Uvicorn)...
echo       Endpoint: http://127.0.0.1:8000
echo       API Docs: http://127.0.0.1:8000/docs
echo.

:: Start FastAPI backend in a separate terminal window
start "Arogya Mithra - Backend API Server (Port 8000)" cmd /k "cd /d "%PROJECT_ROOT%" && .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload"

echo [2/2] Checking Frontend Development Environment...
if exist "%PROJECT_ROOT%\node_modules" (
    echo       Found node_modules. Launching Vite frontend dev server...
    echo       Frontend URL: http://localhost:5173
    start "Arogya Mithra - Frontend Web (Vite)" cmd /k "cd /d "%PROJECT_ROOT%" && npm run dev"
) else (
    echo.
    echo       [NOTE] Local 'node_modules' is not yet installed in this workspace.
    echo       Starting a frontend launcher window ready to run 'npm run dev' once
    echo       dependencies are installed (or run 'npm run dev' after 'npm install').
    echo.
    start "Arogya Mithra - Frontend (Waiting for node_modules / Vite)" cmd /k "cd /d "%PROJECT_ROOT%" && echo To install dependencies when online: npm install && echo Once installed, start frontend with: npm run dev && cmd /k"
)

echo.
echo ===============================================================================
echo [SUCCESS] Launcher initialized. Both processes have been dispatched.
echo           Backend Server : http://127.0.0.1:8000
echo           API Swagger UI : http://127.0.0.1:8000/docs
echo ===============================================================================
echo.
