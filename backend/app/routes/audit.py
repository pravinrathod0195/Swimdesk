from fastapi import APIRouter, Depends, Response, HTTPException
from ..deps import get_db, require_admin, get_current_user
import csv, io, time, json

router = APIRouter(prefix="/audit", tags=["audit"])

@router.get('/')
async def list_logs(limit: int = 50, skip: int = 0, q: str | None = None, action: str | None = None, target_type: str | None = None, db=Depends(get_db), user=Depends(require_admin)):
    filt = {}
    if q:
        filt.update({'$or':[{'metadata.'+k: {'$regex': q,'$options':'i'}} for k in ['title','comment','reason']]})
    if action: filt['action'] = action
    if target_type: filt['target_type'] = target_type
    cursor = db.audit_logs.find(filt).sort('timestamp', -1).skip(skip).limit(limit)
    rows = await cursor.to_list(length=limit)
    out = []
    for r in rows:
        r['id'] = str(r['_id'])
        r['actor_id'] = str(r['actor_id']) if r.get('actor_id') else None
        r['timestamp'] = r.get('timestamp')
        out.append({k:v for k,v in r.items() if k!='_id'})
    return out

@router.get('/export')
async def export_logs(limit: int = 1000, db=Depends(get_db), user=Depends(require_admin)):
    cursor = db.audit_logs.find().sort('timestamp', -1).limit(limit)
    rows = await cursor.to_list(length=limit)
    def iter_csv():
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(['id','timestamp','actor_id','action','target_type','target_id','metadata'])
        yield buf.getvalue()
        buf.seek(0); buf.truncate(0)
        for r in rows:
            writer.writerow([str(r.get('_id')), r.get('timestamp'), str(r.get('actor_id')) if r.get('actor_id') else '', r.get('action'), r.get('target_type'), str(r.get('target_id')) if r.get('target_id') else '', json.dumps(r.get('metadata') or {})])
            yield buf.getvalue()
            buf.seek(0); buf.truncate(0)
    return Response(content=''.join(list(iter_csv())), media_type='text/csv')
