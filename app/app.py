import os
import socket
import psycopg2
import redis
from flask import Flask, jsonify

app = Flask(__name__)

DB_HOST = os.getenv("DB_HOST", "db")
DB_NAME = os.getenv("POSTGRES_DB")
DB_USER = os.getenv("POSTGRES_USER")
DB_PASS = os.getenv("POSTGRES_PASSWORD")

cache = redis.Redis(host=os.getenv("REDIS_HOST", "cache"), port=6379)

def get_db():
    return psycopg2.connect(
        host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASS
    )

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS visits (
            id SERIAL PRIMARY KEY,
            ts TIMESTAMP DEFAULT NOW(),
            host VARCHAR(100)
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

@app.route("/")
def index():
    host = socket.gethostname()
    # Пишем в БД
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO visits (host) VALUES (%s);", (host,))
    cur.execute("SELECT COUNT(*) FROM visits;")
    total = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    # Инкрементим счётчик в Redis
    redis_hits = cache.incr("hits")
    return jsonify({
        "container": host,
        "db_visits_total": total,
        "redis_hits": redis_hits,
        "message": "Hello from Flask!"
    })

@app.route("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
