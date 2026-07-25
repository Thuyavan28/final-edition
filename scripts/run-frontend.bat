@echo off
setlocal
cd /d "%~dp0..\frontend"
if not exist node_modules (
  echo Frontend dependencies missing. Run scripts\setup-windows.bat first.
  pause
  exit /b 1
)
npm run dev
endlocal
