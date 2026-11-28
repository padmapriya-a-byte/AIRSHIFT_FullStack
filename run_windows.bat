@echo off
cd /d "%~dp0"
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
if not exist .env copy .env.example .env
python -m uvicorn backend.main:app --reload
pause
