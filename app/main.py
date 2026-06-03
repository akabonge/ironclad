from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from app.router import router
from app.tools.mock_db import init_db

app = FastAPI(
    title="Ironclad Home Services — Rex AI Dispatcher",
    description="Agentic AI dispatcher for HVAC, plumbing, and electrical services in Fredericksburg, VA",
    version="1.0.0",
)

init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

_frontend = Path(__file__).parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(_frontend / "static")), name="static")


@app.get("/")
async def index():
    return FileResponse(str(_frontend / "index.html"))


@app.get("/admin")
async def admin_page():
    return FileResponse(str(_frontend / "admin.html"))


@app.get("/api/admin/data")
async def admin_data(key: str = ""):
    from app.config import get_settings
    from app.tools.mock_db import get_conn
    from datetime import date as _date
    from fastapi.responses import JSONResponse
    settings = get_settings()
    if key != settings.admin_key:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    conn = get_conn()
    tickets = conn.execute("SELECT * FROM service_tickets ORDER BY created_at DESC").fetchall()
    conn.close()
    today = _date.today().isoformat()
    data = [dict(t) for t in tickets]
    return JSONResponse({
        "stats": {
            "total": len(data),
            "emergency": sum(1 for t in data if t.get("is_emergency")),
            "today": sum(1 for t in data if t.get("date") == today),
            "scheduled": sum(1 for t in data if t.get("status") == "scheduled"),
        },
        "tickets": data,
    })
