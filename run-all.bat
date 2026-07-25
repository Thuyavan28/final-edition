@echo off
cd /d "%~dp0"
start "Quantum Bank Backend" cmd /k scripts\run-backend.bat
start "Quantum Bank Frontend" cmd /k scripts\run-frontend.bat
