from fastapi import APIRouter, Depends, HTTPException
from ..deps import get_db, get_current_user, require_admin
from ..crud import write_audit_log
from bson import ObjectId

router = APIRouter(prefix="/agents", tags=["agents"])

@router.post("/register")
async def register_agent(user_id: str, db=Depends(get_db), admin=Depends(require_admin)):
    doc = {"user_id": ObjectId(user_id), "skills": [], "is_online": False, "workload": 0}
    res = await db.agents.insert_one(doc)
    await write_audit_log(db, admin["_id"], "agent_registered", "agent", str(res.inserted_id), {"user_id": user_id})
    return {"id": str(res.inserted_id)}

@router.get("/")
async def list_agents(db=Depends(get_db), user=Depends(get_current_user)):
    items = await db.agents.find().to_list(length=1000)
    for i in items:
        i["_id"] = str(i["_id"])
    return items

@router.post("/{agent_id}/status")
async def set_status(agent_id: str, online: bool, db=Depends(get_db), user=Depends(get_current_user)):
    await db.agents.update_one({"_id": ObjectId(agent_id)}, {"$set": {"is_online": online, "last_seen": __import__('time').time()}})
    return {"ok": True}
