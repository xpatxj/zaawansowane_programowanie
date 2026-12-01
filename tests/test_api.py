from fastapi.testclient import TestClient

from api.main import app
from api.models import Link, Movie, Rating, Tag

client = TestClient(app)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"hello": "world"}


def test_models_dict_serialization():
    movie = Movie("1", "Toy Story (1995)", "Adventure|Animation")
    assert movie.__dict__ == {
        "movieId": 1,
        "title": "Toy Story (1995)",
        "genres": "Adventure|Animation",
    }

    link = Link("1", "0114709", "862")
    assert link.__dict__ == {
        "movieId": 1,
        "imdbId": "0114709",
        "tmdbId": 862,
    }

    link_empty_tmdb = Link("2", "0113497", "")
    assert link_empty_tmdb.__dict__ == {
        "movieId": 2,
        "imdbId": "0113497",
        "tmdbId": None,
    }

    rating = Rating("1", "1", "4.0", "964982703")
    assert rating.__dict__ == {
        "userId": 1,
        "movieId": 1,
        "rating": 4.0,
        "timestamp": 964982703,
    }

    tag = Tag("2", "60756", "funny", "1445714994")
    assert tag.__dict__ == {
        "userId": 2,
        "movieId": 60756,
        "tag": "funny",
        "timestamp": 1445714994,
    }


def test_get_movies():
    response = client.get("/movies")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 9742
    assert data[0] == {
        "movieId": 1,
        "title": "Toy Story (1995)",
        "genres": "Adventure|Animation|Children|Comedy|Fantasy",
    }


def test_get_links():
    response = client.get("/links")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 9742
    assert data[0] == {
        "movieId": 1,
        "imdbId": "0114709",
        "tmdbId": 862,
    }


def test_get_ratings():
    response = client.get("/ratings")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 100836
    assert data[0] == {
        "userId": 1,
        "movieId": 1,
        "rating": 4.0,
        "timestamp": 964982703,
    }


def test_get_tags():
    response = client.get("/tags")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3683
    assert data[0] == {
        "userId": 2,
        "movieId": 60756,
        "tag": "funny",
        "timestamp": 1445714994,
    }
