from fastapi import Depends, FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session

try:
    from api_sqlite.database import Base, engine, get_db
    from api_sqlite.models import Link, Movie, Rating, Tag
except ImportError:
    from database import Base, engine, get_db
    from models import Link, Movie, Rating, Tag

Base.metadata.create_all(bind=engine)

app = FastAPI()


@app.get("/")
def read_root():
    return {"hello": "world"}


@app.get("/movies")
def get_movies(db: Session = Depends(get_db)):
    movies = db.scalars(select(Movie)).all()
    return [movie.to_dict() for movie in movies]


@app.get("/links")
def get_links(db: Session = Depends(get_db)):
    links = db.scalars(select(Link)).all()
    return [link.to_dict() for link in links]


@app.get("/ratings")
def get_ratings(db: Session = Depends(get_db)):
    ratings = db.scalars(select(Rating)).all()
    return [rating.to_dict() for rating in ratings]


@app.get("/tags")
def get_tags(db: Session = Depends(get_db)):
    tags = db.scalars(select(Tag)).all()
    return [tag.to_dict() for tag in tags]
