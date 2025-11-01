from fastapi import APIRouter, Depends, HTTPException
from ..deps import get_db, get_current_user, require_admin
from ..crud import write_audit_log
from bson import ObjectId

router = APIRouter(prefix="/sla", tags=["sla"])

@router.post("/")
async def create_sla(name: str, first_response_seconds: int = 900, resolution_seconds: int = 14400, db=Depends(get_db), admin=Depends(require_admin)):
    res = await db.slas.insert_one({"name": name, "first_response_seconds": first_response_seconds, "resolution_seconds": resolution_seconds})
    await write_audit_log(db, admin["_id"], "sla_created", "sla", str(res.inserted_id), {"name": name})
    return {"id": str(res.inserted_id)}

@router.get("/")
async def list_slas(db=Depends(get_db), user=Depends(get_current_user)):
    items = await db.slas.find().to_list(length=1000)
    return items
