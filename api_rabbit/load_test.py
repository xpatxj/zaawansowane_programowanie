from concurrent.futures import ThreadPoolExecutor
import sys
import time

import httpx

DEFAULT_URL = (
    "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3a/"
    "Pedestrians_in_Tokyo.jpg/640px-Pedestrians_in_Tokyo.jpg"
)


def send_request(endpoint: str, image_url: str):
    start = time.perf_counter()
    response = httpx.get(
        endpoint,
        params={"url": image_url},
        timeout=120.0,
    )
    elapsed = time.perf_counter() - start
    return response.status_code, elapsed, response.json()


def run_benchmark(
    endpoint: str,
    image_url: str,
    requests_count: int,
):
    print(f"Wysyłam {requests_count} równoległych zapytań do {endpoint} ...")
    start_total = time.perf_counter()
    with ThreadPoolExecutor(max_workers=requests_count) as pool:
        futures = [
            pool.submit(send_request, endpoint, image_url)
            for _ in range(requests_count)
        ]
        results = [future.result() for future in futures]
    total_time = time.perf_counter() - start_total
    avg_time = sum(item[1] for item in results) / len(results)
    ok_count = sum(1 for item in results if item[0] == 200)
    print(
        f"Zakończono: {ok_count}/{requests_count} HTTP 200 | "
        f"czas łączny: {total_time:.2f}s | średni czas: {avg_time:.2f}s"
    )


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "async"
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    img_url = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_URL

    path = "/analyze_img" if mode == "async" else "/analyze_img_sync"
    run_benchmark(f"http://127.0.0.1:8000{path}", img_url, count)
