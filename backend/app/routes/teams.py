from fastapi import APIRouter, Depends
from ..deps import get_db, require_admin, get_current_user
from ..crud import write_audit_log
from bson import ObjectId

router = APIRouter(prefix="/teams", tags=["teams"])

@router.post("/")
async def create_team(name: str, members: list[str] = [], db=Depends(get_db), admin=Depends(require_admin)):
    members_o = [ObjectId(m) for m in members]
    res = await db.teams.insert_one({"name": name, "members": members_o})
    await write_audit_log(db, admin["_id"], "team_created", "team", str(res.inserted_id), {"members": members})
    return {"id": str(res.inserted_id)}
