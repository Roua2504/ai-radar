# db.py - the Radar's memory: one small database file, radar.db.
#
# SQLite = a whole database inside a single file. No server, nothing to install
# (it comes with Python). Every collector (arXiv, Hugging Face, GitHub,
# Hacker News) saves its finds here, in one table called "items".

import sqlite3
from datetime import datetime, timezone

DB_FILE = "radar.db"


def connect():
    # Open the database file (Python creates it the first time).
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # lets us read columns by name: row["title"]

    # Create the table if it doesn't exist yet. One row = one news item.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id           TEXT PRIMARY KEY,  -- unique, e.g. "arxiv:2612.01234"
            source       TEXT NOT NULL,     -- arxiv / huggingface / github / hackernews
            title        TEXT NOT NULL,
            url          TEXT NOT NULL,
            text         TEXT,              -- the original description (abstract, readme...)
            published    TEXT,              -- when the author published it
            popularity   REAL,              -- stars / likes / points (none for papers)
            collected_at TEXT NOT NULL,     -- when the Radar found it
            ai_summary   TEXT,              -- filled later by the model (step 1.3)
            score        REAL               -- filled later by the ranker (step 1.4)
        )
        """
    )
    return conn


def save_item(conn, item_id, source, title, url, text, published, popularity=None):
    # INSERT OR IGNORE = if this id is already saved, skip it.
    # So running a collector twice never creates duplicates.
    cursor = conn.execute(
        """
        INSERT OR IGNORE INTO items
            (id, source, title, url, text, published, popularity, collected_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (item_id, source, title, url, text, published, popularity,
         datetime.now(timezone.utc).isoformat(timespec="seconds")),
    )
    return cursor.rowcount == 1  # True if it was new
