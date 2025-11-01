from fastapi import APIRouter, Depends, HTTPException, Form
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
from passlib.context import CryptContext
from ..config import settings
from ..deps import get_db
from ..crud import write_audit_log, get_user_by_id
import time

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db=Depends(get_db)):
    user = await db.users.find_one({"email": form_data.username})
    if not user:
        await write_audit_log(db=db, actor_id=None, action='user_login_failed', target_type='user', target_id=None, metadata={'username': form_data.username})
        raise HTTPException(400, "Invalid credentials")
    if not pwd_ctx.verify(form_data.password, user["hashed_password"]):
        await write_audit_log(db=db, actor_id=str(user['_id']), action='user_login_failed', target_type='user', target_id=str(user['_id']), metadata={'username': form_data.username})
        raise HTTPException(400, "Invalid credentials")
    token = jwt.encode({"sub": str(user["_id"])}, settings.SECRET_KEY, algorithm="HS256")
    # successful login audit
    await write_audit_log(db=db, actor_id=str(user['_id']), action='user_login', target_type='user', target_id=str(user['_id']))
    return {"access_token": token, "token_type": "bearer"}

@router.post("/register")
async def register(email: str = Form(...), password: str = Form(...), full_name: str = Form(''), db=Depends(get_db)):
    hashed = pwd_ctx.hash(password)
    res = await db.users.insert_one({"email": email, "hashed_password": hashed, "full_name": full_name, "role": "customer"})
    await write_audit_log(db=db, actor_id=str(res.inserted_id), action='user_registered', target_type='user', target_id=str(res.inserted_id), metadata={'email': email})
    return {"id": str(res.inserted_id), "email": email}
