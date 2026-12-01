import csv
from pathlib import Path

from fastapi import FastAPI

try:
    from api.models import Link, Movie, Rating, Tag
except ImportError:
    from models import Link, Movie, Rating, Tag

DATA_DIR = Path(__file__).resolve().parent / "data"

app = FastAPI()


@app.get("/")
def read_root():
    return {"hello": "world"}


@app.get("/movies")
def get_movies():
    movies = []
    with open(DATA_DIR / "movies.csv", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            movie = Movie(row["movieId"], row["title"], row["genres"])
            movies.append(movie.__dict__)
    return movies


@app.get("/links")
def get_links():
    links = []
    with open(DATA_DIR / "links.csv", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            link = Link(row["movieId"], row["imdbId"], row["tmdbId"])
            links.append(link.__dict__)
    return links


@app.get("/ratings")
def get_ratings():
    ratings = []
    with open(DATA_DIR / "ratings.csv", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            rating = Rating(
                row["userId"],
                row["movieId"],
                row["rating"],
                row["timestamp"],
            )
            ratings.append(rating.__dict__)
    return ratings


@app.get("/tags")
def get_tags():
    tags = []
    with open(DATA_DIR / "tags.csv", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            tag = Tag(
                row["userId"],
                row["movieId"],
                row["tag"],
                row["timestamp"],
            )
            tags.append(tag.__dict__)
    return tags
