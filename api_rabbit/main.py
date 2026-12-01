import uuid

from fastapi import FastAPI, HTTPException, Query

try:
    from api_rabbit.detector import analyze_image_from_url, find_result
    from api_rabbit.rabbit import publish_job
except ImportError:
    from detector import analyze_image_from_url, find_result
    from rabbit import publish_job

app = FastAPI()


@app.get("/")
def read_root():
    return {"hello": "world"}


@app.get("/analyze_img")
@app.post("/analyze_img")
def analyze_img(url: str = Query(..., description="URL zdjęcia do analizy")):
    """Producer: dodaje zadanie {id, url} na kolejkę RabbitMQ."""
    job_id = uuid.uuid4().hex
    try:
        publish_job(job_id, url)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Błąd połączenia z RabbitMQ: {exc}",
        ) from exc

    return {
        "id": job_id,
        "url": url,
        "status": "queued",
    }


@app.get("/check")
def check_result(id: str = Query(..., description="ID zadania")):
    """Sprawdza w systemie plików wynik analizy dla podanego ID."""
    result = find_result(id)
    if result is None:
        return {"id": id, "status": "pending"}
    return result


@app.get("/analyze_img_sync")
@app.post("/analyze_img_sync")
def analyze_img_sync(
    url: str = Query(..., description="URL zdjęcia do analizy synchronicznej"),
):
    """Wersja synchroniczna (bez kolejki) do porównania obciążenia API."""
    try:
        people_count = analyze_image_from_url(url)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Nie udało się przeanalizować obrazu: {exc}",
        ) from exc

    return {
        "url": url,
        "people_count": people_count,
    }
