@echo off
chcp 65001 >nul
title Khaled AI Agent - Khaled Salman (c) 2026
cd /d "%~dp0"
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)
python app.py
if errorlevel 1 (
    echo.
    echo [ERROR] Khaled AI exited with an error. Check logs\khaled_ai.log
    pause
)
