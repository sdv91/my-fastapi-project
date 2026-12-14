import os
import sqlite3
from contextlib import closing
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "todo.db")
os.makedirs(DATA_DIR, exist_ok=True)

app = FastAPI(title="ToDo Service")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_conn()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()


init_db()


class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False


class ItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None


class Item(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    completed: bool = False


def row_to_item(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "completed": bool(row["completed"]),
    }


@app.post("/items", response_model=Item)
def create_item(item: ItemCreate):
    with closing(get_conn()) as conn:
        cur = conn.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, int(item.completed)),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM items WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row_to_item(row)


@app.get("/items", response_model=list[Item])
def list_items():
    with closing(get_conn()) as conn:
        rows = conn.execute("SELECT * FROM items ORDER BY id").fetchall()
    return [row_to_item(row) for row in rows]


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return row_to_item(row)


@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, item: ItemUpdate):
    fields = item.model_dump(exclude_unset=True)
    if "title" in fields and fields["title"] is None:
        raise HTTPException(status_code=422, detail="title cannot be null")
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Item not found")
        data = row_to_item(row)
        if "title" in fields:
            data["title"] = fields["title"]
        if "description" in fields:
            data["description"] = fields["description"]
        if "completed" in fields and fields["completed"] is not None:
            data["completed"] = fields["completed"]
        conn.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (data["title"], data["description"], int(data["completed"]), item_id),
        )
        conn.commit()
    return data


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    with closing(get_conn()) as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item deleted"}
