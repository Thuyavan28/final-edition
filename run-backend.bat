@echo off
echo Starting Quantum Bank Backend...
cd backend
pip install -r ../requirements.txt
python seed.py
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
