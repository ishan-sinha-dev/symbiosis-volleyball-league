# Symbiosis Volleyball League 26-27 - Player Auction

FastAPI backend + React (Vite) frontend. Admin runs the auction; team captains view only.

## Run
```
pip install fastapi uvicorn
cd web && npm install && npm run build && cd ..
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```
Open http://localhost:8000. Put the players CSV at `players.csv` (or import it from Admin) before the first start.

Default logins: `admin` / `admin123`; teams use the team name (e.g. `aces`) with the captain's first name as password. Change them in the Admin tab.
