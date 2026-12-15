from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session, joinedload, selectinload

from database import get_db
from models import Anime, Genre, GenreAnime, Studio, User
from routers.user import get_current_user, require

router = APIRouter(prefix="/Anime", tags=["Anime"])


# ---------- Schemas ----------
class StudioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    StudioId: int
    Name: str


class GenreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    GenreId: int
    Name: str


class AnimeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    AnimeId: int
    Name: str
    Description: str | None = None
    studio: StudioResponse
    genres: list[GenreResponse] = []


class AnimeCreate(BaseModel):
    Name: str = Field(min_length=1, max_length=150)
    Description: str | None = None
    StudioId: int
    GenreIds: list[int] = Field(default_factory=list)


# ---------- Helpers ----------
def _load_options():
    """Eager-load relations so the response model doesn't trigger lazy loads."""
    return (joinedload(Anime.studio), selectinload(Anime.genres))


# ---------- Endpunkte ----------
@router.get("", response_model=list[AnimeResponse])
def get_all_animes(db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    """Zeigt alle existierenden Animes an (Benutzer/Admin)."""
    return db.query(Anime).options(*_load_options()).order_by(Anime.AnimeId).all()


@router.get("/{anime_id}", response_model=AnimeResponse)
def get_anime(anime_id: int, db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    """Zeigt einen bestimmten Anime an (Benutzer/Admin)."""
    anime = (db.query(Anime).options(*_load_options())
             .filter(Anime.AnimeId == anime_id).first())
    if not anime:
        raise HTTPException(404, "Anime nicht gefunden")
    return anime


@router.post("", status_code=201, response_model=AnimeResponse)
def create_anime(data: AnimeCreate, db: Session = Depends(get_db),
                 _: User = Depends(require("content:create"))):
    """Erstellt einen Anime (Benutzer/Admin)."""
    if not db.get(Studio, data.StudioId):
        raise HTTPException(404, "Studio nicht gefunden")

    genre_ids = set(data.GenreIds)
    if genre_ids:
        found = {g.GenreId for g in db.query(Genre).filter(Genre.GenreId.in_(genre_ids))}
        missing = genre_ids - found
        if missing:
            raise HTTPException(404, f"Genre(s) nicht gefunden: {sorted(missing)}")

    anime = Anime(Name=data.Name, Description=data.Description, StudioId=data.StudioId)
    db.add(anime)
    db.flush()  # AnimeId für die Genre-Verknüpfungen
    db.add_all(GenreAnime(AnimeId=anime.AnimeId, GenreId=gid) for gid in sorted(genre_ids))
    db.commit()

    return (db.query(Anime).options(*_load_options())
            .filter(Anime.AnimeId == anime.AnimeId).one())


@router.delete("/{anime_id}", status_code=204)
def delete_anime(anime_id: int, db: Session = Depends(get_db),
                 _: User = Depends(require("content:delete_any"))):
    """Löscht einen Anime (nur Admin)."""
    anime = db.get(Anime, anime_id)
    if not anime:
        raise HTTPException(404, "Anime nicht gefunden")
    db.delete(anime)  # Kommentare, Ratings, Genre-Links, Tierlist-Items via cascade
    db.commit()
    return Response(status_code=204)