from fastapi import APIRouter, Depends, HTTPException
from ..deps import get_db, require_admin, get_current_user
from bson import ObjectId
from ..crud import write_audit_log
import asyncio

router = APIRouter(prefix="/workflows", tags=["workflows"])

@router.post("/")
async def create_workflow(name: str, trigger: str, conditions: dict = {}, actions: list = [], admin=Depends(require_admin), db=Depends(get_db)):
    doc = {"name": name, "trigger": trigger, "conditions": conditions, "actions": actions, "enabled": True}
    res = await db.workflows.insert_one(doc)
    await write_audit_log(db, admin["_id"], "workflow_created", "workflow", str(res.inserted_id), {"trigger": trigger})
    return {"id": str(res.inserted_id)}

@router.get("/")
async def list_workflows(db=Depends(get_db), user=Depends(get_current_user)):
    return await db.workflows.find().to_list(length=1000)

# simple executor: evaluate conditions (very basic) and execute actions
async def evaluate_and_execute(db, event: dict):
    # event contains action, ticket, metadata...
    workflows = await db.workflows.find({"enabled": True}).to_list(length=1000)
    for w in workflows:
        # naive condition check: all key equalities in conditions
        ok = True
        for k, v in (w.get("conditions") or {}).items():
            if event.get("metadata", {}).get(k) != v:
                ok = False; break
        if ok:
            for action in w.get("actions", []):
                if action.get("type") == "assign":
                    await db.tickets.update_one({"_id": ObjectId(event.get("target_id"))}, {"$set": {"assigned_to": ObjectId(action.get("agent_id"))}})
                    await write_audit_log(db, None, "workflow_assigned", "ticket", event.get("target_id"), {"workflow": w.get("_id")})
                if action.get("type") == "notify":
                    # push notification to alerts async
                    asyncio.create_task(write_audit_log(db, None, "workflow_notify", "workflow", str(w.get("_id")), {"channel": action.get("channel"), "message": action.get("message")}))
