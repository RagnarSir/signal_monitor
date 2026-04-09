import os
import json
import sqlite3
from datetime import datetime


def get_signal_paths():
    """Return (db_path, config_path) for Signal Desktop on Windows."""
    appdata = os.environ.get("APPDATA", "")
    base = os.path.join(appdata, "Signal")
    db_path = os.path.join(base, "sql", "db.sqlite")
    config_path = os.path.join(base, "config.json")
    return db_path, config_path


def get_encryption_key(config_path):
    """Read the SQLCipher key from Signal's config.json."""
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    key = cfg.get("key", "")
    if not key:
        raise ValueError("No 'key' found in Signal config.json")
    return key


def open_signal_db(db_path, key):
    """Open Signal's encrypted SQLite database using sqlcipher3."""
    try:
        import sqlcipher3
        conn = sqlcipher3.connect(db_path)
    except ImportError:
        raise ImportError(
            "sqlcipher3-wheels is not installed. "
            "Run: pip install sqlcipher3-wheels"
        )

    conn.execute(f"PRAGMA key = \"x'{key}'\"")
    conn.execute("PRAGMA cipher_page_size = 4096")
    conn.execute("PRAGMA kdf_iter = 64000")
    conn.execute("PRAGMA cipher_hmac_algorithm = HMAC_SHA512")
    conn.execute("PRAGMA cipher_kdf_algorithm = PBKDF2_HMAC_SHA512")
    conn.row_factory = sqlite3.Row
    # Verify we can read the DB
    conn.execute("SELECT count(*) FROM sqlite_master").fetchone()
    return conn


def fetch_new_messages(conn, last_rowid=0):
    """
    Fetch messages newer than last_rowid.
    Returns a list of dicts and the new max rowid.
    """
    cursor = conn.execute(
        """
        SELECT
            m.rowid,
            m.body,
            m.received_at,
            m.sent_at,
            m.type,
            COALESCE(c.name, c.profileName, m.source, 'Unknown') AS sender
        FROM messages m
        LEFT JOIN conversations c ON m.conversationId = c.id
        WHERE m.rowid > ?
          AND m.type IN ('incoming', 'outgoing')
          AND m.body IS NOT NULL
          AND m.body != ''
        ORDER BY m.rowid ASC
        LIMIT 200
        """,
        (last_rowid,),
    )
    rows = cursor.fetchall()
    messages = []
    new_last_rowid = last_rowid

    for row in rows:
        ts = row["received_at"] or row["sent_at"] or 0
        dt = datetime.fromtimestamp(ts / 1000).strftime("%H:%M:%S") if ts else "?"
        messages.append(
            {
                "rowid": row["rowid"],
                "body": row["body"],
                "sender": row["sender"],
                "timestamp": dt,
                "type": row["type"],
            }
        )
        if row["rowid"] > new_last_rowid:
            new_last_rowid = row["rowid"]

    return messages, new_last_rowid


def fetch_recent_messages(conn, limit=200):
    """Fetch the most recent N messages (for initial page load)."""
    cursor = conn.execute(
        """
        SELECT
            m.rowid,
            m.body,
            m.received_at,
            m.sent_at,
            m.type,
            COALESCE(c.name, c.profileName, m.source, 'Unknown') AS sender
        FROM messages m
        LEFT JOIN conversations c ON m.conversationId = c.id
        WHERE m.type IN ('incoming', 'outgoing')
          AND m.body IS NOT NULL
          AND m.body != ''
        ORDER BY m.rowid DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = cursor.fetchall()
    messages = []
    for row in rows:
        ts = row["received_at"] or row["sent_at"] or 0
        dt = datetime.fromtimestamp(ts / 1000).strftime("%H:%M:%S") if ts else "?"
        messages.append(
            {
                "rowid": row["rowid"],
                "body": row["body"],
                "sender": row["sender"],
                "timestamp": dt,
                "type": row["type"],
            }
        )
    messages.reverse()
    return messages
