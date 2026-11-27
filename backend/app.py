import os
import time
from contextlib import closing

import psycopg2
import redis
from flask import Flask, jsonify, request

app = Flask(__name__)

DB = dict(
    host=os.getenv("DB_HOST", "db"),
    dbname=os.getenv("POSTGRES_DB", "tasks"),
    user=os.getenv("POSTGRES_USER", "app"),
    password=os.getenv("POSTGRES_PASSWORD", ""),
    connect_timeout=3,
)
cache = redis.Redis(host=os.getenv("REDIS_HOST", "redis"), port=6379, decode_responses=True)


def run(sql, params=(), fetch=False):
    with closing(psycopg2.connect(**DB)) as c, c.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall() if fetch else None
        c.commit()
        return rows


def init_db():
    for _ in range(15):
        try:
            run("CREATE TABLE IF NOT EXISTS tasks (id SERIAL PRIMARY KEY, title TEXT NOT NULL, done BOOLEAN DEFAULT FALSE)")
            return
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("Database not reachable")


init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/tasks")
def list_tasks():
    rows = run("SELECT id, title, done FROM tasks ORDER BY id", fetch=True)
    return jsonify([{"id": i, "title": t, "done": d} for i, t, d in rows])


@app.post("/api/tasks")
def add_task():
    title = (request.get_json(silent=True) or {}).get("title", "").strip()
    if not title:
        return {"error": "title required"}, 400
    run("INSERT INTO tasks (title) VALUES (%s)", (title,))
    return {"ok": True}, 201


@app.post("/api/tasks/<int:task_id>/toggle")
def toggle(task_id):
    run("UPDATE tasks SET done = NOT done WHERE id = %s", (task_id,))
    return {"ok": True}


@app.delete("/api/tasks/<int:task_id>")
def delete(task_id):
    run("DELETE FROM tasks WHERE id = %s", (task_id,))
    return {"ok": True}


@app.get("/api/visits")
def visits():
    return {"visits": cache.incr("visits")}
