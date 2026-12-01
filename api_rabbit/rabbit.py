import json
import os
import warnings

import pika

warnings.filterwarnings("ignore", category=DeprecationWarning)

QUEUE_NAME = os.getenv("RABBITMQ_IMAGE_QUEUE", "analyze_images")


def get_connection(host=None, port=None, user=None, password=None):
    host_name = host or os.getenv("RABBITMQ_HOST", "localhost")
    username = user or os.getenv("RABBITMQ_USER", "guest")
    pwd = password or os.getenv("RABBITMQ_PASSWORD", "guest")

    env_port = os.getenv("RABBITMQ_PORT")
    if port is not None:
        ports_to_try = [int(port)]
    elif env_port:
        ports_to_try = [int(env_port)]
    else:
        ports_to_try = [8081, 5672]

    credentials = pika.PlainCredentials(username, pwd)
    last_err = None
    for candidate_port in ports_to_try:
        try:
            params = pika.ConnectionParameters(
                host=host_name,
                port=candidate_port,
                credentials=credentials,
                connection_attempts=3,
                retry_delay=1,
                heartbeat=600,
            )
            return pika.BlockingConnection(params)
        except Exception as exc:
            last_err = exc
            continue

    raise RuntimeError(
        f"Nie udało się połączyć z RabbitMQ ({host_name}:{ports_to_try}). "
        f"Uruchom Docker i wykonaj 'docker compose up -d'. Błąd: {last_err}"
    )


def publish_job(
    job_id: str,
    url: str,
    queue_name: str = QUEUE_NAME,
) -> dict:
    payload = {"id": job_id, "url": url}
    connection = get_connection()
    try:
        channel = connection.channel()
        channel.queue_declare(queue=queue_name, durable=True)
        channel.basic_publish(
            exchange="",
            routing_key=queue_name,
            body=json.dumps(payload).encode("utf-8"),
            properties=pika.BasicProperties(
                delivery_mode=pika.DeliveryMode.Persistent,
                content_type="application/json",
            ),
        )
    finally:
        connection.close()
    return payload
