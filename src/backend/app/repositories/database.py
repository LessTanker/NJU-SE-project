"""SQLite schema and transaction boundary for the standalone market service."""

import sqlite3
from contextlib import closing, contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('buyer','admin')),
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','disabled')),
    initial INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS first_admin ON accounts(initial) WHERE initial = 1;
CREATE TABLE IF NOT EXISTS sessions (
    digest BLOB PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id)
);
CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,
    seller_id INTEGER NOT NULL REFERENCES accounts(id),
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    image TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    cents INTEGER NOT NULL CHECK(cents BETWEEN 0 AND 1000000)
);
"""


@contextmanager
def transaction(path, write):
    with closing(sqlite3.connect(path, timeout=15)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db


def initialize(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript(SCHEMA)
