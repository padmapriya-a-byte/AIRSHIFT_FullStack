#!/usr/bin/env bash
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
[ -f .env ] || cp .env.example .env
python -m uvicorn backend.main:app --reload
