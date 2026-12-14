from datetime import date, datetime, timezone
from enum import StrEnum

from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, ForeignKey,
    UniqueConstraint, CheckConstraint,
)
from sqlalchemy.orm import relationship

from database import Base



class User(Base):
    __tablename__ = "User"

    UserId = Column(Integer, primary_key=True, index=True)
    Username = Column(String(50), nullable=False, unique=True)
    HashedPassword = Column(String(255), nullable=False)
    Role = Column(String(20), nullable=False, default="user", server_default="user")
    Picture = Column(String(200))


    anime_comments = relationship("AniComment", back_populates="user", cascade="all, delete-orphan")
    ratings = relationship("UserRating", back_populates="user", cascade="all, delete-orphan")
    tierlists = relationship("Tierlist", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("ApiKey", back_populates="user", cascade="all, delete-orphan")
    tierlist_comments = relationship("TierlistComment", back_populates="user", cascade="all, delete-orphan")


class Studio(Base):
    __tablename__ = "Studio"

    StudioId = Column(Integer, primary_key=True, index=True)
    Name = Column(String(100), nullable=False)

    animes = relationship("Anime", back_populates="studio")


class Genre(Base):
    __tablename__ = "Genre"

    GenreId = Column(Integer, primary_key=True, index=True)
    Name = Column(String(200), nullable=False)

    anime_links = relationship("GenreAnime", back_populates="genre", cascade="all, delete-orphan")


class Anime(Base):
    __tablename__ = "Anime"

    AnimeId = Column(Integer, primary_key=True, index=True)
    Name = Column(String(150), nullable=False)
    Description = Column(Text)
    StudioId = Column(Integer, ForeignKey("Studio.StudioId", ondelete="RESTRICT"), nullable=False)

    studio = relationship("Studio", back_populates="animes")
    genre_links = relationship("GenreAnime", back_populates="anime", cascade="all, delete-orphan")
    # Read-only shortcut: anime.genres -> list[Genre]. To add/remove genres, use GenreAnime.
    genres = relationship("Genre", secondary="GenreAnime", viewonly=True)
    comments = relationship("AniComment", back_populates="anime", cascade="all, delete-orphan")
    ratings = relationship("UserRating", back_populates="anime", cascade="all, delete-orphan")
    tierlist_items = relationship("TierlistItem", back_populates="anime", cascade="all, delete-orphan")


class GenreAnime(Base):
    __tablename__ = "GenreAnime"
    __table_args__ = (UniqueConstraint("AnimeId", "GenreId", name="uq_genreanime_anime_genre"),)

    GenreAnimeId = Column(Integer, primary_key=True, index=True)
    AnimeId = Column(Integer, ForeignKey("Anime.AnimeId", ondelete="CASCADE"), nullable=False)
    GenreId = Column(Integer, ForeignKey("Genre.GenreId", ondelete="CASCADE"), nullable=False)

    anime = relationship("Anime", back_populates="genre_links")
    genre = relationship("Genre", back_populates="anime_links")


class AniComment(Base):
    __tablename__ = "AniComment"

    AniCommentId = Column(Integer, primary_key=True, index=True)
    Comment = Column(Text, nullable=False)
    AnimeId = Column(Integer, ForeignKey("Anime.AnimeId", ondelete="CASCADE"), nullable=False)
    UserId = Column(Integer, ForeignKey("User.UserId", ondelete="CASCADE"), nullable=False)

    anime = relationship("Anime", back_populates="comments")
    user = relationship("User", back_populates="anime_comments")


class UserRating(Base):
    __tablename__ = "UserRating"
    __table_args__ = (
        UniqueConstraint("UserId", "AnimeId", name="uq_userrating_user_anime"),
        CheckConstraint("Rating BETWEEN 1 AND 10", name="ck_userrating_range"),
    )

    UserRatingId = Column(Integer, primary_key=True, index=True)
    UserId = Column(Integer, ForeignKey("User.UserId", ondelete="CASCADE"), nullable=False)
    AnimeId = Column(Integer, ForeignKey("Anime.AnimeId", ondelete="CASCADE"), nullable=False)
    Rating = Column(Integer, nullable=False)

    user = relationship("User", back_populates="ratings")
    anime = relationship("Anime", back_populates="ratings")


class Tierlist(Base):
    __tablename__ = "Tierlist"

    TierlistId = Column(Integer, primary_key=True, index=True)
    UserId = Column(Integer, ForeignKey("User.UserId", ondelete="CASCADE"), nullable=False)
    Name = Column(String(200), nullable=False)

    user = relationship("User", back_populates="tierlists")
    tiers = relationship("Tier", back_populates="tierlist", cascade="all, delete-orphan")
    items = relationship("TierlistItem", back_populates="tierlist", cascade="all, delete-orphan")
    comments = relationship("TierlistComment", back_populates="tierlist", cascade="all, delete-orphan")


class Tier(Base):
    __tablename__ = "Tier"

    TierId = Column(Integer, primary_key=True, index=True)
    TierlistId = Column(Integer, ForeignKey("Tierlist.TierlistId", ondelete="CASCADE"), nullable=False)
    Name = Column(String(100), nullable=False)
    Color = Column(String(30))

    tierlist = relationship("Tierlist", back_populates="tiers")
    items = relationship("TierlistItem", back_populates="tier", cascade="all, delete-orphan")


class TierlistItem(Base):
    __tablename__ = "TierlistItem"
    __table_args__ = (UniqueConstraint("TierlistId", "AnimeId", name="uq_tierlistitem_list_anime"),)

    TierlistItemId = Column(Integer, primary_key=True, index=True)
    AnimeId = Column(Integer, ForeignKey("Anime.AnimeId", ondelete="CASCADE"), nullable=False)
    TierId = Column(Integer, ForeignKey("Tier.TierId", ondelete="CASCADE"), nullable=False)
    TierlistId = Column(Integer, ForeignKey("Tierlist.TierlistId", ondelete="CASCADE"), nullable=False)
    CreateDate = Column(Date, default=date.today, nullable=False)

    anime = relationship("Anime", back_populates="tierlist_items")
    tier = relationship("Tier", back_populates="items")
    tierlist = relationship("Tierlist", back_populates="items")


class TierlistComment(Base):
    __tablename__ = "TierlistComment"

    TierlistCommentId = Column(Integer, primary_key=True, index=True)
    # Not in the ER diagram, but a comment table needs the comment text.
    Comment = Column(Text, nullable=False)
    UserId = Column(Integer, ForeignKey("User.UserId", ondelete="CASCADE"), nullable=False)
    TierlistId = Column(Integer, ForeignKey("Tierlist.TierlistId", ondelete="CASCADE"), nullable=False)

    user = relationship("User", back_populates="tierlist_comments")
    tierlist = relationship("Tierlist", back_populates="comments")


class ApiKey(Base):
    __tablename__ = "ApiKey"

    ApiKeyId = Column(Integer, primary_key=True, index=True)
    UserId = Column(Integer, ForeignKey("User.UserId", ondelete="CASCADE"), nullable=False)
    Name = Column(String(100), nullable=False)
    # First characters of the key, only so the owner can recognise it in a list.
    Prefix = Column(String(12), nullable=False)
    # HMAC-SHA256 of the key. The plain key is never stored.
    KeyHash = Column(String(64), nullable=False, unique=True, index=True)
    CreatedAt = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="api_keys")
