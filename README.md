# zaawansowane_programowanie
Repo na przedmiot Zaawansowane Programowanie

## Kolejkowanie rozmów telefonicznych (RabbitMQ)

Logika kolejkowania zadań oparta na brokerze wiadomości **RabbitMQ** przy użyciu biblioteki `pika`.

### Uruchomienie brokera RabbitMQ

Broker jest uruchamiany w kontenerze Docker za pomocą Docker Compose:

```bash
docker compose up -d
```

Lub za pomocą pojedynczego polecenia Dockera:

```bash
docker run -d --hostname my-rabbit --name some-rabbit -p 8080:15672 -p 8081:5672 rabbitmq:3-management
```

Po poprawnym uruchomieniu:
- **Management Dashboard**: [http://localhost:8080](http://localhost:8080)
  - Login: `guest`
  - Hasło: `guest`
- **Port AMQP**: `8081` (lub domyślny `5672`)

### Instrukcja uruchomienia

- **Producent (producer)**:
  Dodaje zadania ze statusem `pending` do kolejki RabbitMQ:
  ```bash
  python kolejka/producer.py        # dodaje 1 zadanie
  python kolejka/producer.py 100     # dodaje 100 zadań
  ```

- **Konsument (consumer)**:
  Pobiera zadania z kolejki, oznacza jako `in_progress` (w RabbitMQ: stan `Unacked`), symuluje pracę (`WORK_TIME`) i potwierdza zakończenie (`basic_ack` -> `done`):
  ```bash
  python kolejka/consumer.py
  ```

- **Testy jednostkowe**:
  ```bash
  pytest
  ```

- **Weryfikacja stylu (PEP 8)**:
  ```bash
  pycodestyle .
  ```

## REST API (FastAPI)

Proste REST API w bibliotece **FastAPI** udostępniające dane z plików CSV (`movies.csv`, `links.csv`, `ratings.csv`, `tags.csv`).

### Instalacja zależności (w `.venv`)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Uruchomienie serwera
```powershell
uvicorn api.main:app --reload
```

Po uruchomieniu serwera API jest dostępne pod adresem `http://127.0.0.1:8000`:
- `GET /` – zwraca `{"hello": "world"}`
- `GET /movies` – lista filmów (model `Movie`)
- `GET /links` – lista linków (model `Link`)
- `GET /ratings` – lista ocen (model `Rating`)
- `GET /tags` – lista tagów (model `Tag`)
- `GET /docs` – interaktywna dokumentacja Swagger UI

## REST API z SQLite i SQLAlchemy (`api_sqlite/`)

Wersja REST API w osobnym folderze `api_sqlite/`, korzystająca z bazy danych **SQLite** (`api_sqlite/movies.db`) oraz ORM **SQLAlchemy 2.0**.

### Inicjalizacja bazy danych i import z CSV
```powershell
python -m api_sqlite.load_data
```

### Uruchomienie serwera
```powershell
uvicorn api_sqlite.main:app --reload
```

## REST API + Kolejkowanie w RabbitMQ (`api_rabbit/`)

Analiza zdjęć (wykrywanie osób przez OpenCV HOG) rozdzielona na **Producer (API)** -> **RabbitMQ** -> **Consumers (1..n)** -> zapis wyniku w `api_rabbit/analyzed_images/{id}-{number-of-people}.{ext}`.

### Uruchomienie RabbitMQ
```powershell
docker compose up -d
```
Panel RabbitMQ: `http://localhost:8080` (`guest` / `guest`).

### Uruchomienie API (Producer) i konsumentów (Consumer)
1. **API (Producer + Check)**:
   ```powershell
   .\.venv\Scripts\uvicorn.exe api_rabbit.main:app --reload
   ```
2. **Konsumenci** (uruchom w 1 lub wielu osobnych terminalach):
   ```powershell
   .\.venv\Scripts\python.exe -m api_rabbit.consumer
   ```

### Endpointy
- `GET /analyze_img?url={url}` (lub `POST`) – wrzuca `{id, url}` na kolejkę RabbitMQ i od razu zwraca `id` zadania
- `GET /check?id={id}` – sprawdza w folderze `api_rabbit/analyzed_images/` czy istnieje plik `{id}-{number-of-people}.{ext}` i zwraca liczbę wykrytych osób
- `GET /analyze_img_sync?url={url}` – wersja synchroniczna (bez kolejki) do porównania czasu odpowiedzi pod obciążeniem

### Test obciążeniowy (10 / 20 / 30 zapytań równoległych)
```powershell
.\.venv\Scripts\python.exe -m api_rabbit.load_test sync 10
.\.venv\Scripts\python.exe -m api_rabbit.load_test async 30
```

## REST API – pełny CRUD + testy integracyjne z fixturami (`api_crud/`)

Rozszerzona wersja API z pełnym **CRUD** (Create / Read / Update / Delete) dla zasobów `movies`, `links`, `ratings` i `tags` (16 nowych endpointów + 4 endpointy listujące) oraz testami integracyjnymi opartymi na fixturach SQLite i `TestClient`.

### Inicjalizacja bazy danych
```powershell
.\.venv\Scripts\python.exe -m api_crud.load_data
```

### Uruchomienie serwera
```powershell
.\.venv\Scripts\uvicorn.exe api_crud.main:app --reload
```

### Endpointy CRUD
- **Movies**: `GET /movies`, `POST /movies` (201), `GET /movies/{movie_id}`, `PUT /movies/{movie_id}`, `DELETE /movies/{movie_id}`
- **Links**: `GET /links`, `POST /links` (201), `GET /links/{movie_id}`, `PUT /links/{movie_id}`, `DELETE /links/{movie_id}`
- **Ratings**: `GET /ratings`, `POST /ratings` (201), `GET /ratings/{rating_id}`, `PUT /ratings/{rating_id}`, `DELETE /ratings/{rating_id}`
- **Tags**: `GET /tags`, `POST /tags` (201), `GET /tags/{tag_id}`, `PUT /tags/{tag_id}`, `DELETE /tags/{tag_id}`

### Testy integracyjne
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_api_crud.py -v
```
