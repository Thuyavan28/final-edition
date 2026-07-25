@echo off
setlocal
cd /d "%~dp0"
call .venv\Scripts\activate
pytest -q
cd frontend
npm run build
endlocal
