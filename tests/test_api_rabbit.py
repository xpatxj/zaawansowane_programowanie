import json
import uuid

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api_rabbit import consumer, detector, main, rabbit


def make_test_image(width: int = 320, height: int = 240) -> np.ndarray:
    return np.zeros((height, width, 3), dtype=np.uint8)


def test_extract_extension():
    assert detector.extract_extension("https://example.com/photo.jpg") == "jpg"
    assert detector.extract_extension("https://example.com/pic.PNG?x=1") == "png"
    assert detector.extract_extension(
        "https://example.com/image",
        "image/webp; charset=utf-8",
    ) == "webp"
    assert detector.extract_extension("https://example.com/unknown") == "jpg"


def test_detect_people_runs_hog():
    image = make_test_image()
    count, annotated = detector.detect_people(image)
    assert isinstance(count, int)
    assert count >= 0
    assert annotated.shape == image.shape


def test_analyze_and_save_and_find_result(tmp_path, monkeypatch):
    sample_img = make_test_image()
    monkeypatch.setattr(
        detector,
        "download_image",
        lambda url: (sample_img, "png"),
    )
    monkeypatch.setattr(
        detector,
        "detect_people",
        lambda image: (3, image),
    )

    job_id = uuid.uuid4().hex
    count, saved_path = detector.analyze_and_save(
        job_id,
        "https://example.com/people.png",
        output_dir=tmp_path,
    )
    assert count == 3
    assert saved_path.name == f"{job_id}-3.png"
    assert saved_path.exists()

    loaded = cv2.imread(str(saved_path))
    assert loaded is not None

    found = detector.find_result(job_id, output_dir=tmp_path)
    assert found == {
        "id": job_id,
        "status": "done",
        "people_count": 3,
        "file": f"{job_id}-3.png",
    }
    assert detector.find_result("nonexistent", output_dir=tmp_path) is None


def test_api_analyze_img_and_check_flow(tmp_path, monkeypatch):
    queued_messages = []

    def fake_publish_job(job_id, url, queue_name=rabbit.QUEUE_NAME):
        payload = {"id": job_id, "url": url}
        queued_messages.append(payload)
        return payload

    monkeypatch.setattr(main, "publish_job", fake_publish_job)
    monkeypatch.setattr(
        main,
        "find_result",
        lambda job_id: detector.find_result(job_id, output_dir=tmp_path),
    )
    monkeypatch.setattr(
        detector,
        "download_image",
        lambda url: (make_test_image(), "jpg"),
    )
    monkeypatch.setattr(
        detector,
        "detect_people",
        lambda image: (2, image),
    )

    client = TestClient(main.app)

    resp = client.get(
        "/analyze_img",
        params={"url": "https://example.com/crowd.jpg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    job_id = body["id"]
    assert body["status"] == "queued"
    assert len(queued_messages) == 1
    assert queued_messages[0] == {
        "id": job_id,
        "url": "https://example.com/crowd.jpg",
    }

    pending = client.get("/check", params={"id": job_id})
    assert pending.status_code == 200
    assert pending.json() == {"id": job_id, "status": "pending"}

    count, saved_path = consumer.handle_job(
        queued_messages[0],
        output_dir=tmp_path,
    )
    assert count == 2
    assert saved_path.name == f"{job_id}-2.jpg"

    done = client.get("/check", params={"id": job_id})
    assert done.status_code == 200
    assert done.json() == {
        "id": job_id,
        "status": "done",
        "people_count": 2,
        "file": f"{job_id}-2.jpg",
    }


def test_api_analyze_img_sync(monkeypatch):
    monkeypatch.setattr(
        main,
        "analyze_image_from_url",
        lambda url: 4,
    )
    client = TestClient(main.app)
    resp = client.get(
        "/analyze_img_sync",
        params={"url": "https://example.com/team.jpg"},
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "url": "https://example.com/team.jpg",
        "people_count": 4,
    }


def test_consumer_on_message_acks_and_nacks(monkeypatch):
    acked = []
    nacked = []

    class DummyChannel:
        def basic_ack(self, delivery_tag):
            acked.append(delivery_tag)

        def basic_nack(self, delivery_tag, requeue=False):
            nacked.append((delivery_tag, requeue))

    class DummyMethod:
        def __init__(self, tag):
            self.delivery_tag = tag

    monkeypatch.setattr(
        consumer,
        "handle_job",
        lambda payload: (1, detector.ANALYZED_DIR / f"{payload['id']}-1.jpg"),
    )
    ch = DummyChannel()
    body = json.dumps({"id": "abc", "url": "https://example.com/a.jpg"}).encode()
    consumer.on_message(ch, DummyMethod(1), None, body)
    assert acked == [1]

    def fail_job(payload):
        raise ValueError("bad image")

    monkeypatch.setattr(consumer, "handle_job", fail_job)
    consumer.on_message(ch, DummyMethod(2), None, body)
    assert nacked == [(2, False)]


def _is_rabbitmq_running() -> bool:
    import socket

    for port in (8081, 5672):
        try:
            with socket.create_connection(("localhost", port), timeout=0.3):
                return True
        except OSError:
            continue
    return False


@pytest.mark.skipif(
    not _is_rabbitmq_running(),
    reason="RabbitMQ nie jest uruchomiony (uruchom Docker + docker compose up -d)",
)
def test_rabbitmq_publish_roundtrip():
    test_queue = f"test_img_queue_{uuid.uuid4().hex[:8]}"
    job_id = uuid.uuid4().hex
    url = "https://example.com/test.jpg"

    rabbit.publish_job(job_id, url, queue_name=test_queue)
    conn = rabbit.get_connection()
    try:
        ch = conn.channel()
        method, _, body = ch.basic_get(queue=test_queue, auto_ack=True)
        assert method is not None
        assert json.loads(body.decode("utf-8")) == {"id": job_id, "url": url}
        ch.queue_delete(queue=test_queue)
    finally:
        conn.close()
