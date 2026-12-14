from sqlalchemy import Column, Integer, String, Date, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from database import Base

class User(Base):
    __tablename__ = "User"
    UserId = Column(Integer, primary_key=True, index=True)
    isbn = Column(Integer, index=True)
    title = Column(String, index=True)
    author = Column(String, index=True)
    publisher = Column(String, index=True)
    publishedYear = Column(Integer)
    isAvailable = Column(Boolean)


class Anime(Base):
    __tablename__ = "Anime"

    AnimeId = Column(Integer, primary_key=True, index=True)


class Tierlist(Base):
    __tablename__ = "Tierlist"
    TierlistId = Column(Integer, primary_key=True, index=True)


class TierlistItem(Base):
    __tablename__ = "TierlistItem"

class TierlistComment(Base):
    __tablename__ = "TierlistComment"





