from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import Anime, TierlistItem, User
from routers.tierlist_utils import (
    get_tier_or_404, get_tierlist_or_404, require_owner, require_owner_or_admin,
)
from routers.user import get_current_user

router = APIRouter(prefix="/Tierlist", tags=["Tierlistitem"])


# ---------- Schemas ----------
class AnimeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    AnimeId: int
    Name: str


class TierlistItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    TierlistItemId: int
    TierlistId: int
    TierId: int
    AnimeId: int
    CreateDate: date
    anime: AnimeSummary


class TierlistItemCreate(BaseModel):
    AnimeId: int
    TierId: int


class TierlistItemUpdate(BaseModel):
    TierId: int
    AnimeId: int | None = None  # None = Anime bleibt unverändert


# ---------- Helpers ----------
def _get_item_or_404(db: Session, tierlist_id: int, item_id: int) -> TierlistItem:
    item = (db.query(TierlistItem).options(joinedload(TierlistItem.anime))
            .filter(TierlistItem.TierlistItemId == item_id,
                    TierlistItem.TierlistId == tierlist_id).first())
    if not item:
        raise HTTPException(404, "Tierlistitem nicht gefunden")
    return item


def _ensure_anime_free(db: Session, tierlist_id: int, anime_id: int,
                       ignore_item_id: int | None = None) -> None:
    """Ein Anime darf pro Tierlist nur einmal vorkommen."""
    if not db.get(Anime, anime_id):
        raise HTTPException(404, "Anime nicht gefunden")
    q = db.query(TierlistItem).filter(TierlistItem.TierlistId == tierlist_id,
                                      TierlistItem.AnimeId == anime_id)
    if ignore_item_id is not None:
        q = q.filter(TierlistItem.TierlistItemId != ignore_item_id)
    if q.first():
        raise HTTPException(409, "Anime ist bereits in dieser Tierlist")


# ---------- Endpunkte ----------
@router.get("/{tierlist_id}/Tierlistitem", response_model=list[TierlistItemResponse])
def get_items(tierlist_id: int, db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    """Zeigt alle Items einer Tierlist an (Benutzer/Admin)."""
    get_tierlist_or_404(db, tierlist_id)
    return (db.query(TierlistItem).options(joinedload(TierlistItem.anime))
            .filter(TierlistItem.TierlistId == tierlist_id)
            .order_by(TierlistItem.TierId, TierlistItem.TierlistItemId).all())


@router.post("/{tierlist_id}/Tierlistitem", status_code=201,
             response_model=TierlistItemResponse)
def create_item(tierlist_id: int, data: TierlistItemCreate,
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Erzeugt ein Tierlistitem (nur Besitzer der Tierlist)."""
    tierlist = get_tierlist_or_404(db, tierlist_id)
    require_owner(tierlist, user)
    get_tier_or_404(db, tierlist_id, data.TierId)
    _ensure_anime_free(db, tierlist_id, data.AnimeId)

    item = TierlistItem(TierlistId=tierlist_id, TierId=data.TierId, AnimeId=data.AnimeId)
    db.add(item)
    db.commit()
    return _get_item_or_404(db, tierlist_id, item.TierlistItemId)


@router.put("/{tierlist_id}/Tierlistitem/{item_id}", response_model=TierlistItemResponse)
def update_item(tierlist_id: int, item_id: int, data: TierlistItemUpdate,
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Bearbeitet ein Tierlistitem, z. B. in ein anderes Tier verschieben (nur Besitzer)."""
    tierlist = get_tierlist_or_404(db, tierlist_id)
    require_owner(tierlist, user)
    item = _get_item_or_404(db, tierlist_id, item_id)
    get_tier_or_404(db, tierlist_id, data.TierId)

    if data.AnimeId is not None and data.AnimeId != item.AnimeId:
        _ensure_anime_free(db, tierlist_id, data.AnimeId, ignore_item_id=item_id)
        item.AnimeId = data.AnimeId
    item.TierId = data.TierId
    db.commit()
    db.expire(item)  # anime-Relation nach AnimeId-Änderung neu laden
    return _get_item_or_404(db, tierlist_id, item_id)


@router.delete("/{tierlist_id}/Tierlistitem/{item_id}", status_code=204)
def delete_item(tierlist_id: int, item_id: int, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    """Löscht ein Tierlistitem (Besitzer/Admin)."""
    tierlist = get_tierlist_or_404(db, tierlist_id)
    require_owner_or_admin(tierlist, user)
    item = _get_item_or_404(db, tierlist_id, item_id)
    db.delete(item)
    db.commit()
    return Response(status_code=204)