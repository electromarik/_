"""Минимальный клиент Meshy API (text-to-3D, refine, image-to-3D)."""
import os
import time
from pathlib import Path

import requests

BASE = "https://api.meshy.ai/openapi"
ENDPOINTS = {
    "text": f"{BASE}/v2/text-to-3d",
    "image": f"{BASE}/v1/image-to-3d",
}


def _headers() -> dict:
    key = os.environ.get("MESHY_API_KEY")
    if not key:
        raise RuntimeError("MESHY_API_KEY не задан (см. .env.example)")
    return {"Authorization": f"Bearer {key}"}


def create_task(kind: str, payload: dict) -> str:
    r = requests.post(ENDPOINTS[kind], json=payload, headers=_headers(), timeout=60)
    r.raise_for_status()
    return r.json()["result"]


def get_task(kind: str, task_id: str) -> dict:
    r = requests.get(f"{ENDPOINTS[kind]}/{task_id}", headers=_headers(), timeout=60)
    r.raise_for_status()
    return r.json()


def wait_task(kind: str, task_id: str, timeout_s: int = 900, on_progress=None) -> dict:
    deadline = time.time() + timeout_s
    while True:
        task = get_task(kind, task_id)
        status = task.get("status")
        if on_progress:
            on_progress(status, task.get("progress", 0))
        if status in ("SUCCEEDED", "FAILED", "CANCELED", "EXPIRED"):
            return task
        if time.time() > deadline:
            return task
        time.sleep(5)


def download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
    return dest
