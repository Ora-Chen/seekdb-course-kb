@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONDONTWRITEBYTECODE=1
set OPENBLAS_NUM_THREADS=1
set OMP_NUM_THREADS=1
set V2_TEST=0
".venv\Scripts\python.exe" -u v2\app.py --personal %*
if errorlevel 1 if "%~1"=="" pause
