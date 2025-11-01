from fastapi import FastAPI
from .routes import tickets, auth, ws, audit
from .config import settings
import os, asyncio
from .retention import run_retention_loop
from motor.motor_asyncio import AsyncIOMotorClient

app = FastAPI(title="Support Ticket API")

app.include_router(auth.router)
app.include_router(tickets.router)
app.include_router(ws.router)
app.include_router(audit.router)

@app.on_event("startup")
async def startup_event():
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    try:
        client = AsyncIOMotorClient(settings.MONGO_URI)
        db = client[settings.DB_NAME]
        asyncio.create_task(run_retention_loop(db))
    except Exception as e:
        print('failed to start retention loop', e)


from .routes import agents, teams, sla, workflows, kb, collision, analytics
app.include_router(agents.router)
app.include_router(teams.router)
app.include_router(sla.router)
app.include_router(workflows.router)
app.include_router(kb.router)
app.include_router(collision.router)
app.include_router(analytics.router)
