import time
from bson import ObjectId
from .routes.ws import manager
from .config import settings
from .alerts import dispatch_alerts

async def create_ticket(db, ticket_data: dict):
    now = time.time()
    ticket_data.update({"created_at": now, "updated_at": now})
    res = await db.tickets.insert_one(ticket_data)
    return await db.tickets.find_one({"_id": res.inserted_id})

async def get_ticket(db, ticket_id: str):
    return await db.tickets.find_one({"_id": ObjectId(ticket_id)})

async def list_tickets(db, skip=0, limit=20, q=None, status=None, assigned_to=None):
    filt = {}
    if q:
        filt.update({"$or": [{"title": {'$regex': q, '$options': 'i'}}, {"description": {'$regex': q, '$options': 'i'}}]})
    if status:
        filt.update({"status": status})
    if assigned_to:
        filt.update({"assigned_to": ObjectId(assigned_to)})
    cursor = db.tickets.find(filt).skip(skip).limit(limit).sort("created_at", -1)
    return await cursor.to_list(length=limit)

async def add_comment(db, ticket_id, author_id, text):
    now = time.time()
    comment = {"ticket_id": ObjectId(ticket_id), "author": ObjectId(author_id), "text": text, "created_at": now}
    res = await db.comments.insert_one(comment)
    return await db.comments.find_one({"_id": res.inserted_id})

async def get_user_by_id(db, user_id: str):
    from bson import ObjectId
    return await db.users.find_one({"_id": ObjectId(user_id)})

async def write_audit_log(db, actor_id, action, target_type, target_id=None, metadata=None, raise_alert=False):
    doc = {
        'actor_id': ObjectId(actor_id) if actor_id else None,
        'action': action,
        'target_type': target_type,
        'target_id': ObjectId(target_id) if target_id else None,
        'metadata': metadata or {},
        'timestamp': time.time(),
    }
    res = await db.audit_logs.insert_one(doc)
    doc['_id'] = res.inserted_id
    # Broadcast a lightweight version to WebSocket clients
    try:
        ev = {'type': 'audit_event', 'event': {
            'id': str(doc['_id']),
            'actor_id': str(actor_id) if actor_id else None,
            'action': action,
            'target_type': target_type,
            'target_id': str(target_id) if target_id else None,
            'metadata': metadata or {},
            'timestamp': doc['timestamp']
        }}
        await manager.broadcast(ev)
    except Exception:
        pass
    # Alerting for sensitive actions (non-blocking)
    try:
        sensitive = [s.strip() for s in (getattr(settings, 'SENSITIVE_AUDIT_ACTIONS', '') or '').split(',') if s.strip()]
        if action in sensitive or raise_alert:
            subject = f"[ALERT] {action}"
            body = f"Action: {action}\\nActor: {actor_id}\\nTarget: {target_type}:{target_id}\\nMetadata: {metadata or {}}\\nTime: {doc['timestamp']}"
            import asyncio
            asyncio.create_task(dispatch_alerts(subject, body))
    except Exception:
        pass
    return doc
