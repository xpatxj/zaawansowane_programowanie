from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

try:
    from api_crud.database import Base, engine, get_db
    from api_crud.models import Link, Movie, Rating, Tag
    from api_crud.schemas import (
        LinkCreate,
        LinkUpdate,
        MovieCreate,
        MovieUpdate,
        RatingCreate,
        RatingUpdate,
        TagCreate,
        TagUpdate,
    )
except ImportError:
    from database import Base, engine, get_db
    from models import Link, Movie, Rating, Tag
    from schemas import (
        LinkCreate,
        LinkUpdate,
        MovieCreate,
        MovieUpdate,
        RatingCreate,
        RatingUpdate,
        TagCreate,
        TagUpdate,
    )

Base.metadata.create_all(bind=engine)

app = FastAPI()


@app.get("/")
def read_root():
    return {"hello": "world"}


# -------------------- MOVIES --------------------


@app.get("/movies")
def get_movies(db: Session = Depends(get_db)):
    movies = db.scalars(select(Movie)).all()
    return [movie.to_dict() for movie in movies]


@app.post("/movies", status_code=status.HTTP_201_CREATED)
def create_movie(payload: MovieCreate, db: Session = Depends(get_db)):
    if payload.movieId is not None:
        existing = db.get(Movie, payload.movieId)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Movie with id {payload.movieId} already exists",
            )
        movie = Movie(
            movieId=payload.movieId,
            title=payload.title,
            genres=payload.genres,
        )
    else:
        movie = Movie(title=payload.title, genres=payload.genres)

    db.add(movie)
    db.commit()
    db.refresh(movie)
    return movie.to_dict()


@app.get("/movies/{movie_id}")
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {movie_id} not found",
        )
    return movie.to_dict()


@app.put("/movies/{movie_id}")
def update_movie(
    movie_id: int,
    payload: MovieUpdate,
    db: Session = Depends(get_db),
):
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {movie_id} not found",
        )
    movie.title = payload.title
    movie.genres = payload.genres
    db.commit()
    db.refresh(movie)
    return movie.to_dict()


@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {movie_id} not found",
        )
    db.delete(movie)
    db.commit()
    return {"detail": "Movie deleted", "movieId": movie_id}


# -------------------- LINKS --------------------


@app.get("/links")
def get_links(db: Session = Depends(get_db)):
    links = db.scalars(select(Link)).all()
    return [link.to_dict() for link in links]


@app.post("/links", status_code=status.HTTP_201_CREATED)
def create_link(payload: LinkCreate, db: Session = Depends(get_db)):
    if db.get(Movie, payload.movieId) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {payload.movieId} not found",
        )
    if db.get(Link, payload.movieId) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Link for movieId {payload.movieId} already exists",
        )
    link = Link(
        movieId=payload.movieId,
        imdbId=payload.imdbId,
        tmdbId=payload.tmdbId,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return link.to_dict()


@app.get("/links/{movie_id}")
def get_link(movie_id: int, db: Session = Depends(get_db)):
    link = db.get(Link, movie_id)
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Link with movieId {movie_id} not found",
        )
    return link.to_dict()


@app.put("/links/{movie_id}")
def update_link(
    movie_id: int,
    payload: LinkUpdate,
    db: Session = Depends(get_db),
):
    link = db.get(Link, movie_id)
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Link with movieId {movie_id} not found",
        )
    link.imdbId = payload.imdbId
    link.tmdbId = payload.tmdbId
    db.commit()
    db.refresh(link)
    return link.to_dict()


@app.delete("/links/{movie_id}")
def delete_link(movie_id: int, db: Session = Depends(get_db)):
    link = db.get(Link, movie_id)
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Link with movieId {movie_id} not found",
        )
    db.delete(link)
    db.commit()
    return {"detail": "Link deleted", "movieId": movie_id}


# -------------------- RATINGS --------------------


@app.get("/ratings")
def get_ratings(db: Session = Depends(get_db)):
    ratings = db.scalars(select(Rating)).all()
    return [rating.to_dict() for rating in ratings]


@app.post("/ratings", status_code=status.HTTP_201_CREATED)
def create_rating(payload: RatingCreate, db: Session = Depends(get_db)):
    if db.get(Movie, payload.movieId) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {payload.movieId} not found",
        )
    rating = Rating(
        userId=payload.userId,
        movieId=payload.movieId,
        rating=payload.rating,
        timestamp=payload.timestamp,
    )
    db.add(rating)
    db.commit()
    db.refresh(rating)
    return rating.to_dict()


@app.get("/ratings/{rating_id}")
def get_rating(rating_id: int, db: Session = Depends(get_db)):
    rating = db.get(Rating, rating_id)
    if rating is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rating with id {rating_id} not found",
        )
    return rating.to_dict()


@app.put("/ratings/{rating_id}")
def update_rating(
    rating_id: int,
    payload: RatingUpdate,
    db: Session = Depends(get_db),
):
    rating = db.get(Rating, rating_id)
    if rating is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rating with id {rating_id} not found",
        )
    if db.get(Movie, payload.movieId) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {payload.movieId} not found",
        )
    rating.userId = payload.userId
    rating.movieId = payload.movieId
    rating.rating = payload.rating
    rating.timestamp = payload.timestamp
    db.commit()
    db.refresh(rating)
    return rating.to_dict()


@app.delete("/ratings/{rating_id}")
def delete_rating(rating_id: int, db: Session = Depends(get_db)):
    rating = db.get(Rating, rating_id)
    if rating is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rating with id {rating_id} not found",
        )
    db.delete(rating)
    db.commit()
    return {"detail": "Rating deleted", "id": rating_id}


# -------------------- TAGS --------------------


@app.get("/tags")
def get_tags(db: Session = Depends(get_db)):
    tags = db.scalars(select(Tag)).all()
    return [tag.to_dict() for tag in tags]


@app.post("/tags", status_code=status.HTTP_201_CREATED)
def create_tag(payload: TagCreate, db: Session = Depends(get_db)):
    if db.get(Movie, payload.movieId) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {payload.movieId} not found",
        )
    tag = Tag(
        userId=payload.userId,
        movieId=payload.movieId,
        tag=payload.tag,
        timestamp=payload.timestamp,
    )
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag.to_dict()


@app.get("/tags/{tag_id}")
def get_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tag with id {tag_id} not found",
        )
    return tag.to_dict()


@app.put("/tags/{tag_id}")
def update_tag(
    tag_id: int,
    payload: TagUpdate,
    db: Session = Depends(get_db),
):
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tag with id {tag_id} not found",
        )
    if db.get(Movie, payload.movieId) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {payload.movieId} not found",
        )
    tag.userId = payload.userId
    tag.movieId = payload.movieId
    tag.tag = payload.tag
    tag.timestamp = payload.timestamp
    db.commit()
    db.refresh(tag)
    return tag.to_dict()


@app.delete("/tags/{tag_id}")
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tag with id {tag_id} not found",
        )
    db.delete(tag)
    db.commit()
    return {"detail": "Tag deleted", "id": tag_id}
