@echo off
chcp 65001 >nul
title Khaled AI - Build EXE
echo Building Khaled AI executable...
if not exist .venv (python -m venv .venv)
call .venv\Scripts\activate.bat
pip install pyinstaller
pyinstaller --noconfirm KhaledAI.spec
echo.
echo Done: dist\KhaledAIAgent\KhaledAI.exe
pause
