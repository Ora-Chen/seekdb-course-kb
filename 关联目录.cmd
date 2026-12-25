@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set V2_TEST=0
".venv\Scripts\python.exe" -B v2\link_folder.py
pause
