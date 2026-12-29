import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", "audit.db")

FIELDS = ("amount", "source", "target", "requested_date",
          "rate_date", "rate", "result", "status", "error_code", "raw_request")


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(_connect()) as conn, conn:
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS audit (
                execution_id TEXT PRIMARY KEY,
                company_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                {", ".join(f"{f} TEXT" for f in FIELDS)}
            )""")


def save_record(company_id, **data):
    row = {
        "execution_id": str(uuid.uuid4()),
        "company_id": company_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    for field in FIELDS:
        value = data.get(field)
        row[field] = None if value is None else str(value)

    columns = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    with closing(_connect()) as conn, conn:
        conn.execute(f"INSERT INTO audit ({columns}) VALUES ({marks})",
                     list(row.values()))
    return row


def get_records(company_id, limit=50):
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM audit WHERE company_id = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (company_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]