class Movie:
    def __init__(self, movie_id: str | int, title: str, genres: str):
        self.movieId = int(movie_id)
        self.title = title
        self.genres = genres


class Link:
    def __init__(self, movie_id: str | int, imdb_id: str, tmdb_id: str | int | None):
        self.movieId = int(movie_id)
        self.imdbId = imdb_id
        self.tmdbId = int(tmdb_id) if tmdb_id not in (None, "") else None


class Rating:
    def __init__(
        self,
        user_id: str | int,
        movie_id: str | int,
        rating: str | float,
        timestamp: str | int,
    ):
        self.userId = int(user_id)
        self.movieId = int(movie_id)
        self.rating = float(rating)
        self.timestamp = int(timestamp)


class Tag:
    def __init__(
        self,
        user_id: str | int,
        movie_id: str | int,
        tag: str,
        timestamp: str | int,
    ):
        self.userId = int(user_id)
        self.movieId = int(movie_id)
        self.tag = tag
        self.timestamp = int(timestamp)
