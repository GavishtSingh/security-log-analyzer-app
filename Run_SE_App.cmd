@echo off
rem Local start on this laptop: PostgreSQL from E:\Tools, then the app on http://localhost:8000
set PGBIN=E:\Tools\pgsql\bin
set PGDATA=E:\Tools\pgdata
"%PGBIN%\pg_isready.exe" -h localhost -p 5432 >nul 2>&1
if errorlevel 1 (
  echo Starting PostgreSQL...
  "%PGBIN%\pg_ctl.exe" -D "%PGDATA%" -l "%PGDATA%\server.log" -o "-p 5432 -c listen_addresses=localhost" start
)
cd /d "%~dp0backend"
start "" http://localhost:8000
".venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000
