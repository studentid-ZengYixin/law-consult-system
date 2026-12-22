@echo off
cd /d "%~dp0"

echo Starting Law Consult System with Docker...
echo.

docker compose up -d
if errorlevel 1 (
    echo.
    echo [ERROR] Docker start failed. Please make sure Docker Desktop is running.
    pause
    exit /b 1
)

echo.
echo Services are running!
echo Open: http://localhost/
pause