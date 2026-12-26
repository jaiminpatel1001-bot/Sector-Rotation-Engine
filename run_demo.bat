@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python rotation.py) else (py -3 rotation.py)
if errorlevel 1 (pause & exit /b 1)
start "" "%~dp0output\dashboard.html"
