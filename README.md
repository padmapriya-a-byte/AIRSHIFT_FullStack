# AIRSHIFT — Full-stack Environmental Intelligence Prototype

This package includes a React-free, responsive browser frontend and a FastAPI + SQLite backend. It is a complete **local full-stack starter** with working REST endpoints and persistent records. It is not yet a production deployment.

## Start on Windows (beginner-friendly)
1. Extract the ZIP to a normal folder (e.g. Documents\AIRSHIFT).
2. Open the extracted **AIRSHIFT_FullStack** folder in VS Code.
3. Double-click `run_windows.bat` (or run it in VS Code terminal).
4. The script creates a Python virtual environment, installs dependencies, and starts the server.
5. Open **http://127.0.0.1:8000** in your browser. Do not use Live Server for this full-stack version.

If Windows says Python is not found, install Python 3.11+ and select “Add Python to PATH”, then run the batch file again.

## API docs
When the server is running, open http://127.0.0.1:8000/docs to explore/test the API.

## Working backend features
- SQLite persistence for profiles, journeys, scenarios, community reports, settings
- CRUD endpoints for family profiles and journeys
- Scenario endpoint saves a run and returns a clearly labeled demo comparison
- Community report submission
- Settings persistence
- Dashboard counts
- CSV export of saved scenarios
- Environmental provider proxy using Open-Meteo (weather and air-quality endpoints; internet required)
- AI companion: safe local fallback, optional Gemini API integration
- Frontend served by FastAPI at the same origin (no CORS setup needed)

## Optional Gemini
1. Open `.env` and add your own key: `GEMINI_API_KEY=...`
2. Restart the server.
3. Never publish `.env`, commit it, or put the key in frontend JavaScript.

## Data / safety transparency
- Demo scenario indexes are illustrative math, not AQI, personal exposure, health risk, or measured pollution reduction.
- Environmental endpoint values are third-party observations/estimates, and availability/coverage depend on provider. Check timestamps and provider metadata.
- Family profile/journey records are local to the SQLite file. The current app does not implement user accounts, authentication, encryption-at-rest, remote family sharing, or GPS tracking. Do not put real sensitive family information into this prototype.
- Before public deployment, add authentication/authorization, rate limiting, secrets management, database migrations, consent audit trail, secure hosting, provider attribution, monitoring, and privacy/legal review.

## Structure
```
AIRSHIFT_FullStack/
  frontend/       HTML, CSS, JavaScript interface
  backend/
    main.py       FastAPI API and SQLite persistence
    requirements.txt
  .env.example
  run_windows.bat
  run_mac_linux.sh
```
