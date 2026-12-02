import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from api_crud.database import Base, get_db
from api_crud.main import app
from api_crud.models import Link, Movie, Rating, Tag


# -------------------- DATABASE & CLIENT FIXTURES --------------------


@pytest.fixture
def db_session_factory(tmp_path):
    db_file = tmp_path / "test_crud.db"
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
    yield TestingSessionLocal
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture
def db_session(db_session_factory):
    session = db_session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session_factory):
    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# -------------------- DATA FIXTURES --------------------


@pytest.fixture
def movies_fixture(db_session):
    movies = [
        Movie(movieId=1, title="Toy Story (1995)", genres="Adventure|Comedy"),
        Movie(movieId=2, title="Jumanji (1995)", genres="Adventure|Fantasy"),
        Movie(movieId=3, title="Heat (1995)", genres="Action|Crime|Thriller"),
    ]
    db_session.add_all(movies)
    db_session.commit()
    return movies


@pytest.fixture
def links_fixture(db_session, movies_fixture):
    links = [
        Link(movieId=1, imdbId="0114709", tmdbId=862),
        Link(movieId=2, imdbId="0113497", tmdbId=8844),
    ]
    db_session.add_all(links)
    db_session.commit()
    return links


@pytest.fixture
def ratings_fixture(db_session, movies_fixture):
    ratings = [
        Rating(userId=1, movieId=1, rating=4.5, timestamp=1000001),
        Rating(userId=2, movieId=1, rating=3.5, timestamp=1000002),
        Rating(userId=1, movieId=2, rating=5.0, timestamp=1000003),
    ]
    db_session.add_all(ratings)
    db_session.commit()
    for item in ratings:
        db_session.refresh(item)
    return ratings


@pytest.fixture
def tags_fixture(db_session, movies_fixture):
    tags = [
        Tag(userId=1, movieId=1, tag="funny", timestamp=2000001),
        Tag(userId=2, movieId=2, tag="adventure", timestamp=2000002),
    ]
    db_session.add_all(tags)
    db_session.commit()
    for item in tags:
        db_session.refresh(item)
    return tags


# -------------------- ROOT --------------------


def test_read_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"hello": "world"}


# -------------------- MOVIES CRUD TESTS --------------------


def test_get_movies_list(client, movies_fixture):
    response = client.get("/movies")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == len(movies_fixture)
    assert data[0]["movieId"] == 1
    assert data[0]["title"] == "Toy Story (1995)"
    assert data[2]["title"] == "Heat (1995)"


def test_get_movie_by_id(client, movies_fixture):
    response = client.get("/movies/2")
    assert response.status_code == 200
    body = response.json()
    assert body["movieId"] == 2
    assert body["title"] == "Jumanji (1995)"
    assert body["genres"] == "Adventure|Fantasy"


def test_get_movie_not_found(client, movies_fixture):
    response = client.get("/movies/9999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_create_movie(client, db_session, movies_fixture):
    payload = {
        "movieId": 10,
        "title": "Inception (2010)",
        "genres": "Action|Sci-Fi",
    }
    response = client.post("/movies", json=payload)
    assert response.status_code == 201
    created = response.json()
    assert created == payload

    db_session.expire_all()
    in_db = db_session.get(Movie, 10)
    assert in_db is not None
    assert in_db.title == "Inception (2010)"
    assert in_db.genres == "Action|Sci-Fi"

    conflict = client.post("/movies", json=payload)
    assert conflict.status_code == 409


def test_update_movie(client, db_session, movies_fixture):
    payload = {
        "title": "Toy Story Remastered",
        "genres": "Animation|Family",
    }
    response = client.put("/movies/1", json=payload)
    assert response.status_code == 200
    updated = response.json()
    assert updated["movieId"] == 1
    assert updated["title"] == "Toy Story Remastered"
    assert updated["genres"] == "Animation|Family"

    db_session.expire_all()
    in_db = db_session.get(Movie, 1)
    assert in_db.title == "Toy Story Remastered"
    assert in_db.genres == "Animation|Family"

    missing = client.put("/movies/9999", json=payload)
    assert missing.status_code == 404


def test_delete_movie(client, db_session, movies_fixture):
    response = client.delete("/movies/3")
    assert response.status_code == 200
    assert response.json()["movieId"] == 3

    db_session.expire_all()
    assert db_session.get(Movie, 3) is None
    assert client.get("/movies/3").status_code == 404
    assert len(db_session.scalars(select(Movie)).all()) == 2

    missing = client.delete("/movies/9999")
    assert missing.status_code == 404


# -------------------- LINKS CRUD TESTS --------------------


def test_get_links_list(client, links_fixture):
    response = client.get("/links")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == len(links_fixture)
    assert data[0] == {"movieId": 1, "imdbId": "0114709", "tmdbId": 862}
    assert data[1] == {"movieId": 2, "imdbId": "0113497", "tmdbId": 8844}


def test_get_link_by_id(client, links_fixture):
    response = client.get("/links/1")
    assert response.status_code == 200
    body = response.json()
    assert body["movieId"] == 1
    assert body["imdbId"] == "0114709"
    assert body["tmdbId"] == 862


def test_get_link_not_found(client, links_fixture):
    response = client.get("/links/9999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_create_link(client, db_session, links_fixture):
    payload = {"movieId": 3, "imdbId": "0113277", "tmdbId": 949}
    response = client.post("/links", json=payload)
    assert response.status_code == 201
    assert response.json() == payload

    db_session.expire_all()
    in_db = db_session.get(Link, 3)
    assert in_db is not None
    assert in_db.imdbId == "0113277"
    assert in_db.tmdbId == 949

    conflict = client.post("/links", json=payload)
    assert conflict.status_code == 409

    bad_movie = client.post(
        "/links",
        json={"movieId": 9999, "imdbId": "0000000", "tmdbId": None},
    )
    assert bad_movie.status_code == 404


def test_update_link(client, db_session, links_fixture):
    payload = {"imdbId": "9999999", "tmdbId": 12345}
    response = client.put("/links/1", json=payload)
    assert response.status_code == 200
    updated = response.json()
    assert updated == {"movieId": 1, "imdbId": "9999999", "tmdbId": 12345}

    db_session.expire_all()
    in_db = db_session.get(Link, 1)
    assert in_db.imdbId == "9999999"
    assert in_db.tmdbId == 12345

    missing = client.put("/links/9999", json=payload)
    assert missing.status_code == 404


def test_delete_link(client, db_session, links_fixture):
    response = client.delete("/links/2")
    assert response.status_code == 200
    assert response.json()["movieId"] == 2

    db_session.expire_all()
    assert db_session.get(Link, 2) is None
    assert client.get("/links/2").status_code == 404
    assert len(db_session.scalars(select(Link)).all()) == 1

    missing = client.delete("/links/9999")
    assert missing.status_code == 404


# -------------------- RATINGS CRUD TESTS --------------------


def test_get_ratings_list(client, ratings_fixture):
    response = client.get("/ratings")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == len(ratings_fixture)
    assert data[0]["rating"] == 4.5
    assert data[2]["movieId"] == 2


def test_get_rating_by_id(client, ratings_fixture):
    rating_id = ratings_fixture[0].id
    response = client.get(f"/ratings/{rating_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == rating_id
    assert body["userId"] == 1
    assert body["movieId"] == 1
    assert body["rating"] == 4.5


def test_get_rating_not_found(client, ratings_fixture):
    response = client.get("/ratings/9999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_create_rating(client, db_session, ratings_fixture):
    payload = {
        "userId": 42,
        "movieId": 3,
        "rating": 4.0,
        "timestamp": 1700000000,
    }
    response = client.post("/ratings", json=payload)
    assert response.status_code == 201
    created = response.json()
    assert created["userId"] == 42
    assert created["movieId"] == 3
    assert created["rating"] == 4.0
    assert "id" in created

    db_session.expire_all()
    in_db = db_session.get(Rating, created["id"])
    assert in_db is not None
    assert in_db.rating == 4.0
    assert in_db.userId == 42

    bad_movie = client.post(
        "/ratings",
        json={"userId": 1, "movieId": 9999, "rating": 3.0, "timestamp": 1},
    )
    assert bad_movie.status_code == 404


def test_update_rating(client, db_session, ratings_fixture):
    rating_id = ratings_fixture[0].id
    payload = {
        "userId": 1,
        "movieId": 2,
        "rating": 2.5,
        "timestamp": 1800000000,
    }
    response = client.put(f"/ratings/{rating_id}", json=payload)
    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == rating_id
    assert updated["movieId"] == 2
    assert updated["rating"] == 2.5

    db_session.expire_all()
    in_db = db_session.get(Rating, rating_id)
    assert in_db.movieId == 2
    assert in_db.rating == 2.5

    missing = client.put("/ratings/9999", json=payload)
    assert missing.status_code == 404


def test_delete_rating(client, db_session, ratings_fixture):
    rating_id = ratings_fixture[1].id
    response = client.delete(f"/ratings/{rating_id}")
    assert response.status_code == 200
    assert response.json()["id"] == rating_id

    db_session.expire_all()
    assert db_session.get(Rating, rating_id) is None
    assert client.get(f"/ratings/{rating_id}").status_code == 404
    assert len(db_session.scalars(select(Rating)).all()) == 2

    missing = client.delete("/ratings/9999")
    assert missing.status_code == 404


# -------------------- TAGS CRUD TESTS --------------------


def test_get_tags_list(client, tags_fixture):
    response = client.get("/tags")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == len(tags_fixture)
    assert data[0]["tag"] == "funny"
    assert data[1]["tag"] == "adventure"


def test_get_tag_by_id(client, tags_fixture):
    tag_id = tags_fixture[0].id
    response = client.get(f"/tags/{tag_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == tag_id
    assert body["userId"] == 1
    assert body["movieId"] == 1
    assert body["tag"] == "funny"


def test_get_tag_not_found(client, tags_fixture):
    response = client.get("/tags/9999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_create_tag(client, db_session, tags_fixture):
    payload = {
        "userId": 7,
        "movieId": 3,
        "tag": "masterpiece",
        "timestamp": 2500000,
    }
    response = client.post("/tags", json=payload)
    assert response.status_code == 201
    created = response.json()
    assert created["userId"] == 7
    assert created["movieId"] == 3
    assert created["tag"] == "masterpiece"
    assert "id" in created

    db_session.expire_all()
    in_db = db_session.get(Tag, created["id"])
    assert in_db is not None
    assert in_db.tag == "masterpiece"
    assert in_db.movieId == 3

    bad_movie = client.post(
        "/tags",
        json={"userId": 1, "movieId": 9999, "tag": "bad", "timestamp": 1},
    )
    assert bad_movie.status_code == 404


def test_update_tag(client, db_session, tags_fixture):
    tag_id = tags_fixture[0].id
    payload = {
        "userId": 1,
        "movieId": 3,
        "tag": "hilarious",
        "timestamp": 2600000,
    }
    response = client.put(f"/tags/{tag_id}", json=payload)
    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == tag_id
    assert updated["movieId"] == 3
    assert updated["tag"] == "hilarious"

    db_session.expire_all()
    in_db = db_session.get(Tag, tag_id)
    assert in_db.movieId == 3
    assert in_db.tag == "hilarious"

    missing = client.put("/tags/9999", json=payload)
    assert missing.status_code == 404


def test_delete_tag(client, db_session, tags_fixture):
    tag_id = tags_fixture[1].id
    response = client.delete(f"/tags/{tag_id}")
    assert response.status_code == 200
    assert response.json()["id"] == tag_id

    db_session.expire_all()
    assert db_session.get(Tag, tag_id) is None
    assert client.get(f"/tags/{tag_id}").status_code == 404
    assert len(db_session.scalars(select(Tag)).all()) == 1

    missing = client.delete("/tags/9999")
    assert missing.status_code == 404
