from fastapi import APIRouter, Depends, HTTPException
from fastapi_restful.cbv import cbv
from sqlalchemy.orm import Session

from auth import get_current_user, has_permission, require
from database import get_db
from models import Tierlist, User
from schemas import TierlistCreate, TierlistResponse

router = APIRouter(prefix="/tierlists", tags=["tierlists"])


@cbv(router)
class TierlistRoutes:
    db: Session = Depends(get_db)

    def _get_or_404(self, id: int) -> Tierlist:
        tierlist = self.db.get(Tierlist, id)
        if not tierlist:
            raise HTTPException(404, "Nicht gefunden")
        return tierlist

    @router.get("", response_model=list[TierlistResponse])
    def get_tierlists(self):
        return self.db.query(Tierlist).all()

    @router.get("/{id}", response_model=TierlistResponse)
    def get_tierlist(self, id: int):
        return self._get_or_404(id)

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

    @router.delete("/{id}", status_code=204)
    def delete_tierlist(self, id: int, user: User = Depends(get_current_user)):
        tierlist = self._get_or_404(id)
        if tierlist.UserId != user.UserId and not has_permission(user, "content:delete_any"):
            raise HTTPException(403, "Keine Berechtigung")
        self.db.delete(tierlist)
        self.db.commit()