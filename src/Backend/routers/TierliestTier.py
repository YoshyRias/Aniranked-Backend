from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from database import get_db
from models import Tier, User

from routers.user import get_current_user

router = APIRouter(prefix="/Tierlist", tags=["Tier"])


# ---------- Schemas ----------
class TierBody(BaseModel):
    Name: str = Field(min_length=1, max_length=100)
    Color: str | None = Field(default=None, max_length=30)


class TierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    TierId: int
    TierlistId: int
    Name: str
    Color: str | None = None


# ---------- Endpunkte ----------
@router.get("/{tierlist_id}/Tier", response_model=list[TierResponse])
def get_tiers(tierlist_id: int, db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    """Zeigt alle Tiers einer Tierlist an (Benutzer/Admin)."""
    get_tierlist_or_404(db, tierlist_id)
    return db.query(Tier).filter(Tier.TierlistId == tierlist_id).order_by(Tier.TierId).all()


@router.post("/{tierlist_id}/Tier", status_code=201, response_model=TierResponse)
def create_tier(tierlist_id: int, data: TierBody, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    """Erstellt ein Tier für eine Tierlist (nur Besitzer)."""
    tierlist = get_tierlist_or_404(db, tierlist_id)
    require_owner(tierlist, user)
    tier = Tier(TierlistId=tierlist_id, Name=data.Name, Color=data.Color)
    db.add(tier)
    db.commit()
    db.refresh(tier)
    return tier


@router.put("/{tierlist_id}/Tier/{tier_id}", response_model=TierResponse)
def update_tier(tierlist_id: int, tier_id: int, data: TierBody,
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Bearbeitet ein Tier einer Tierlist (nur Besitzer)."""
    tierlist = get_tierlist_or_404(db, tierlist_id)
    require_owner(tierlist, user)
    tier = get_tier_or_404(db, tierlist_id, tier_id)
    tier.Name = data.Name
    tier.Color = data.Color
    db.commit()
    db.refresh(tier)
    return tier


@router.delete("/{tierlist_id}/Tier/{tier_id}", status_code=204)
def delete_tier(tierlist_id: int, tier_id: int, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    """Löscht ein Tier einer Tierlist (Besitzer/Admin)."""
    tierlist = get_tierlist_or_404(db, tierlist_id)
    require_owner_or_admin(tierlist, user)
    tier = get_tier_or_404(db, tierlist_id, tier_id)
    db.delete(tier)  # Items in diesem Tier werden per cascade mitgelöscht
    db.commit()
    return Response(status_code=204)