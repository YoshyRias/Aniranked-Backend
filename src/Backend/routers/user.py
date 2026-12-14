from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

import auth
from database import get_db
from models import User

password_hash = PasswordHash.recommended()
router = APIRouter(prefix="/User", tags=["User"])

ROLE_PERMISSIONS = {
    "user": {"content:create", "content:delete_own"},
    "admin": {"content:create", "content:delete_own", "content:delete_any", "users:manage"},
}


# ---------- Schemas ----------
class Register(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    UserId: int
    Username: str
    Role: str
    Picture: str | None = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class RoleUpdate(BaseModel):
    role: Literal["user", "admin"]


# ---------- Berechtigungen ----------
def get_current_user(token: str = Depends(auth.oauth2_scheme), db: Session = Depends(get_db)) -> User:
    error = HTTPException(401, "Nicht authentifiziert", {"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM],
                             options={"require": ["exp", "sub"]})
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        raise error
    if not user:
        raise error
    return user

def has_permission(user: User, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(user.Role, set())

def require(permission: str):
    def check(user: User = Depends(get_current_user)) -> User:
        if not has_permission(user, permission):
            raise HTTPException(403, "Keine Berechtigung")
        return user
    return check


# ---------- Endpunkte ----------
@router.post("/register", status_code=201, response_model=UserResponse)
def register(data: Register, db: Session = Depends(get_db)):
    if db.query(User).filter(User.Username == data.username).first():
        raise HTTPException(409, "Benutzername vergeben")
    user = User(Username=data.username, HashedPassword=password_hash.hash(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.post("/token", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.Username == form.username).first()
    if not user or not password_hash.verify(form.password, user.HashedPassword):
        raise HTTPException(401, "Login fehlgeschlagen")
    expires = datetime.now(timezone.utc) + timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = jwt.encode({"sub": str(user.UserId), "exp": expires},
                       auth.SECRET_KEY, algorithm=auth.ALGORITHM)
    return {"access_token": token, "token_type": "bearer", "user": user}

@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user

@router.patch("/{user_id}/role", response_model=UserResponse)
def change_role(user_id: int, data: RoleUpdate, db: Session = Depends(get_db),
                admin: User = Depends(require("users:manage"))):
    if user_id == admin.UserId:
        raise HTTPException(400, "Eigene Rolle kann nicht geändert werden")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "Benutzer nicht gefunden")
    user.Role = data.role
    db.commit()
    db.refresh(user)
    return user