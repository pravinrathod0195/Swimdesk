from celery import Celery
import os
from .config import settings
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio, time

REDIS = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery = Celery("app", broker=REDIS, backend=REDIS)

@celery.task
def check_sla_and_emit():
    client = AsyncIOMotorClient(os.getenv("MONGO_URI","mongodb://localhost:27017"))
    db = client[os.getenv("DB_NAME","supportdb")]
    now = time.time()
    # naive check: find open tickets older than X and create sla_breach audit logs
    import asyncio
    async def _run():
        tickets = await db.tickets.find({"status": {"$ne": "resolved"}}).to_list(length=1000)
        for t in tickets:
            created = t.get("created_at", now)
            age = now - created
            # example: high priority > 3600s is breach
            if t.get("priority") == "high" and age > 3600:
                await db.audit_logs.insert_one({"actor_id": None, "action": "sla_breach", "target_type":"ticket", "target_id": t["_id"], "metadata": {"age": age}, "timestamp": now})
    loop = asyncio.get_event_loop()
    loop.run_until_complete(_run())
