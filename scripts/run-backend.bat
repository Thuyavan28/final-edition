@echo off
setlocal
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe (
  echo Run scripts\setup-windows.bat first.
  pause
  exit /b 1
)
call .venv\Scripts\activate
python -m uvicorn backend.app.main:app --reload --port 8000
endlocal
