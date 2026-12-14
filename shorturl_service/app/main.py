import os
import secrets
import sqlite3
from contextlib import closing

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "shorturl.db")
os.makedirs(DATA_DIR, exist_ok=True)

app = FastAPI(title="Short URL Service")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_conn()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL
            )
            """
        )
        conn.commit()


init_db()


class ShortenRequest(BaseModel):
    url: str


def base_url(request: Request) -> str:
    return str(request.base_url).rstrip("/")


@app.post("/shorten")
def shorten(payload: ShortenRequest, request: Request):
    full_url = payload.url
    while True:
        short_id = secrets.token_urlsafe(6)
        with closing(get_conn()) as conn:
            exists = conn.execute(
                "SELECT 1 FROM links WHERE short_id = ?", (short_id,)
            ).fetchone()
            if not exists:
                conn.execute(
                    "INSERT INTO links (short_id, full_url) VALUES (?, ?)",
                    (short_id, full_url),
                )
                conn.commit()
                break
    return {
        "short_id": short_id,
        "short_url": f"{base_url(request)}/{short_id}",
        "full_url": full_url,
    }


@app.get("/stats/{short_id}")
def stats(short_id: str, request: Request):
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT short_id, full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Link not found")
    return {
        "short_id": row["short_id"],
        "short_url": f"{base_url(request)}/{row['short_id']}",
        "full_url": row["full_url"],
    }


@app.get("/{short_id}")
def redirect(short_id: str):
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Link not found")
    return RedirectResponse(url=row["full_url"])
