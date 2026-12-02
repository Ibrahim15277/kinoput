"""Хранение результатов в SQLite: пользователи, попытки, словарь, викторины."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent.parent / "database" / "kinoput.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    lesson_id TEXT NOT NULL,
    level TEXT NOT NULL,
    created_at TEXT NOT NULL,
    my_understanding TEXT,
    listening INTEGER, interpretation INTEGER, vocabulary INTEGER, application INTEGER,
    total INTEGER NOT NULL,
    max_total INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS vocabulary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expr TEXT NOT NULL,
    ru TEXT,
    example TEXT,
    lesson_id TEXT,
    box INTEGER NOT NULL DEFAULT 0,
    added_at TEXT NOT NULL,
    UNIQUE (user_id, expr)
);
CREATE TABLE IF NOT EXISTS quiz_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    level TEXT NOT NULL,
    correct INTEGER NOT NULL,
    total INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


@contextmanager
def connect(db_path=DB_FILE):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path=DB_FILE):
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def get_or_create_user(name, db_path=DB_FILE):
    name = (name or "").strip() or "Гость"
    with connect(db_path) as conn:
        conn.execute("INSERT OR IGNORE INTO users (name) VALUES (?)", (name,))
        row = conn.execute("SELECT id FROM users WHERE name = ?", (name,)).fetchone()
        return row["id"]


def save_attempt(user_id, lesson_id, level, my_understanding, scores, db_path=DB_FILE):
    """scores - результат modules.scoring.lesson_scores."""
    sk = scores["skills"]
    with connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO attempts (user_id, lesson_id, level, created_at, my_understanding, "
            "listening, interpretation, vocabulary, application, total, max_total) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (user_id, lesson_id, level, _now(), my_understanding,
             sk.get("listening"), sk.get("interpretation"), sk.get("vocabulary"),
             sk.get("application"), scores["total"], scores["max"]),
        )
        return cur.lastrowid


def list_attempts(user_id, db_path=DB_FILE):
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM attempts WHERE user_id = ? ORDER BY id DESC", (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def add_vocab(user_id, expr, ru, example, lesson_id, db_path=DB_FILE):
    """Добавляет выражение. Возвращает True, если оно новое."""
    with connect(db_path) as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO vocabulary (user_id, expr, ru, example, lesson_id, added_at) "
            "VALUES (?,?,?,?,?,?)",
            (user_id, expr, ru, example, lesson_id, _now()),
        )
        return cur.rowcount == 1


def list_vocab(user_id, db_path=DB_FILE):
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM vocabulary WHERE user_id = ? ORDER BY box, id", (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def review_vocab(vocab_id, knew, db_path=DB_FILE):
    """Простое повторение: «знал» поднимает коробку (до 5), «не знал» сбрасывает в 0."""
    with connect(db_path) as conn:
        if knew:
            conn.execute("UPDATE vocabulary SET box = MIN(box + 1, 5) WHERE id = ?", (vocab_id,))
        else:
            conn.execute("UPDATE vocabulary SET box = 0 WHERE id = ?", (vocab_id,))


def delete_vocab(vocab_id, db_path=DB_FILE):
    with connect(db_path) as conn:
        conn.execute("DELETE FROM vocabulary WHERE id = ?", (vocab_id,))


def save_quiz(user_id, level, correct, total, db_path=DB_FILE):
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO quiz_results (user_id, level, correct, total, created_at) "
            "VALUES (?,?,?,?,?)",
            (user_id, level, correct, total, _now()),
        )


def list_quizzes(user_id, db_path=DB_FILE):
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM quiz_results WHERE user_id = ? ORDER BY id DESC", (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]
