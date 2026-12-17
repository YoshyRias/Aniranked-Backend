import pathlib

from dotenv import dotenv_values
from fastapi.security import OAuth2PasswordBearer, APIKeyHeader
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas import UserResponse,Register,TokenResponse,RoleUpdate

config = dotenv_values(pathlib.Path(__file__).resolve().parent / ".env")

api_key_header = APIKeyHeader(name="A-API-Key", auto_error=False)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="User/token")

SECRET_KEY = config["SECRET_KEY"]
ALGORITHM = config.get("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(config.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))


ROLE_PERMISSIONS = {
    "user": {"content:create", "content:delete_own"},
    "admin": {"content:create", "content:delete_own", "content:delete_any", "users:manage"},
}

# ---------- Berechtigungen ----------
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    error = HTTPException(401, "Nicht authentifiziert", {"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM],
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
