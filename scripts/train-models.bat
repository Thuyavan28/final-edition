@echo off
setlocal
cd /d "%~dp0.."
call .venv\Scripts\activate
python -m ml_pipeline.train_models
endlocal
