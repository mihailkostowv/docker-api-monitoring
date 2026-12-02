import os
import sqlite3
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "data/notes.db")

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency", ["path"])


class NoteIn(BaseModel):
    text: str


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@asynccontextmanager
async def lifespan(_: FastAPI):
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with connect() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, text TEXT NOT NULL)")
    yield


app = FastAPI(title="Notes API", lifespan=lifespan)


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    route = request.scope.get("route")
    path = route.path if route else "unmatched"
    LATENCY.labels(path).observe(time.perf_counter() - start)
    REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    return response


@app.get("/health")
def health():
    with connect() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/notes")
def list_notes():
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT id, text FROM notes ORDER BY id")]


@app.post("/notes", status_code=201)
def create_note(note: NoteIn):
    if not note.text.strip():
        raise HTTPException(status_code=422, detail="text must not be empty")
    with connect() as conn:
        cursor = conn.execute("INSERT INTO notes (text) VALUES (?)", (note.text.strip(),))
        return {"id": cursor.lastrowid, "text": note.text.strip()}


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    with connect() as conn:
        if conn.execute("DELETE FROM notes WHERE id = ?", (note_id,)).rowcount == 0:
            raise HTTPException(status_code=404, detail="note not found")
