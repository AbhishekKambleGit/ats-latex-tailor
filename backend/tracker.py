import sqlite3
from contextlib import contextmanager, closing
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "applications.db"


@contextmanager
def connection(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY, company TEXT NOT NULL, role TEXT NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            yield db


def list_entries(path):
    with connection(path) as db:
        return [dict(row) for row in db.execute("SELECT * FROM applications ORDER BY id DESC")]


def save(path, fields, entry_id=None):
    values = (fields.company, fields.role, fields.status)
    with connection(path) as db:
        if entry_id is None:
            entry_id = db.execute("INSERT INTO applications(company,role,status) VALUES(?,?,?)", values).lastrowid
        else:
            changed = db.execute("UPDATE applications SET company=?,role=?,status=? WHERE id=?", (*values, entry_id))
            if not changed.rowcount:
                return None
        return dict(db.execute("SELECT * FROM applications WHERE id=?", (entry_id,)).fetchone())


def delete(path, entry_id):
    with connection(path) as db:
        return bool(db.execute("DELETE FROM applications WHERE id=?", (entry_id,)).rowcount)
