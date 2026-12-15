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





# ---------- Schemas ----------


# User-Schemas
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


# Tierlist-Schemas

class TierlistCreate(BaseModel):
    Name: str = Field(min_length=1, max_length=200)
    # UserId kommt aus dem Token, nicht vom Client


class TierlistResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    TierlistId: int
    UserId: int
    Name: str
