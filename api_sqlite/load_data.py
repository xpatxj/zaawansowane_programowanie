import csv
from pathlib import Path

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

try:
    from api_sqlite.database import Base, SessionLocal, engine
    from api_sqlite.models import Link, Movie, Rating, Tag
except ImportError:
    from database import Base, SessionLocal, engine
    from models import Link, Movie, Rating, Tag

DATA_DIR = Path(__file__).resolve().parent.parent / "api" / "data"


def init_db(target_engine=None) -> None:
    Base.metadata.create_all(bind=target_engine or engine)


def load_csv_to_db(
    db: Session,
    data_dir: Path = DATA_DIR,
    force: bool = False,
) -> dict:
    counts = {}

    if force or db.scalar(select(func.count(Movie.movieId))) == 0:
        if force:
            db.query(Tag).delete()
            db.query(Rating).delete()
            db.query(Link).delete()
            db.query(Movie).delete()
            db.commit()

        with open(data_dir / "movies.csv", newline="", encoding="utf-8") as f:
            rows = [
                {
                    "movieId": int(row["movieId"]),
                    "title": row["title"],
                    "genres": row["genres"],
                }
                for row in csv.DictReader(f)
            ]
        db.execute(insert(Movie), rows)
        counts["movies"] = len(rows)

        with open(data_dir / "links.csv", newline="", encoding="utf-8") as f:
            rows = [
                {
                    "movieId": int(row["movieId"]),
                    "imdbId": row["imdbId"],
                    "tmdbId": int(row["tmdbId"]) if row["tmdbId"] else None,
                }
                for row in csv.DictReader(f)
            ]
        db.execute(insert(Link), rows)
        counts["links"] = len(rows)

        with open(data_dir / "ratings.csv", newline="", encoding="utf-8") as f:
            rows = [
                {
                    "userId": int(row["userId"]),
                    "movieId": int(row["movieId"]),
                    "rating": float(row["rating"]),
                    "timestamp": int(row["timestamp"]),
                }
                for row in csv.DictReader(f)
            ]
        db.execute(insert(Rating), rows)
        counts["ratings"] = len(rows)

        with open(data_dir / "tags.csv", newline="", encoding="utf-8") as f:
            rows = [
                {
                    "userId": int(row["userId"]),
                    "movieId": int(row["movieId"]),
                    "tag": row["tag"],
                    "timestamp": int(row["timestamp"]),
                }
                for row in csv.DictReader(f)
            ]
        db.execute(insert(Tag), rows)
        counts["tags"] = len(rows)

        db.commit()
    else:
        counts["movies"] = db.scalar(select(func.count(Movie.movieId)))
        counts["links"] = db.scalar(select(func.count(Link.movieId)))
        counts["ratings"] = db.scalar(select(func.count(Rating.id)))
        counts["tags"] = db.scalar(select(func.count(Tag.id)))

    return counts


def main() -> None:
    init_db()
    with SessionLocal() as db:
        counts = load_csv_to_db(db)
    print(f"Załadowano dane do bazy SQLite: {counts}")


if __name__ == "__main__":
    main()
