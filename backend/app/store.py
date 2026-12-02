import os
from pathlib import Path
from contextlib import asynccontextmanager
import aiosqlite

ROOT = Path(__file__).resolve().parents[2]


@asynccontextmanager
async def db():
    path = os.getenv("RISKWISE_DB") or str(ROOT / "riskwise.sqlite")
    async with aiosqlite.connect(path, timeout=10) as c:
        c.row_factory = aiosqlite.Row
        await c.execute("PRAGMA foreign_keys=ON")
        yield c


async def initialize():
    async with db() as c:
        await c.execute("PRAGMA journal_mode=WAL")
        await c.executescript("""
        CREATE TABLE IF NOT EXISTS captures(id TEXT PRIMARY KEY,symbol TEXT,interval TEXT,captured TEXT,market_time TEXT,source TEXT,payload BLOB NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_captures ON captures(symbol,interval,captured);
        CREATE TABLE IF NOT EXISTS analyses(id INTEGER PRIMARY KEY,at TEXT NOT NULL,symbol TEXT,side TEXT,kind TEXT,score INTEGER,classification TEXT,loss REAL,origin TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS diagnostic(id INTEGER PRIMARY KEY CHECK(id=1), answers TEXT, at TEXT);
        CREATE TABLE IF NOT EXISTS cohorts(id TEXT PRIMARY KEY,arm TEXT NOT NULL,demo INTEGER NOT NULL,pre REAL,post REAL);
        CREATE TABLE IF NOT EXISTS quizzes(id TEXT PRIMARY KEY, items TEXT NOT NULL, post_items TEXT NOT NULL, stage TEXT NOT NULL, pre REAL,post REAL,participant TEXT UNIQUE REFERENCES cohorts(id));
        """)
        await c.commit()


async def one(c, sql, args=()):
    async with c.execute(sql, args) as cur:
        return await cur.fetchone()


async def many(c, sql, args=()):
    async with c.execute(sql, args) as cur:
        return [dict(r) for r in await cur.fetchall()]
