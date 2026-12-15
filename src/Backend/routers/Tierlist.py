from fastapi import APIRouter, HTTPException
from fastapi.params import Depends
from pydantic import BaseModel, field_validator, Field, ConfigDict
from fastapi_restful.cbv import cbv
from sqlalchemy.orm import Session
from database import get_db
from schemas import TierlistCreate,TierlistResponse

from routers.base import BaseAPI


router = APIRouter(prefix="/tierlists",tags=["tierlists"])



@cbv(router)
class Tierlist(BaseModel):
    db: Session = Depends(get_db())

    @router.get("")
    def get_tierlists(self):
        tierlist = self.db.query(Tierlist).all()
        return tierlist

    @router.get("/{id}")
    def get_tierlist(self, id: int):
        tierlist = self.db.query(Tierlist).get(id)
        return tierlist
