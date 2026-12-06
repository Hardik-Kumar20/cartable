"""Account balances and their journal, in SQLite."""

import os
import sqlite3
import time
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    balance_cents INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id TEXT NOT NULL REFERENCES accounts(id),
    amount_cents INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    event_id TEXT NOT NULL,
    created_at REAL NOT NULL
);
"""


class UnknownAccount(LookupError):
    pass


class Ledger:
    """One SQLite database. Each process opens its own connection."""

    def __init__(self, path):
        self.path = path
        self._conn = None
        self._pid = None

    def _db(self):
        if self._conn is None or self._pid != os.getpid():
            conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
            if self.path != ":memory:":
                conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(SCHEMA)
            self._conn, self._pid = conn, os.getpid()
        return self._conn

    @contextmanager
    def _transaction(self):
        db = self._db()
        db.execute("BEGIN IMMEDIATE")
        try:
            yield db
        except BaseException:
            db.execute("ROLLBACK")
            raise
        db.execute("COMMIT")

    def create_account(self, account_id):
        with self._transaction() as db:
            db.execute("INSERT OR IGNORE INTO accounts (id) VALUES (?)", (account_id,))

    def balance(self, account_id):
        row = self._db().execute(
            "SELECT balance_cents FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
        if row is None:
            raise UnknownAccount(account_id)
        return row[0]

    def apply(self, account_id, amount_cents, event_type, event_id):
        """Add amount_cents (negative for a debit) and journal it."""
        with self._transaction() as db:
            cur = db.execute(
                "UPDATE accounts SET balance_cents = balance_cents + ? WHERE id = ?",
                (amount_cents, account_id),
            )
            if cur.rowcount == 0:
                raise UnknownAccount(account_id)
            db.execute(
                "INSERT INTO entries (account_id, amount_cents, event_type, event_id, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (account_id, amount_cents, event_type, event_id, time.time()),
            )
