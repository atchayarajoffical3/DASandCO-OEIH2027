"""SQLite store: users (PBKDF2), officer decisions and a hash-chained audit log."""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone

ROLES = ("officer", "manager", "auditor")


def connect(path=None):
    con = sqlite3.connect(path or os.getenv("GRIE_DB", "grie.db"), check_same_thread=False)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, salt BLOB, hash BLOB, role TEXT);
    CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY, ts TEXT, user TEXT, complaint_id TEXT,
        risk REAL, decision TEXT, note TEXT, outcome TEXT);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts TEXT, user TEXT, event TEXT,
        detail TEXT, prev TEXT, digest TEXT);
    """)
    return con


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def add_user(con, name, password, role):
    if role not in ROLES or len(password) < 10:
        raise ValueError("Role must be officer/manager/auditor and password at least 10 characters.")
    salt = secrets.token_bytes(16)
    con.execute("INSERT OR REPLACE INTO users VALUES(?,?,?,?)", (name, salt, _hash(password, salt), role))
    con.commit()


def verify(con, name, password):
    row = con.execute("SELECT salt, hash, role FROM users WHERE name=?", (name,)).fetchone()
    if row and hmac.compare_digest(_hash(password, row[0]), row[1]):
        return row[2]
    return None


def log(con, user, event, detail=None):
    prev = (con.execute("SELECT digest FROM audit ORDER BY id DESC LIMIT 1").fetchone() or ["0"])[0]
    ts, body = _now(), json.dumps(detail or {}, sort_keys=True)
    digest = hashlib.sha256(f"{prev}|{ts}|{user}|{event}|{body}".encode()).hexdigest()
    con.execute("INSERT INTO audit(ts,user,event,detail,prev,digest) VALUES(?,?,?,?,?,?)",
                (ts, user, event, body, prev, digest))
    con.commit()


def verify_chain(con):
    prev = "0"
    for ts, user, event, detail, p, digest in con.execute(
            "SELECT ts,user,event,detail,prev,digest FROM audit ORDER BY id"):
        if p != prev or hashlib.sha256(f"{p}|{ts}|{user}|{event}|{detail}".encode()).hexdigest() != digest:
            return False
        prev = digest
    return True


def record_action(con, user, role, complaint_id, risk, decision, note):
    if role not in ("officer", "manager"):
        raise PermissionError("Only officers and managers may record decisions.")
    if decision not in ("Accept", "Override"):
        raise ValueError("Decision must be Accept or Override.")
    if decision == "Override" and not note.strip():
        raise ValueError("An override needs a reason.")
    con.execute("INSERT INTO actions(ts,user,complaint_id,risk,decision,note,outcome) VALUES(?,?,?,?,?,?,?)",
                (_now(), user, complaint_id, float(risk), decision, note[:500], None))
    con.commit()
    log(con, user, "decision", {"complaint_id": complaint_id, "decision": decision})


def record_outcome(con, user, role, action_id, outcome):
    if role not in ("officer", "manager"):
        raise PermissionError("Only officers and managers may record outcomes.")
    con.execute("UPDATE actions SET outcome=? WHERE id=?", (outcome[:200], int(action_id)))
    con.commit()
    log(con, user, "outcome", {"action_id": int(action_id), "outcome": outcome[:200]})
