from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from ..deps import get_db, get_current_user
from bson import ObjectId
import time

router = APIRouter(prefix="/collision", tags=["collision"])

# naive locking mechanism
locks = {}  # ticket_id -> {"user_id":..., "expires": timestamp}

@router.post("/lock/{ticket_id}")
async def lock_ticket(ticket_id: str, db=Depends(get_db), user=Depends(get_current_user)):
    now = time.time()
    lock = locks.get(ticket_id)
    if lock and lock["expires"] > now and lock["user_id"] != str(user["_id"]):
        return {"locked": True, "owner": lock["user_id"]}
    # acquire lock for 5 minutes
    locks[ticket_id] = {"user_id": str(user["_id"]), "expires": now + 300}
    return {"locked": False, "owner": str(user["_id"])}

@router.post("/unlock/{ticket_id}")
async def unlock_ticket(ticket_id: str, db=Depends(get_db), user=Depends(get_current_user)):
    lock = locks.get(ticket_id)
    if lock and lock["user_id"] == str(user["_id"]):
        del locks[ticket_id]
    return {"ok": True}
