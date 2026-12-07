@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Please create .venv and install requirements first. See README.md
  pause
  exit /b 1
)
start "Xueban API" /min .venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
 timeout /t 2 >nul
start "" http://127.0.0.1:8000
