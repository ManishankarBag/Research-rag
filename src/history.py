
import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parent.parent / "chat_history.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                sources TEXT,
                elapsed REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
        """)


def create_conversation(title="New conversation"):

    now = datetime.now().isoformat(timespec="seconds")

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO conversations
            (title, created_at, updated_at)
            VALUES (?, ?, ?)
        """, (title, now, now))

        return cursor.lastrowid


def list_conversations():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM conversations
            ORDER BY updated_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


def save_message(
    conversation_id,
    role,
    content,
    sources=None,
    elapsed=None
):

    now = datetime.now().isoformat(timespec="seconds")

    sources_json = json.dumps(
        sources,
        default=str
    ) if sources else None

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO messages
            (
                conversation_id,
                role,
                content,
                sources,
                elapsed,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            conversation_id,
            role,
            content,
            sources_json,
            elapsed,
            now
        ))

        if role == "user":

            conversation = conn.execute("""
                SELECT title FROM conversations
                WHERE id = ?
            """, (conversation_id,)).fetchone()

            if conversation and conversation["title"] == "New conversation":

                title = content.strip().replace("\n", " ")[:55]

                conn.execute("""
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ?
                """, (title or "New conversation", conversation_id))

        conn.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
        """, (now, conversation_id))


def load_messages(conversation_id):

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY id
        """, (conversation_id,)).fetchall()

        messages = []

        for row in rows:

            messages.append({
                "role": row["role"],
                "content": row["content"],
                "sources": json.loads(row["sources"])
                    if row["sources"] else [],
                "elapsed": row["elapsed"]
            })

        return messages


def clear_conversation(conversation_id):

    with get_connection() as conn:

        conn.execute("""
            DELETE FROM messages
            WHERE conversation_id = ?
        """, (conversation_id,))


def delete_conversation(conversation_id):

    with get_connection() as conn:

        conn.execute("""
            DELETE FROM conversations
            WHERE id = ?
        """, (conversation_id,))
