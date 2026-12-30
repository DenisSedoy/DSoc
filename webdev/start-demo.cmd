@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python portable.py --db evidence/demo.sqlite3
) else (
  py -3 portable.py --db evidence/demo.sqlite3
)
pause
