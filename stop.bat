@echo off
echo ============================================
echo     Law Consult System - Quick Stop
echo ============================================
echo.

echo [STOP] Backend Service (Flask) - Port 5000
echo --------------------------------------------
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5000.*LISTENING"') do (
    echo Stopping PID: %%a
    taskkill /f /pid %%a >nul 2>&1
)

echo.
echo [STOP] Frontend Service (Vue + Vite) - Port 5173
echo --------------------------------------------
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173.*LISTENING"') do (
    echo Stopping PID: %%a
    taskkill /f /pid %%a >nul 2>&1
)

echo.
echo [STOP] Node.js processes (Vite)
echo --------------------------------------------
taskkill /f /im node.exe >nul 2>&1 && echo All Node.js processes stopped
echo.

echo ============================================
echo              Services Stopped!
echo ============================================
echo.
pause