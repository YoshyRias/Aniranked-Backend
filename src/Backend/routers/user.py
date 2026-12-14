from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth
from database import get_db
from models import User, ApiKey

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

class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

class ApiKeyInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ApiKeyId: int
    Name: str
    Prefix: str
    CreatedAt: datetime

class ApiKeyCreated(ApiKeyInfo):
    api_key: str  # only ever returned once, at creation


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

def get_user_from_api_key(api_key: str | None = Depends(auth.api_key_header),
                          db: Session = Depends(get_db)) -> User:
    """Authenticate via the 'A-API-Key' header. Use as a dependency on routes that accept API keys."""
    error = HTTPException(401, "Ungültiger API-Key", {"WWW-Authenticate": "ApiKey"})
    if not api_key:
        raise error
    key = db.query(ApiKey).filter(ApiKey.KeyHash == auth.hash_api_key(api_key)).first()
    if not key:
        raise error
    return key.user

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
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Benutzername vergeben")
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


# ---------- API-Keys ----------
@router.post("/api-keys", status_code=201, response_model=ApiKeyCreated)
def create_api_key(data: ApiKeyCreate, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    plain = auth.generate_api_key()
    key = ApiKey(UserId=user.UserId, Name=data.name, Prefix=plain[:8],
                 KeyHash=auth.hash_api_key(plain))
    db.add(key)
    db.commit()
    db.refresh(key)
    # The plain key is returned only here; the database holds just its hash.
    return {**ApiKeyInfo.model_validate(key).model_dump(), "api_key": plain}

@router.get("/api-keys", response_model=list[ApiKeyInfo])
def list_api_keys(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(ApiKey).filter(ApiKey.UserId == user.UserId).all()

@router.delete("/api-keys/{api_key_id}", status_code=204)
def delete_api_key(api_key_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    key = db.query(ApiKey).filter(ApiKey.ApiKeyId == api_key_id,
                                  ApiKey.UserId == user.UserId).first()
    if not key:
        raise HTTPException(404, "API-Key nicht gefunden")
    db.delete(key)
    db.commit()