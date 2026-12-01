from pathlib import Path
from urllib.parse import urlparse

import cv2
import httpx
import numpy as np

ANALYZED_DIR = Path(__file__).resolve().parent / "analyzed_images"

CONTENT_TYPE_EXT = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/bmp": "bmp",
}


def extract_extension(url: str, content_type: str | None = None) -> str:
    suffix = Path(urlparse(url).path).suffix.lstrip(".").lower()
    if suffix in {"jpg", "jpeg", "png", "webp", "bmp"}:
        return suffix
    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        if mime in CONTENT_TYPE_EXT:
            return CONTENT_TYPE_EXT[mime]
    return "jpg"


def download_image(url: str) -> tuple[np.ndarray, str]:
    response = httpx.get(
        url,
        follow_redirects=True,
        timeout=30.0,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()

    ext = extract_extension(url, response.headers.get("content-type"))
    arr = np.frombuffer(response.content, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Nie udało się zdekodować obrazu z adresu: {url}")
    return image, ext


def detect_people(image: np.ndarray) -> tuple[int, np.ndarray]:
    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    annotated = image.copy()
    height, width = annotated.shape[:2]
    max_width = 800
    if width > max_width:
        scale_ratio = max_width / float(width)
        annotated = cv2.resize(
            annotated,
            (max_width, int(height * scale_ratio)),
        )

    boxes, _ = hog.detectMultiScale(
        annotated,
        winStride=(8, 8),
        padding=(8, 8),
        scale=1.05,
    )

    for (x, y, w, h) in boxes:
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 0), 2)

    return len(boxes), annotated


def analyze_image_from_url(url: str) -> int:
    image, _ = download_image(url)
    people_count, _ = detect_people(image)
    return people_count


def analyze_and_save(
    job_id: str,
    url: str,
    output_dir: Path = ANALYZED_DIR,
) -> tuple[int, Path]:
    image, ext = download_image(url)
    people_count, annotated = detect_people(image)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{job_id}-{people_count}.{ext}"
    cv2.imwrite(str(output_path), annotated)
    return people_count, output_path


def find_result(
    job_id: str,
    output_dir: Path = ANALYZED_DIR,
) -> dict | None:
    if not output_dir.exists():
        return None

    for path in output_dir.glob(f"{job_id}-*.*"):
        prefix = f"{job_id}-"
        if not path.stem.startswith(prefix):
            continue
        count_part = path.stem[len(prefix):]
        if count_part.isdigit():
            return {
                "id": job_id,
                "status": "done",
                "people_count": int(count_part),
                "file": path.name,
            }
    return None
