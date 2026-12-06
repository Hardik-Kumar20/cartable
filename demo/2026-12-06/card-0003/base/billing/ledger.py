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
    provider_account TEXT NOT NULL,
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
        # fetchall() finishes the statement, so no read transaction stays open
        # on this connection (it would stop a later BEGIN IMMEDIATE from waiting).
        rows = self._db().execute(
            "SELECT balance_cents FROM accounts WHERE id = ?", (account_id,)
        ).fetchall()
        if not rows:
            raise UnknownAccount(account_id)
        return rows[0][0]

    def journal_has(self, event_id):
        """True if an entry for this event is already in the journal."""
        return bool(self._db().execute(
            "SELECT 1 FROM entries WHERE event_id = ?", (event_id,)
        ).fetchall())

    def apply(self, account_id, amount_cents, event_type, provider_account, event_id):
        """Add amount_cents (negative for a debit) and journal it."""
        with self._transaction() as db:
            cur = db.execute(
                "UPDATE accounts SET balance_cents = balance_cents + ? WHERE id = ?",
                (amount_cents, account_id),
            )
            if cur.rowcount == 0:
                raise UnknownAccount(account_id)
            db.execute(
                "INSERT INTO entries"
                " (account_id, amount_cents, event_type, provider_account, event_id, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (account_id, amount_cents, event_type, provider_account, event_id, time.time()),
            )
