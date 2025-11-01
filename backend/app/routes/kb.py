from fastapi import APIRouter, Depends
from ..deps import get_db, get_current_user, require_admin
from ..crud import write_audit_log
from bson import ObjectId

router = APIRouter(prefix="/kb", tags=["kb"])

@router.post("/article")
async def create_article(title: str, content: str, tags: list[str] = [], db=Depends(get_db), user=Depends(get_current_user)):
    res = await db.kb.insert_one({"title": title, "content": content, "tags": tags, "created_by": ObjectId(user["_id"]), "created_at": __import__('time').time()})
    await write_audit_log(db, str(user["_id"]), "kb_article_created", "kb", str(res.inserted_id), {"title": title})
    return {"id": str(res.inserted_id)}

@router.get("/search")
async def search(q: str, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.kb.find({"$or":[{"title":{"$regex": q, "$options":"i"}}, {"content":{"$regex": q, "$options":"i"}}]}).limit(50)
    return await cursor.to_list(length=50)
