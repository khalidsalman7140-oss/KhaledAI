@echo off
chcp 65001 >nul
title Khaled AI - Uninstall
echo This removes autostart and optionally all data.
python -c "from app.services.autostart import disable_autostart; print(disable_autostart())" 2>nul
set /p DEL="Delete all data including logs and history? (yes/no): "
if /i "%DEL%"=="yes" (
    rmdir /s /q data logs screenshots recordings security_events 2>nul
    echo Data removed.
)
echo Uninstall steps done.
pause
