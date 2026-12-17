from fastapi import APIRouter, HTTPException
from fastapi.params import Depends
from pydantic import BaseModel, field_validator, Field, ConfigDict
from fastapi_restful.cbv import cbv
from sqlalchemy.orm import Session
from database import get_db
from schemas import TierlistCreate,TierlistResponse
from auth import require,get_current_user
from models import User

from routers.base import BaseAPI


router = APIRouter(prefix="/tierlists",tags=["tierlists"])



@cbv(router)
class Tierlist(BaseAPI):
    db: Session = Depends(get_db())

    @router.get("")
    def get_tierlists(self):
        tierlist = self.db.query(Tierlist).all()
        return tierlist

    @router.get("/{id}")
    def get_tierlist(self, id: int):
        tierlist = self.db.query(Tierlist).get(id)
        return tierlist

    @router.post("", status_code=201, response_model=TierlistResponse)
    def create_tierlist(self, data: TierlistCreate,
                        user: User = Depends(require("content:create"))):
        tierlist = Tierlist(Name=data.Name, UserId=user.UserId)
        self.db.add(tierlist)
        self.db.commit()
        self.db.refresh(tierlist)
        return tierlist

    @router.patch("/{id}", response_model=TierlistResponse)
    def edit_tierlist(self, id: int, data: TierlistCreate,
                      user: User = Depends(get_current_user)):
        tierlist = self._get_or_404(id)
        if tierlist.UserId != user.UserId:
            raise HTTPException(403, "Keine Berechtigung")
        tierlist.Name = data.Name
        self.db.commit()
        self.db.refresh(tierlist)
        return tierlist




