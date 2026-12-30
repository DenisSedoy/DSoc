@echo off
cd /d "%~dp0"
docker compose up -d --build
if errorlevel 1 (
  echo Docker failed. Start Docker Desktop and try again.
  pause
  exit /b 1
)
start "" "http://127.0.0.1:8080/login.php"
pause
