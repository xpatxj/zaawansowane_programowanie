from typing import Optional

from pydantic import BaseModel


class MovieCreate(BaseModel):
    movieId: Optional[int] = None
    title: str
    genres: str


class MovieUpdate(BaseModel):
    title: str
    genres: str


class LinkCreate(BaseModel):
    movieId: int
    imdbId: str
    tmdbId: Optional[int] = None


class LinkUpdate(BaseModel):
    imdbId: str
    tmdbId: Optional[int] = None


class RatingCreate(BaseModel):
    userId: int
    movieId: int
    rating: float
    timestamp: int


class RatingUpdate(BaseModel):
    userId: int
    movieId: int
    rating: float
    timestamp: int


class TagCreate(BaseModel):
    userId: int
    movieId: int
    tag: str
    timestamp: int


class TagUpdate(BaseModel):
    userId: int
    movieId: int
    tag: str
    timestamp: int
