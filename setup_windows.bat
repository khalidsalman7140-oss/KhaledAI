@echo off
chcp 65001 >nul
title Khaled AI - Setup
echo ==========================================
echo   Khaled AI - Windows Setup (Khaled Salman)
echo ==========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ from python.org
    echo         and check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [1/3] Creating virtual environment (if not exists)...
if not exist .venv (
    python -m venv .venv
)

echo [2/3] Installing requirements...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

echo [3/3] Creating .env from example (if not exists)...
if not exist .env (
    copy .env.example .env >nul
    echo   .env created - edit it only if you need AI or Telegram.
)

echo.
echo Setup complete. Run: run.bat
pause
