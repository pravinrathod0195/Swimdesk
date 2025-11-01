import asyncio, time
from .config import settings

async def run_retention_loop(db):
    interval = int(getattr(settings, 'AUDIT_RETENTION_CHECK_INTERVAL', 3600) or 3600)
    days = int(getattr(settings, 'AUDIT_RETENTION_DAYS', 365) or 365)
    while True:
        try:
            cutoff = time.time() - (days * 24 * 60 * 60)
            old = await db.audit_logs.find({'timestamp': {'$lt': cutoff}}).to_list(length=1000)
            if old:
                try:
                    await db.audit_logs_archive.insert_many(old)
                    ids = [o['_id'] for o in old]
                    await db.audit_logs.delete_many({'_id': {'$in': ids}})
                    print(f"Archived {len(ids)} audit logs")
                except Exception as e:
                    print('retention archive failed', e)
        except Exception as e:
            print('retention loop error', e)
        await asyncio.sleep(interval)
