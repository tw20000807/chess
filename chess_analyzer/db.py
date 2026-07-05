import json
import sqlite3
from contextlib import contextmanager

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    url TEXT PRIMARY KEY,
    username TEXT NOT NULL,
    color TEXT NOT NULL,
    opponent TEXT,
    result TEXT NOT NULL,
    player_rating INTEGER,
    opponent_rating INTEGER,
    time_class TEXT,
    time_control TEXT,
    rated INTEGER,
    end_time INTEGER,
    eco TEXT,
    opening_name TEXT,
    pgn TEXT,
    moves_san TEXT
);
CREATE INDEX IF NOT EXISTS idx_games_username ON games(username);

CREATE TABLE IF NOT EXISTS sync_state (
    username TEXT NOT NULL,
    archive_url TEXT NOT NULL,
    synced_at INTEGER,
    PRIMARY KEY (username, archive_url)
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def upsert_games(games):
    if not games:
        return
    with get_conn() as conn:
        conn.executemany(
            """
            INSERT INTO games (
                url, username, color, opponent, result, player_rating,
                opponent_rating, time_class, time_control, rated, end_time,
                eco, opening_name, pgn, moves_san
            ) VALUES (
                :url, :username, :color, :opponent, :result, :player_rating,
                :opponent_rating, :time_class, :time_control, :rated, :end_time,
                :eco, :opening_name, :pgn, :moves_san
            )
            ON CONFLICT(url) DO UPDATE SET
                result=excluded.result,
                player_rating=excluded.player_rating,
                opponent_rating=excluded.opponent_rating,
                pgn=excluded.pgn,
                moves_san=excluded.moves_san
            """,
            [
                {**g, "moves_san": json.dumps(g["moves_san"])}
                for g in games
            ],
        )


def get_games(username, limit=None, order="asc"):
    query = "SELECT * FROM games WHERE username = ? ORDER BY end_time " + (
        "DESC" if order == "desc" else "ASC"
    )
    params = [username.lower()]
    if limit:
        query += " LIMIT ?"
        params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    games = []
    for row in rows:
        g = dict(row)
        g["moves_san"] = json.loads(g["moves_san"]) if g["moves_san"] else []
        games.append(g)
    return games


def get_synced_archives(username):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT archive_url FROM sync_state WHERE username = ?",
            (username.lower(),),
        ).fetchall()
    return {row["archive_url"] for row in rows}


def mark_archive_synced(username, archive_url, synced_at):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sync_state (username, archive_url, synced_at)
            VALUES (?, ?, ?)
            ON CONFLICT(username, archive_url) DO UPDATE SET synced_at=excluded.synced_at
            """,
            (username.lower(), archive_url, synced_at),
        )


def get_game_count(username):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM games WHERE username = ?",
            (username.lower(),),
        ).fetchone()
    return row["c"] if row else 0
