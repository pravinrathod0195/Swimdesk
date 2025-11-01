from fastapi import APIRouter, Depends
from ..deps import get_db, get_current_user, require_admin

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/tickets-per-agent")
async def tickets_per_agent(db=Depends(get_db), admin=Depends(require_admin)):
    pipeline = [
        {"$match": {}},
        {"$group": {"_id": "$assigned_to", "count": {"$sum": 1}}},
    ]
    res = await db.tickets.aggregate(pipeline).to_list(length=1000)
    return res

@router.get("/sla-breaches")
async def sla_breaches(db=Depends(get_db), admin=Depends(require_admin)):
    # simplistic SLA breach computation
    now = __import__('time').time()
    res = await db.audit_logs.find({"action": "sla_breach"}).to_list(length=1000)
    return res
