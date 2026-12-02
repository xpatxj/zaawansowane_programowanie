from typing import List, Optional

from sqlalchemy import Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

try:
    from api_crud.database import Base
except ImportError:
    from database import Base


class Movie(Base):
    __tablename__ = "movies"

    movieId: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    genres: Mapped[str] = mapped_column(String, nullable=False)

    link: Mapped[Optional["Link"]] = relationship(
        back_populates="movie",
        uselist=False,
        cascade="all, delete-orphan",
    )
    ratings: Mapped[List["Rating"]] = relationship(
        back_populates="movie",
        cascade="all, delete-orphan",
    )
    tags: Mapped[List["Tag"]] = relationship(
        back_populates="movie",
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        return {
            "movieId": self.movieId,
            "title": self.title,
            "genres": self.genres,
        }


class Link(Base):
    __tablename__ = "links"

    movieId: Mapped[int] = mapped_column(
        ForeignKey("movies.movieId"),
        primary_key=True,
    )
    imdbId: Mapped[str] = mapped_column(String, nullable=False)
    tmdbId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    movie: Mapped["Movie"] = relationship(back_populates="link")

    def to_dict(self) -> dict:
        return {
            "movieId": self.movieId,
            "imdbId": self.imdbId,
            "tmdbId": self.tmdbId,
        }


class Rating(Base):
    __tablename__ = "ratings"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    userId: Mapped[int] = mapped_column(Integer, nullable=False)
    movieId: Mapped[int] = mapped_column(
        ForeignKey("movies.movieId"),
        nullable=False,
    )
    rating: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[int] = mapped_column(Integer, nullable=False)

    movie: Mapped["Movie"] = relationship(back_populates="ratings")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self.userId,
            "movieId": self.movieId,
            "rating": self.rating,
            "timestamp": self.timestamp,
        }


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    userId: Mapped[int] = mapped_column(Integer, nullable=False)
    movieId: Mapped[int] = mapped_column(
        ForeignKey("movies.movieId"),
        nullable=False,
    )
    tag: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[int] = mapped_column(Integer, nullable=False)

    movie: Mapped["Movie"] = relationship(back_populates="tags")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self.userId,
            "movieId": self.movieId,
            "tag": self.tag,
            "timestamp": self.timestamp,
        }
