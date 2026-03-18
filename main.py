import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from fastapi import FastAPI, HTTPException
from typing import Optional

app = FastAPI(title="User Dashboard API")


def safe_get(url: str) -> Optional[dict | list]:
    """Повертає дані або None, якщо запит впав."""
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


@app.get("/user-dashboard/{user_id}")
def user_dashboard(user_id: int):
    start = time.perf_counter()

    tasks = {
        "profile": f"https://jsonplaceholder.typicode.com/users/{user_id}",
        "posts":   f"https://jsonplaceholder.typicode.com/users/{user_id}/posts",
        "albums":  f"https://jsonplaceholder.typicode.com/users/{user_id}/albums",
        "photos":  f"https://jsonplaceholder.typicode.com/photos?userId={user_id}&_limit=10",
    }

    results = {}

    with ThreadPoolExecutor(max_workers=4) as pool:
        future_to_key = {pool.submit(safe_get, url): key
                         for key, url in tasks.items()}

        for future in as_completed(future_to_key):
            key = future_to_key[future]
            results[key] = future.result()

    if results["profile"] is None:
        raise HTTPException(status_code=404, detail="User not found")

    elapsed = round(time.perf_counter() - start, 3)

    # Підрахунок статистики (захист від None)
    posts_count  = len(results["posts"])  if isinstance(results["posts"],  list) else None
    albums_count = len(results["albums"]) if isinstance(results["albums"], list) else None
    photos_count = len(results["photos"]) if isinstance(results["photos"], list) else None

    return {
        "profile": results["profile"],
        "posts":   results["posts"],
        "albums":  results["albums"],
        "photos":  results["photos"],
        "stats": {
            "posts_count":  posts_count,
            "albums_count": albums_count,
            "photos_count": photos_count,
        },
        "meta": {
            "execution_time_sec": elapsed,
            "parallel": True,
        },
    }