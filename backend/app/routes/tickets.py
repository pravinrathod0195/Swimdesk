from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from ..deps import get_db, get_current_user, require_admin
from ..crud import create_ticket, get_ticket, list_tickets, add_comment, write_audit_log, get_user_by_id
from ..config import settings
from bson import ObjectId
import os, uuid, aiofiles, boto3, time

router = APIRouter(prefix="/tickets", tags=["tickets"])

def upload_to_s3_local(path, filename):
    s3 = boto3.client('s3', endpoint_url=settings.S3_ENDPOINT,
                      aws_access_key_id=settings.S3_ACCESS_KEY,
                      aws_secret_access_key=settings.S3_SECRET_KEY)
    key = f"attachments/{uuid.uuid4().hex}_{filename}"
    s3.upload_file(path, settings.S3_BUCKET, key)
    return key

@router.post("/", status_code=201)
async def create_ticket_endpoint(title: str = Form(...), description: str = Form(...), files: list[UploadFile] | None = None, db=Depends(get_db), user=Depends(get_current_user)):
    ticket_doc = {"title": title, "description": description, "created_by": ObjectId(user["_id"]), "status":"open", "priority":"medium", "tags": []}
    ticket = await create_ticket(db, ticket_doc)
    # handle attachments (async write)
    if files:
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        for f in files:
            filename = f.filename
            out_path = os.path.join(settings.UPLOAD_DIR, f"{ticket['_id']}_{filename}")
            async with aiofiles.open(out_path, 'wb') as out_f:
                content = await f.read()
                await out_f.write(content)
            if settings.S3_ENABLED:
                key = upload_to_s3_local(out_path, filename)
                await db.tickets.update_one({"_id": ticket["_id"]}, {"$push": {"attachments": key}})
            else:
                await db.tickets.update_one({"_id": ticket["_id"]}, {"$push": {"attachments": out_path}})
    # audit log
    await write_audit_log(db=db, actor_id=str(user["_id"]), action='ticket_created', target_type='ticket', target_id=str(ticket['_id']), metadata={'title': title})
    return await get_ticket(db, str(ticket["_id"]))

@router.get("/{ticket_id}")
async def get_ticket_endpoint(ticket_id: str, db=Depends(get_db), user=Depends(get_current_user)):
    ticket = await get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    return ticket

@router.get("/")
async def list_tickets_endpoint(skip: int = 0, limit: int = 20, q: str | None = None, status: str | None = None, db=Depends(get_db), user=Depends(get_current_user)):
    tickets = await list_tickets(db, skip, limit, q, status)
    return {"items": tickets, "count": len(tickets)}

@router.post("/{ticket_id}/comments")
async def add_comment_endpoint(ticket_id: str, text: str = Form(...), db=Depends(get_db), user=Depends(get_current_user)):
    comment = await add_comment(db, ticket_id, user["_id"], text)
    await write_audit_log(db=db, actor_id=str(user["_id"]), action='comment_added', target_type='ticket', target_id=ticket_id, metadata={'comment_id': str(comment['_id'])})
    return comment

@router.post('/{ticket_id}/status')
async def change_status(ticket_id: str, new_status: str = Form(...), db=Depends(get_db), user=Depends(get_current_user)):
    ticket = await get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(404, 'ticket not found')
    old = ticket.get('status')
    await db.tickets.update_one({'_id': ticket['_id']}, {'$set': {'status': new_status, 'updated_at': time.time()}})
    await write_audit_log(db=db, actor_id=str(user['_id']), action='ticket_status_changed', target_type='ticket', target_id=ticket_id, metadata={'from': old, 'to': new_status})
    return {'ok': True}

@router.post('/{ticket_id}/assign')
async def assign_ticket(ticket_id: str, agent_id: str = Form(...), db=Depends(get_db), user=Depends(get_current_user)):
    ticket = await get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(404, 'ticket not found')
    await db.tickets.update_one({'_id': ticket['_id']}, {'$set': {'assigned_to': ObjectId(agent_id), 'updated_at': time.time()}})
    await write_audit_log(db=db, actor_id=str(user['_id']), action='ticket_assigned', target_type='ticket', target_id=ticket_id, metadata={'assigned_to': agent_id})
    return {'ok': True}
