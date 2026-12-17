from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import Tier, Tierlist, User
from routers.user import has_permission


def get_tierlist_or_404(db: Session, tierlist_id: int) -> Tierlist:
    tierlist = db.get(Tierlist, tierlist_id)
    if not tierlist:
        raise HTTPException(404, "Tierlist nicht gefunden")
    return tierlist


def get_tier_or_404(db: Session, tierlist_id: int, tier_id: int) -> Tier:
    """Tier muss existieren UND zu dieser Tierlist gehören."""
    tier = db.query(Tier).filter(Tier.TierId == tier_id,
                                 Tier.TierlistId == tierlist_id).first()
    if not tier:
        raise HTTPException(404, "Tier nicht gefunden")
    return tier


def require_owner(tierlist: Tierlist, user: User) -> None:
    """Schreibzugriff (POST/PUT): nur der Besitzer der Tierlist."""
    if tierlist.UserId != user.UserId:
        raise HTTPException(403, "Keine Berechtigung: Tierlist gehört einem anderen Benutzer")


def require_owner_or_admin(tierlist: Tierlist, user: User) -> None:
    """Löschen: Besitzer (content:delete_own) oder Admin (content:delete_any)."""
    if has_permission(user, "content:delete_any"):
        return
    if tierlist.UserId == user.UserId and has_permission(user, "content:delete_own"):
        return
    raise HTTPException(403, "Keine Berechtigung")