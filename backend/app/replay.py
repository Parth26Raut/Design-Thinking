"""Retain a bounded set of timestamped radar captures for evidence-preserving replay."""

import hashlib, json, zlib
from .store import db, one, many
from .providers import now


async def record(snapshot):
    key = "|".join(
        [
            snapshot["symbol"],
            snapshot["interval"],
            snapshot["history_source"],
            snapshot["chain_source"],
            snapshot["bars"][-1]["time"],
            snapshot["quote"]["time"],
            max(o["time"] for o in snapshot["options"]),
        ]
    )
    identity = hashlib.sha256(key.encode()).hexdigest()[:24]
    async with db() as c:
        await c.execute("BEGIN IMMEDIATE")
        if await one(c, "SELECT 1 FROM captures WHERE id=?", (identity,)):
            return
        await c.execute(
            "INSERT INTO captures VALUES(?,?,?,?,?,?,?)",
            (
                identity,
                snapshot["symbol"],
                snapshot["interval"],
                now().isoformat(),
                snapshot["bars"][-1]["time"],
                snapshot["history_source"],
                zlib.compress(json.dumps(snapshot, separators=(",", ":")).encode(), 3),
            ),
        )
        await c.execute(
            "DELETE FROM captures WHERE symbol=? AND interval=? AND id NOT IN (SELECT id FROM captures WHERE symbol=? AND interval=? ORDER BY captured DESC LIMIT 96)",
            (snapshot["symbol"], snapshot["interval"]) * 2,
        )
        await c.commit()


async def listing(symbol, interval):
    async with db() as c:
        return await many(
            c,
            "SELECT id,captured,market_time,source FROM captures WHERE symbol=? AND interval=? ORDER BY captured DESC LIMIT 96",
            (symbol, interval),
        )


async def restore(key):
    async with db() as c:
        row = await one(c, "SELECT payload FROM captures WHERE id=?", (key,))
    return json.loads(zlib.decompress(row["payload"])) if row else None
