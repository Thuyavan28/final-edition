@echo off
echo ============================================
echo   Quantum Bank - Full System Startup
echo ============================================
echo.

echo [1/4] Installing backend dependencies...
pip install -r requirements.txt
echo.

echo [2/4] Seeding database with demo data...
cd backend
python seed.py
cd ..
echo.

echo [3/4] Starting backend server on port 8000...
start "Quantum Bank API" cmd /c "cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 3 /nobreak >nul
echo.

echo [4/4] Starting frontends...
start "Customer App" cmd /c "cd customer-app && npm run dev"
start "Admin Dashboard" cmd /c "cd admin-dashboard && npm run dev"
echo.

echo ============================================
echo   All services started!
echo ============================================
echo   Backend API:    http://localhost:8000/docs
echo   Customer App:   http://localhost:5173
echo   Admin Dashboard: http://localhost:5174
echo ============================================
echo.
echo   Demo Accounts:
echo   Customer: arjun@quantumbank.com / password123
echo   Admin: admin@quantumbank.com / admin123
echo   UPI PIN: 123456
echo ============================================
pause
