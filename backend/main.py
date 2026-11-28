from __future__ import annotations
import os, sqlite3, json, csv, io
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("AIRSHIFT_DB_PATH", ROOT / "backend" / "airshift.db"))
load_dotenv(ROOT / ".env")
app = FastAPI(title="AIRSHIFT Environmental Intelligence API", version="1.0.0",
              description="AIRSHIFT local full-stack demo API")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def db():
    con=sqlite3.connect(DB_PATH); con.row_factory=sqlite3.Row
    return con
def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS profiles(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,role TEXT DEFAULT 'Member',sharing INTEGER DEFAULT 0,created_at TEXT);
        CREATE TABLE IF NOT EXISTS journeys(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,origin TEXT DEFAULT '',destination TEXT DEFAULT '',planned_at TEXT DEFAULT '',status TEXT DEFAULT 'Planned',consented INTEGER DEFAULT 0,created_at TEXT);
        CREATE TABLE IF NOT EXISTS scenarios(id INTEGER PRIMARY KEY AUTOINCREMENT,activity TEXT,duration INTEGER,setting TEXT,time_of_day TEXT,assumption TEXT,score REAL,comparison REAL,created_at TEXT);
        CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT,description TEXT,status TEXT DEFAULT 'Pending review',created_at TEXT);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
        """)
        if c.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]==0:
            now=datetime.now(timezone.utc).isoformat()
            c.executemany("INSERT INTO profiles(name,role,sharing,created_at) VALUES(?,?,?,?)",
                          [("Profile A","Self",0,now),("Profile B","Family",0,now),("Profile C","Family",0,now)])
init_db()

class ProfileIn(BaseModel):
    name:str=Field(min_length=1,max_length=80)
    role:str="Family"
    sharing:bool=False
class JourneyIn(BaseModel):
    title:str=Field(min_length=1,max_length=120)
    origin:str=""
    destination:str=""
    planned_at:str=""
    consented:bool=False
class ScenarioIn(BaseModel):
    activity:str="Outdoor walk"
    duration:int=Field(default=30,ge=5,le=240)
    setting:str="Outdoor"
    time_of_day:str="Morning"
    assumption:str="baseline"
class ReportIn(BaseModel):
    category:str="Other"
    description:str=Field(min_length=2,max_length=1000)
class SettingsIn(BaseModel):
    location:str="Vellore, Tamil Nadu"
    language:str="English"
class ChatIn(BaseModel):
    message:str=Field(min_length=1,max_length=2000)
    context:dict={}
@app.on_event("startup")
def startup(): init_db()

@app.get("/api/health")
def health():
    return {"status":"ok","service":"AIRSHIFT API","database":"sqlite","timestamp":datetime.now(timezone.utc).isoformat()}
@app.get("/api/dashboard")
def dashboard():
    with db() as c:
        return {"profiles":c.execute("SELECT COUNT(*) FROM profiles").fetchone()[0],
                "journeys":c.execute("SELECT COUNT(*) FROM journeys").fetchone()[0],
                "scenarios":c.execute("SELECT COUNT(*) FROM scenarios").fetchone()[0],
                "reports":c.execute("SELECT COUNT(*) FROM reports").fetchone()[0],
                "source":"local database","disclaimer":"Counts are local app records; environmental figures are fetched separately."}
@app.get("/api/profiles")
def profiles():
    with db() as c: return [dict(r) for r in c.execute("SELECT * FROM profiles ORDER BY id")]
@app.post("/api/profiles",status_code=201)
def add_profile(x:ProfileIn):
    with db() as c:
        cur=c.execute("INSERT INTO profiles(name,role,sharing,created_at) VALUES(?,?,?,?)",
                      (x.name,x.role,int(x.sharing),datetime.now(timezone.utc).isoformat()))
        return dict(c.execute("SELECT * FROM profiles WHERE id=?",(cur.lastrowid,)).fetchone())
@app.patch("/api/profiles/{pid}")
def update_profile(pid:int,x:ProfileIn):
    with db() as c:
        cur=c.execute("UPDATE profiles SET name=?,role=?,sharing=? WHERE id=?",(x.name,x.role,int(x.sharing),pid))
        if not cur.rowcount: raise HTTPException(404,"Profile not found")
        return dict(c.execute("SELECT * FROM profiles WHERE id=?",(pid,)).fetchone())
@app.delete("/api/profiles/{pid}")
def delete_profile(pid:int):
    with db() as c:
        cur=c.execute("DELETE FROM profiles WHERE id=?",(pid,))
        if not cur.rowcount: raise HTTPException(404,"Profile not found")
    return {"deleted":pid}
@app.get("/api/journeys")
def journeys():
    with db() as c: return [dict(r) for r in c.execute("SELECT * FROM journeys ORDER BY id DESC")]
@app.post("/api/journeys",status_code=201)
def add_journey(x:JourneyIn):
    with db() as c:
        cur=c.execute("INSERT INTO journeys(title,origin,destination,planned_at,status,consented,created_at) VALUES(?,?,?,?,?,?,?)",
            (x.title,x.origin,x.destination,x.planned_at,"Planned",int(x.consented),datetime.now(timezone.utc).isoformat()))
        return dict(c.execute("SELECT * FROM journeys WHERE id=?",(cur.lastrowid,)).fetchone())
@app.delete("/api/journeys/{jid}")
def delete_journey(jid:int):
    with db() as c:
        cur=c.execute("DELETE FROM journeys WHERE id=?",(jid,))
        if not cur.rowcount: raise HTTPException(404,"Journey not found")
    return {"deleted":jid}
@app.get("/api/scenarios")
def scenarios():
    with db() as c: return [dict(r) for r in c.execute("SELECT * FROM scenarios ORDER BY id DESC LIMIT 50")]
@app.post("/api/scenarios",status_code=201)
def run_scenario(x:ScenarioIn):
    setting=x.setting.lower()
    base=18 if setting=="indoor" else 30 if setting=="mixed" else 45
    factor={"lower":.72,"higher":1.28}.get(x.assumption,1)
    score=round(base*(x.duration/30)*factor,1); alt=round(max(5,score*.82),1)
    with db() as c:
        cur=c.execute("INSERT INTO scenarios(activity,duration,setting,time_of_day,assumption,score,comparison,created_at) VALUES(?,?,?,?,?,?,?,?)",
          (x.activity,x.duration,x.setting,x.time_of_day,x.assumption,score,alt,datetime.now(timezone.utc).isoformat()))
        item=dict(c.execute("SELECT * FROM scenarios WHERE id=?",(cur.lastrowid,)).fetchone())
    item["notice"]="Illustrative interface index only; not AQI, exposure, health, or pollution reduction."
    return item
@app.get("/api/community")
def community():
    with db() as c: return [dict(r) for r in c.execute("SELECT * FROM reports ORDER BY id DESC")]
@app.post("/api/community",status_code=201)
def add_report(x:ReportIn):
    with db() as c:
        cur=c.execute("INSERT INTO reports(category,description,status,created_at) VALUES(?,?,?,?)",
          (x.category,x.description,"Pending review",datetime.now(timezone.utc).isoformat()))
        return dict(c.execute("SELECT * FROM reports WHERE id=?",(cur.lastrowid,)).fetchone())
@app.get("/api/settings")
def get_settings():
    with db() as c: return {r["key"]:json.loads(r["value"]) for r in c.execute("SELECT * FROM settings")}
@app.put("/api/settings")
def put_settings(x:SettingsIn):
    data=x.model_dump()
    with db() as c:
        for k,v in data.items(): c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(k,json.dumps(v)))
    return data
@app.get("/api/environment")
async def environment(latitude:float=12.9165,longitude:float=79.1325):
    # Public Open-Meteo endpoints; location defaults to Vellore, user can pass coordinates.
    params={"latitude":latitude,"longitude":longitude,"current":"temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m","timezone":"auto"}
    airparams={"latitude":latitude,"longitude":longitude,"current":"pm10,pm2_5,us_aqi","timezone":"auto"}
    async with httpx.AsyncClient(timeout=12) as client:
        try:
            w=await client.get("https://api.open-meteo.com/v1/forecast",params=params)
            a=await client.get("https://air-quality-api.open-meteo.com/v1/air-quality",params=airparams)
            w.raise_for_status(); a.raise_for_status()
            return {"weather":w.json().get("current",{}),"air_quality":a.json().get("current",{}),
                    "units":{"weather":w.json().get("current_units",{}),"air_quality":a.json().get("current_units",{})},
                    "source":"Open-Meteo","retrieved_at":datetime.now(timezone.utc).isoformat()}
        except (httpx.HTTPError,ValueError) as e:
            raise HTTPException(502,f"Environmental provider unavailable: {str(e)[:180]}")
@app.post("/api/chat")
async def chat(x:ChatIn):
    key=os.getenv("GEMINI_API_KEY","").strip()
    if key:
        try:
            async with httpx.AsyncClient(timeout=25) as client:
                url=f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
                payload={"contents":[{"parts":[{"text":"You are AIRSHIFT's careful environmental planning assistant. Do not diagnose, claim exact personal exposure, or state modeled reductions as measured. Clearly distinguish observations, forecasts, and assumptions. Keep answer helpful and concise.\nUser: "+x.message}]}]}
                r=await client.post(url,json=payload); r.raise_for_status()
                data=r.json(); answer=data["candidates"][0]["content"]["parts"][0]["text"]
                return {"reply":answer,"mode":"Gemini API","disclaimer":"AI output can be inaccurate; verify important environmental decisions."}
        except Exception as e:
            return {"reply":"The configured AI provider could not respond right now. Check the API key, model access, and network, or use the local guidance below.","mode":"fallback","detail":str(e)[:150]}
    return {"reply":local_answer(x.message),"mode":"local guidance","disclaimer":"This assistant is not a medical or emergency service and does not have live personal exposure data."}
def local_answer(q:str):
    s=q.lower()
    if any(w in s for w in ["aqi","air quality","pollution","pm2"]):
        return "AIRSHIFT can compare environmental observations with your planned activity. Check the timestamp, station/provider, and pollutant before acting; this demo cannot calculate your personal exposure."
    if any(w in s for w in ["weather","rain","wind","temperature"]):
        return "Weather can influence pollutant transport, dispersion, and chemistry. The effect varies by pollutant and local conditions. Open Weather Intelligence to review available readings."
    if any(w in s for w in ["family","track","location","journey"]):
        return "Family and journey features should be opt-in. Share only with chosen people, show when sharing is active, and provide an easy stop-sharing control. AIRSHIFT's local demo does not track GPS."
    if any(w in s for w in ["scenario","simulate","what if"]):
        return "Open Scenario Lab, choose activity, duration, setting, and time, then compare assumptions. The current calculation is an interface demonstration—not a validated exposure or health model."
    return "I can help interpret environmental data, weather context, routine planning, privacy-first family features, or Scenario Lab. Tell me which AIRSHIFT module you're exploring."
@app.get("/api/reports/export.csv")
def export_csv():
    with db() as c:
        rows=c.execute("SELECT id,activity,duration,setting,time_of_day,assumption,score,comparison,created_at FROM scenarios ORDER BY id").fetchall()
    buf=io.StringIO(); writer=csv.writer(buf); writer.writerow(["id","activity","duration_min","setting","time","assumption","demo_index","comparison_index","created_at"])
    writer.writerows([tuple(r) for r in rows]); buf.seek(0)
    return StreamingResponse(iter([buf.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=airshift-scenarios.csv"})

# Serve the UI from the same origin for easy local development.
app.mount("/assets",StaticFiles(directory=ROOT/"frontend"),name="assets")
@app.get("/",include_in_schema=False)
def home(): return FileResponse(ROOT/"frontend"/"index.html")
@app.get("/{file_name}",include_in_schema=False)
def frontend_file(file_name:str):
    if file_name in {"styles.css","app.js","favicon.ico"} and (ROOT/"frontend"/file_name).exists():
        return FileResponse(ROOT/"frontend"/file_name)
    raise HTTPException(404,"Not found")
