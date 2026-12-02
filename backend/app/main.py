import csv, io, json, os, random, secrets
from urllib.parse import urlsplit
from datetime import date
from fastapi import Request
from starlette.middleware.trustedhost import TrustedHostMiddleware
from . import replay
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field
from starlette.concurrency import run_in_threadpool
from .analytics import Trade, Strict, Index, Interval, RULES, evaluate
from .education import QUESTIONS, BEHAVIOUR, LESSONS
from .market import MarketDataService
from .providers import now
from .store import ROOT, db, one, many, initialize

load_dotenv(ROOT / ".env")
market = MarketDataService()


@asynccontextmanager
async def lifespan(app):
    await initialize()
    yield


app = FastAPI(
    title="RISKWISE v2.0",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[
        h.strip()
        for h in os.getenv("RISKWISE_HOSTS", "localhost,127.0.0.1,[::1]").split(",")
    ],
)


@app.middleware("http")
async def local_workspace(request: Request, call_next):
    origin = request.headers.get("origin")
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and origin
        and urlsplit(origin).hostname != request.url.hostname
    ):
        return Response("Cross-origin write rejected", status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


API = "/api/v1"


@app.get(API + "/status")
def status():
    return market.status()


@app.get(API + "/methodology")
def rules():
    return [dict(id=i, weight=w, label=l) for i, w, l in RULES]


@app.get(API + "/market/live")
def live(symbol: Index = "NIFTY"):
    return market.quote(symbol)


@app.get(API + "/market/history")
def history(
    symbol: Index = "NIFTY",
    interval: Interval = "5m",
    start: date | None = None,
    end: date | None = None,
):
    if (start is None) != (end is None):
        raise HTTPException(422, "Supply both start and end dates")
    if start is not None and end is not None:
        limit = 365 if interval == "1d" else 7
        if not 0 <= (end - start).days < limit:
            raise HTTPException(422, f"Select an inclusive window of 1–{limit} days")
        try:
            source, bars = market.history_range(symbol, interval, start, end)
        except ValueError:
            raise HTTPException(
                404, "No available data for the selected dates"
            ) from None
    else:
        source, bars = market.candles(symbol, interval)
    return dict(source=source, bars=bars)


@app.get(API + "/market/chain")
def chain(symbol: Index = "NIFTY"):
    source, rows, _ = market.chain(symbol, market.quote(symbol))
    return dict(source=source, options=rows)


@app.get(API + "/surveillance")
async def surveillance(
    symbol: Index = "NIFTY",
    interval: Interval = "5m",
    strike: float | None = Query(None, gt=0),
    kind: Literal["CE", "PE"] | None = None,
):
    result = await run_in_threadpool(market.snapshot, symbol, interval, strike, kind)
    if strike is None and kind is None:
        await replay.record(result)
    return result


@app.get(API + "/surveillance/replays")
async def replays(symbol: Index = "NIFTY", interval: Interval = "5m"):
    return await replay.listing(symbol, interval)


@app.get(API + "/surveillance/replays/{key}")
async def replay_capture(key: str):
    result = await replay.restore(key)
    if result is None:
        raise HTTPException(404, "Capture unavailable")
    return result


@app.post(API + "/risk/evaluate")
async def risk(t: Trade, save: bool = True):
    if any(i not in range(8) for i in t.behaviour):
        raise HTTPException(422, "Unknown behavioural trigger")
    result = evaluate(t)
    if t.symbol == "Custom":
        result["radar"] = None
    else:
        data = await run_in_threadpool(
            market.snapshot, t.symbol, "5m", t.strike, t.kind
        )
        result["radar"] = {
            **data["radar"],
            "source": data["history_source"],
            "chain_source": data["chain_source"],
            "strike_covered": any(
                o["strike"] == t.strike and o["kind"] == t.kind for o in data["options"]
            ),
        }
    if save:
        async with db() as c:
            await c.execute(
                "INSERT INTO analyses(at,symbol,side,kind,score,classification,loss,origin,payload) VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    now().isoformat(),
                    t.symbol,
                    t.side,
                    t.kind,
                    result["score"],
                    result["classification"],
                    result["max_loss"],
                    t.origin,
                    t.model_dump_json(),
                ),
            )
            await c.commit()
    return result


@app.get(API + "/dashboard")
async def dashboard():
    async with db() as c:
        history = await many(
            c,
            "SELECT id,at,symbol,side,kind,score,classification,loss,origin FROM analyses ORDER BY id DESC LIMIT 30",
        )
        mix = await many(
            c,
            "SELECT classification name,count(*) value FROM analyses GROUP BY classification",
        )
        summary = dict(
            await one(
                c,
                "SELECT count(*) total,avg(score) average,sum(loss IS NULL) unlimited,max(loss) largest FROM analyses",
            )
        )
        last = await one(c, "SELECT answers FROM diagnostic WHERE id=1")
        recent = await one(c, "SELECT payload FROM analyses ORDER BY id DESC LIMIT 1")
    t = (
        Trade.model_validate_json(recent["payload"])
        if recent
        else Trade(spot=24500, strike=24500, premium=115, lot_size=65)
    )
    from .analytics import net
    import numpy as np

    rng = np.random.default_rng(281)
    dt = t.days / 365
    terminal = t.spot * np.exp(
        (t.rate - t.dividend - t.iv * t.iv / 2) * dt
        + t.iv * np.sqrt(dt) * rng.standard_normal(1200)
    )
    pnl = [net(t, s) for s in terminal]
    counts, edges = np.histogram(pnl, bins=10)
    return dict(
        history=history,
        mix=mix,
        summary=summary,
        triggers=json.loads(last["answers"]) if last else [],
        distribution=[
            dict(lower=float(lo), upper=float(hi), value=int(n))
            for lo, hi, n in zip(edges, edges[1:], counts)
        ],
        distribution_trade=f"{t.symbol} {t.side} {t.strike:g} {t.kind}",
        example=not bool(recent),
    )


class Answers(Strict):
    answers: list[bool] = Field(min_length=8, max_length=8)


@app.get(API + "/behaviour")
async def behaviour():
    async with db() as c:
        last = await one(c, "SELECT * FROM diagnostic WHERE id=1")
    return dict(items=BEHAVIOUR, answers=json.loads(last["answers"]) if last else None)


@app.post(API + "/behaviour")
async def save_behaviour(form: Answers):
    async with db() as c:
        await c.execute(
            "INSERT INTO diagnostic VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET answers=excluded.answers,at=excluded.at",
            (json.dumps(form.answers), now().isoformat()),
        )
        await c.commit()
    return dict(feedback=[b[2] for b, a in zip(BEHAVIOUR, form.answers) if a])


class Start(Strict):
    participant: str | None = Field(None, max_length=50)


class Submission(Strict):
    stage: Literal["pre", "post"]
    answers: list[int] = Field(min_length=7, max_length=7)


def quiz_view(row, arm=None):
    stage = row["stage"]
    ids = json.loads(row["items"] if stage == "pre" else row["post_items"])
    return dict(
        id=row["id"],
        stage=stage,
        pre=row["pre"],
        post=row["post"],
        arm=arm,
        questions=[dict(prompt=QUESTIONS[i][0], choices=QUESTIONS[i][1]) for i in ids]
        if stage in ("pre", "post")
        else [],
        lessons=LESSONS if stage == "lesson" else [],
    )


@app.post(API + "/learn/start")
async def start(form: Start):
    async with db() as c:
        await c.execute("BEGIN IMMEDIATE")
        arm = None
        if form.participant:
            person = await one(
                c, "SELECT * FROM cohorts WHERE id=? AND demo=0", (form.participant,)
            )
            if not person:
                raise HTTPException(404, "Participant unavailable")
            arm = person["arm"]
            current = await one(
                c, "SELECT * FROM quizzes WHERE participant=?", (form.participant,)
            )
            if current:
                return quiz_view(current, arm)
        # Seven domains. Use two different questions per domain for paired assessments.
        pairs = [
            secrets.SystemRandom().sample(range(i, i + 3), 2) for i in range(0, 21, 3)
        ]
        pre = [p[0] for p in pairs]
        post = [p[1] for p in pairs]
        secrets.SystemRandom().shuffle(pre)
        secrets.SystemRandom().shuffle(post)
        key = uuid4().hex
        await c.execute(
            "INSERT INTO quizzes VALUES(?,?,?,'pre',NULL,NULL,?)",
            (key, json.dumps(pre), json.dumps(post), form.participant),
        )
        await c.commit()
        return quiz_view(await one(c, "SELECT * FROM quizzes WHERE id=?", (key,)), arm)


async def get_quiz(c, key):
    row = await one(
        c,
        "SELECT q.*,c.arm FROM quizzes q LEFT JOIN cohorts c ON q.participant=c.id WHERE q.id=?",
        (key,),
    )
    if not row:
        raise HTTPException(404, "Challenge unavailable")
    return row


@app.get(API + "/learn/{key}")
async def get_session(key: str):
    async with db() as c:
        row = await get_quiz(c, key)
        return quiz_view(row, row["arm"])


@app.post(API + "/learn/{key}/submit")
async def submit(key: str, form: Submission):
    if any(i not in range(3) for i in form.answers):
        raise HTTPException(422, "Unknown answer")
    async with db() as c:
        await c.execute("BEGIN IMMEDIATE")
        row = await get_quiz(c, key)
        if row["stage"] != form.stage:
            raise HTTPException(409, "This assessment has already advanced")
        pre = form.stage == "pre"
        ids = json.loads(row["items"] if pre else row["post_items"])
        score = round(
            100 * sum(QUESTIONS[i][2] == a for i, a in zip(ids, form.answers)) / 7, 2
        )
        stage = ("post" if row["arm"] == "Control" else "lesson") if pre else "complete"
        column = "pre" if pre else "post"
        await c.execute(
            f"UPDATE quizzes SET stage=?,{column}=? WHERE id=?", (stage, score, key)
        )
        if row["participant"]:
            await c.execute(
                f"UPDATE cohorts SET {column}=? WHERE id=?", (score, row["participant"])
            )
        await c.commit()
        return quiz_view(await get_quiz(c, key), row["arm"])


@app.post(API + "/learn/{key}/continue")
async def advance(key: str):
    async with db() as c:
        await c.execute("BEGIN IMMEDIATE")
        row = await get_quiz(c, key)
        if row["stage"] != "lesson":
            raise HTTPException(409, "No lesson is pending")
        await c.execute("UPDATE quizzes SET stage='post' WHERE id=?", (key,))
        await c.commit()
        return quiz_view(await get_quiz(c, key), row["arm"])


@app.post(API + "/research/enrol")
async def enrol():
    key = uuid4().hex[:16]
    arm = secrets.choice(["Control", "Intervention"])
    async with db() as c:
        await c.execute("INSERT INTO cohorts VALUES(?,?,0,NULL,NULL)", (key, arm))
        await c.commit()
    return dict(id=key, arm=arm)


@app.post(API + "/research/seed")
async def seed():
    rng = random.Random(212)
    rows = []
    for i in range(24):
        pre = rng.randint(1, 5)
        arm = "Control" if i % 2 == 0 else "Intervention"
        post = min(7, max(0, pre + rng.choice([-1, 0, 1]) + (0 if i % 2 == 0 else 2)))
        rows.append(
            (
                f"demo-{i + 1:02}",
                arm,
                1,
                round(100 * pre / 7, 2),
                round(100 * post / 7, 2),
            )
        )
    async with db() as c:
        await c.executemany("INSERT OR IGNORE INTO cohorts VALUES(?,?,?,?,?)", rows)
        await c.commit()
    return dict(demo_participants=24)


@app.get(API + "/research")
async def research(demo: bool = False):
    async with db() as c:
        rows = await many(
            c, "SELECT * FROM cohorts WHERE demo=? ORDER BY rowid DESC", (int(demo),)
        )
    means = {}
    completed = {}
    for arm in ["Control", "Intervention"]:
        gains = [
            r["post"] - r["pre"]
            for r in rows
            if r["arm"] == arm and r["post"] is not None and r["pre"] is not None
        ]
        means[arm] = sum(gains) / len(gains) if gains else None
        completed[arm] = len(gains)
    ate = (
        means["Intervention"] - means["Control"]
        if all(v is not None for v in means.values())
        else None
    )
    return dict(rows=rows, means=means, completed=completed, ate=ate)


@app.get(API + "/research/export.csv")
async def export(demo: bool = False):
    report = await research(demo)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["anonymous_id", "arm", "synthetic", "pre_pct", "post_pct", "change_pp"]
    )
    for r in report["rows"]:
        writer.writerow(
            [
                r["id"],
                r["arm"],
                bool(r["demo"]),
                r["pre"],
                r["post"],
                round(r["post"] - r["pre"], 2) if r["post"] is not None else "",
            ]
        )
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=riskwise-cohort.csv"},
    )


dist = ROOT / "frontend" / "dist"
if dist.is_dir():
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Unknown API route")
        return FileResponse(dist / ("mark.svg" if path == "mark.svg" else "index.html"))
