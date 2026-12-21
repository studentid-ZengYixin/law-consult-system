@echo off
cd /d "%~dp0"

echo Starting Law Consult System...
echo.

echo [1] Starting Backend (Flask) at http://localhost:5000
start "Backend - Flask" cmd /k "cd /d "%~dp0law-platform-backend" && "%~dp0.venv\Scripts\python.exe" run.py"

timeout /t 3 /nobreak >nul

echo [2] Starting Frontend (Vue) at http://localhost:5173
start "Frontend - Vue" cmd /k "cd /d "%~dp0law-platform-frontend" && npm run dev"

echo.
echo Services started!
echo Backend: http://localhost:5000
echo Frontend: http://localhost:5173
echo.
pause