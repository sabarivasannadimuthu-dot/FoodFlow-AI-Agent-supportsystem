"""SQLite access. The database is rebuilt from data/seed/*.csv if it is missing."""
import csv
import json
import sqlite3
from contextlib import contextmanager
from app import config


@contextmanager
def connect():
    if not config.DB_PATH.exists():
        init_db()
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db():
    """Create a fresh database (this erases tickets and approvals)."""
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DB_PATH)
    for path in sorted(config.SEED_DIR.glob("*.csv")):
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        head, table = rows[0], path.stem
        con.execute(f"DROP TABLE IF EXISTS {table}")
        con.execute(f"CREATE TABLE {table} ({', '.join(head)})")
        data = [[_typed(v) for v in r] for r in rows[1:]]
        con.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(head))})", data)
    con.execute("DROP TABLE IF EXISTS approvals")
    con.execute("CREATE TABLE approvals (id INTEGER PRIMARY KEY, owner_id, order_id, action, "
                "amount, status, decided_by)")
    con.commit()
    con.close()


def _typed(value: str):
    if value == "":
        return None
    try:
        return float(value) if "." in value else int(value)
    except ValueError:
        return value


def one(sql: str, args=()):
    with connect() as con:
        row = con.execute(sql, args).fetchone()
    if not row:
        return None
    result = dict(row)
    if "items" in result:
        result["items"] = json.loads(result["items"])
    return result


def many(sql: str, args=()):
    with connect() as con:
        return [dict(r) for r in con.execute(sql, args).fetchall()]
