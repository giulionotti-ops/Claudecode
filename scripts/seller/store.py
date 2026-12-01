"""SQLite store of issued keys, one per Stripe checkout session."""
import sqlite3
import threading
import time


class Store:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.lock = threading.RLock()
        self.db.execute("CREATE TABLE IF NOT EXISTS keys (session_id TEXT PRIMARY KEY, key TEXT NOT NULL, key_id TEXT NOT NULL,"
                        " edition TEXT NOT NULL, email TEXT, created REAL NOT NULL, revoked INTEGER NOT NULL DEFAULT 0)")

    def get(self, session_id: str):
        with self.lock:
            r = self.db.execute("SELECT session_id,key,key_id,edition,email,created,revoked FROM keys WHERE session_id=?", (session_id,)).fetchone()
        return dict(zip(("session_id", "key", "key_id", "edition", "email", "created", "revoked"), r)) if r else None

    def issue_once(self, session_id: str, edition: str, email: str, make) -> dict:
        """The stored row for the session, creating it with make() -> (key, key_id) only the first time."""
        with self.lock:
            row = self.get(session_id)
            if row:
                return row
            key, kid = make()
            self.db.execute("INSERT INTO keys VALUES (?,?,?,?,?,?,0)", (session_id, key, kid, edition, email, time.time()))
            return self.get(session_id)

    def revoke(self, ident: str) -> int:
        """Revoke by full key, key id or session id. Returns rows changed."""
        with self.lock:
            return self.db.execute("UPDATE keys SET revoked=1 WHERE session_id=? OR key=? OR key_id=?", (ident, ident, ident)).rowcount

    def revoked_ids(self) -> list:
        with self.lock:
            return [r[0] for r in self.db.execute("SELECT key_id FROM keys WHERE revoked=1 ORDER BY created")]

    def all(self) -> list:
        with self.lock:
            return [dict(zip(("session_id", "key_id", "edition", "email", "revoked"), r)) for r in
                    self.db.execute("SELECT session_id,key_id,edition,email,revoked FROM keys ORDER BY created")]
