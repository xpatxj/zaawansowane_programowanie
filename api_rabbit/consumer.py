import json
import os
from pathlib import Path

try:
    from api_rabbit.detector import ANALYZED_DIR, analyze_and_save
    from api_rabbit.rabbit import QUEUE_NAME, get_connection
except ImportError:
    from detector import ANALYZED_DIR, analyze_and_save
    from rabbit import QUEUE_NAME, get_connection

NAME = f"img-consumer-{os.getpid()}"


def handle_job(
    payload: dict,
    output_dir: Path = ANALYZED_DIR,
) -> tuple[int, Path]:
    job_id = str(payload["id"])
    url = str(payload["url"])
    return analyze_and_save(job_id, url, output_dir=output_dir)


def on_message(channel, method, properties, body):
    try:
        payload = json.loads(body.decode("utf-8"))
        print(f"{NAME}: analizuję zadanie {payload['id']} ({payload['url']})")
        people_count, saved_path = handle_job(payload)
        channel.basic_ack(delivery_tag=method.delivery_tag)
        print(
            f"{NAME}: zapisano {saved_path.name} "
            f"(wykryto osób: {people_count})"
        )
    except Exception as exc:
        print(f"{NAME}: błąd przetwarzania wiadomości: {exc}")
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def start_consumer(queue_name: str = QUEUE_NAME):
    connection = get_connection()
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(
        queue=queue_name,
        on_message_callback=on_message,
        auto_ack=False,
    )
    print(f"{NAME}: wystartował i nasłuchuje na kolejce '{queue_name}'")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"{NAME}: zatrzymywanie...")
        channel.stop_consuming()
    finally:
        connection.close()


if __name__ == "__main__":
    start_consumer()
