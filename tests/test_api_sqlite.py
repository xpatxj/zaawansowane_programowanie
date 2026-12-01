import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from api_sqlite.database import Base, DATABASE_PATH, engine, get_db
from api_sqlite.load_data import load_csv_to_db
from api_sqlite.main import app
from api_sqlite.models import Link, Movie, Rating, Tag


@pytest.fixture
def isolated_client(tmp_path):
    db_file = tmp_path / "test_movies.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )
    Base.metadata.create_all(bind=test_engine)

    with TestingSessionLocal() as db:
        db.add(Movie(movieId=1, title="Toy Story (1995)", genres="Adventure|Comedy"))
        db.add(Movie(movieId=2, title="Jumanji (1995)", genres="Adventure|Fantasy"))
        db.add(Link(movieId=1, imdbId="0114709", tmdbId=862))
        db.add(Link(movieId=2, imdbId="0113497", tmdbId=None))
        db.add(Rating(userId=1, movieId=1, rating=4.0, timestamp=964982703))
        db.add(Tag(userId=2, movieId=1, tag="funny", timestamp=1445714994))
        db.commit()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_read_root(isolated_client):
    response = isolated_client.get("/")
    assert response.status_code == 200
    assert response.json() == {"hello": "world"}


def test_isolated_endpoints(isolated_client):
    movies_resp = isolated_client.get("/movies")
    assert movies_resp.status_code == 200
    assert movies_resp.json() == [
        {"movieId": 1, "title": "Toy Story (1995)", "genres": "Adventure|Comedy"},
        {"movieId": 2, "title": "Jumanji (1995)", "genres": "Adventure|Fantasy"},
    ]

    links_resp = isolated_client.get("/links")
    assert links_resp.status_code == 200
    assert links_resp.json() == [
        {"movieId": 1, "imdbId": "0114709", "tmdbId": 862},
        {"movieId": 2, "imdbId": "0113497", "tmdbId": None},
    ]

    ratings_resp = isolated_client.get("/ratings")
    assert ratings_resp.status_code == 200
    assert ratings_resp.json() == [
        {"userId": 1, "movieId": 1, "rating": 4.0, "timestamp": 964982703},
    ]

    tags_resp = isolated_client.get("/tags")
    assert tags_resp.status_code == 200
    assert tags_resp.json() == [
        {"userId": 2, "movieId": 1, "tag": "funny", "timestamp": 1445714994},
    ]


def test_load_csv_to_temp_db(tmp_path):
    csv_dir = tmp_path / "data"
    csv_dir.mkdir()
    (csv_dir / "movies.csv").write_text(
        "movieId,title,genres\n1,Test Movie,Drama\n",
        encoding="utf-8",
    )
    (csv_dir / "links.csv").write_text(
        "movieId,imdbId,tmdbId\n1,0000001,\n",
        encoding="utf-8",
    )
    (csv_dir / "ratings.csv").write_text(
        "userId,movieId,rating,timestamp\n10,1,5.0,123456\n",
        encoding="utf-8",
    )
    (csv_dir / "tags.csv").write_text(
        "userId,movieId,tag,timestamp\n10,1,classic,123457\n",
        encoding="utf-8",
    )

    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'loader.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    TestSession = sessionmaker(bind=test_engine)

    with TestSession() as db:
        counts = load_csv_to_db(db, data_dir=csv_dir)
        assert counts == {"movies": 1, "links": 1, "ratings": 1, "tags": 1}

    test_engine.dispose()


def test_sqlite_schema_tables_exist():
    assert DATABASE_PATH.exists()
    tables = set(inspect(engine).get_table_names())
    assert {"movies", "links", "ratings", "tags"}.issubset(tables)


def test_sqlite_endpoints_full_dataset():
    with TestClient(app) as client:
        movies = client.get("/movies").json()
        assert len(movies) == 9742
        assert movies[0] == {
            "movieId": 1,
            "title": "Toy Story (1995)",
            "genres": "Adventure|Animation|Children|Comedy|Fantasy",
        }

        links = client.get("/links").json()
        assert len(links) == 9742
        assert links[0] == {
            "movieId": 1,
            "imdbId": "0114709",
            "tmdbId": 862,
        }

        ratings = client.get("/ratings").json()
        assert len(ratings) == 100836
        assert ratings[0] == {
            "userId": 1,
            "movieId": 1,
            "rating": 4.0,
            "timestamp": 964982703,
        }

        tags = client.get("/tags").json()
        assert len(tags) == 3683
        assert tags[0] == {
            "userId": 2,
            "movieId": 60756,
            "tag": "funny",
            "timestamp": 1445714994,
        }
