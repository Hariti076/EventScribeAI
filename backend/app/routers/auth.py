import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from ..db import db_session, row_to_dict, utcnow_iso
from ..models import UserLogin, UserRegister
from ..services.security import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register")
def register(payload: UserRegister):
    email = payload.email.strip().lower()
    with db_session() as conn:
        if conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
        uid = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO users (id, email, name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (uid, email, payload.name.strip(), payload.role, hash_password(payload.password), utcnow_iso()),
        )
    token = create_access_token(uid, email, payload.role, payload.name.strip())
    return {"access_token": token, "token_type": "bearer", "user": {"id": uid, "email": email, "name": payload.name.strip(), "role": payload.role}}


@router.post("/login")
def login(payload: UserLogin):
    email = payload.email.strip().lower()
    with db_session() as conn:
        user = row_to_dict(conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone())
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token(user["id"], user["email"], user["role"], user["name"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]},
    }


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {"user": user}
