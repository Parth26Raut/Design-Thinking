"""Read-only market adapters. Every returned observation carries its exchange timestamp."""

import os
from datetime import datetime, timedelta, time
from functools import lru_cache
from math import isfinite
from time import monotonic, sleep
from zoneinfo import ZoneInfo
import httpx
import numpy as np
from scipy.optimize import brentq
from .analytics import black_scholes

IST = ZoneInfo("Asia/Kolkata")
SPECS = {
    "NIFTY": ("NSE", "99926000", "NFO", "^NSEI", 24500, 65, 50),
    "BANKNIFTY": ("NSE", "99926009", "NFO", "^NSEBANK", 53500, 30, 100),
    "SENSEX": ("BSE", "99919000", "BFO", "^BSESN", 80400, 20, 100),
}
MINUTES = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "1d": 1440}
PERIOD = {"1m": "5d", "5m": "5d", "15m": "1mo", "1h": "1mo", "1d": "6mo"}
ANGEL_INTERVAL = dict(
    zip(MINUTES, ["ONE_MINUTE", "FIVE_MINUTE", "FIFTEEN_MINUTE", "ONE_HOUR", "ONE_DAY"])
)
KEYS = ["ANGEL_API_KEY", "ANGEL_CLIENT_ID", "ANGEL_PIN", "ANGEL_TOTP_SECRET"]


def now():
    return datetime.now(IST)


def session(t):
    return t.weekday() < 5 and time(9, 15) <= t.time() <= time(15, 30)


def timestamp(value):
    if isinstance(value, datetime):
        d = value
    else:
        try:
            d = datetime.fromisoformat(str(value))
        except ValueError:
            d = datetime.strptime(str(value), "%d-%b-%Y %H:%M:%S")
    return (d.replace(tzinfo=IST) if d.tzinfo is None else d.astimezone(IST)).isoformat(
        timespec="seconds"
    )


def bar(ts, o, h, l, c, v):
    prices = list(map(float, (o, h, l, c)))
    if not all(isfinite(x) and x > 0 for x in prices):
        raise ValueError("Invalid OHLC")
    return dict(
        time=timestamp(ts),
        open=prices[0],
        high=prices[1],
        low=prices[2],
        close=prices[3],
        volume=float(v)
        if v is not None and isfinite(float(v)) and float(v) >= 0
        else None,
    )


def quote_from(b, source):
    return {**b, "source": source, "spot": b["close"], "depth": {"buy": [], "sell": []}}


class Demo:
    name = "Demo"

    def candles(self, symbol, interval):
        return demo_bars(symbol, interval)

    def history_range(self, symbol, interval, start, end):
        rows = [
            b
            for b in self.candles(symbol, interval)
            if str(start) <= b["time"][:10] <= str(end)
        ]
        if not rows:
            raise ValueError("Demo replay does not cover this date range")
        return rows

    def quote(self, symbol):
        return quote_from(self.candles(symbol, "5m")[-1], self.name)

    def chain(self, symbol, spot):
        return demo_chain(symbol, round(spot, 2))


@lru_cache(maxsize=20)
def demo_bars(symbol, interval):
    idx = list(SPECS).index(symbol)
    rng = np.random.default_rng(2026 + idx + 10 * list(MINUTES).index(interval))
    end = datetime(2026, 12, 3 if symbol == "SENSEX" else 1, 15, 15, tzinfo=IST)
    dates = []
    day = end.date()
    while len(dates) < 100:
        if day.weekday() < 5:
            start = datetime.combine(day, time(9, 15), IST)
            if interval == "1d":
                dates.append(start)
            else:
                slots = [
                    start + timedelta(minutes=n)
                    for n in range(0, 375, MINUTES[interval])
                ]
                dates.extend(reversed([d for d in slots if d <= end]))
        day -= timedelta(days=1)
    dates = list(reversed(dates[:100]))
    base = SPECS[symbol][4]
    closes = base * np.exp(
        np.cumsum(rng.normal(0.00003, 0.008 if interval == "1d" else 0.0006, 100))
    )
    closes *= base / closes[-1]
    vol = rng.integers(850, 1300, 100)
    for i in [45, 97]:
        closes[i] = closes[i - 1] * 1.014
        closes[i + 1] = closes[i - 1] * 1.001
        vol[i] = 6400
    rows = []
    for i, (ts, c, v) in enumerate(zip(dates, closes, vol)):
        o = closes[max(0, i - 1)]
        high = max(o, c) + base * 0.0005
        low = min(o, c) - base * 0.0004
        if i == 99:
            o = c * 0.99998
            high = c * 1.003
        rows.append(bar(ts, round(o, 2), round(high, 2), round(low, 2), round(c, 2), v))
    return rows


def demo_chain(symbol, spot):
    _, _, _, _, _, lot, step = SPECS[symbol]
    bars = demo_bars(symbol, "5m")
    ts = bars[-1]["time"]
    # BANKNIFTY sample is monthly. Other sample chains use an expiry-day tape.
    expiry = "2026-12-29" if symbol == "BANKNIFTY" else ts[:10]
    centre = round(spot / step) * step
    span = max(6, round(0.035 * spot / step))
    opts = []
    obs = {}
    for j in range(-span, span + 1):
        k = centre + j * step
        for kind in ("CE", "PE"):
            identity = f"{symbol}:{expiry}:{k}:{kind}"
            days = max(
                0.02,
                (
                    datetime.fromisoformat(expiry + "T15:30:00+05:30")
                    - datetime.fromisoformat(ts)
                ).total_seconds()
                / 86400,
            )
            p = round(
                max(
                    0.5, black_scholes(spot, k, days, 0.28, 0.065, 0, kind)["price"] + 2
                ),
                2,
            )
            bid = round(max(0.05, p * 0.98), 2)
            ask = round(p * 1.02, 2)
            oi = 10000 + int(30000 / (1 + abs(j)))
            depth = {
                side: [
                    dict(
                        price=round(max(0.05, price + direction * n * 0.05), 2),
                        quantity=100 + n * 10,
                    )
                    for n in range(5)
                ]
                for side, price, direction in [("buy", bid, -1), ("sell", ask, 1)]
            }
            row = dict(
                id=identity,
                strike=k,
                kind=kind,
                expiry=expiry,
                premium=p,
                lot_size=lot,
                time=ts,
                volume=14000,
                oi=oi,
                iv=0.32 if j == 0 else 0.18,
                bid=bid,
                ask=ask,
                depth=depth,
            )
            opts.append(row)
            obs[identity] = [
                dict(
                    time=b["time"],
                    oi=oi,
                    vol_delta=850 if i == 24 and j == 0 else 100 + (i * 13) % 37,
                    bid=bid,
                    ask=ask,
                    spot=b["close"],
                    imbalance=0.92 if i == 24 and j == 0 else 0.04,
                )
                for i, b in enumerate(bars[-25:])
            ]
    return opts, obs


class Yahoo:
    name = "Yahoo"

    def candles(self, symbol, interval):
        return self._read(symbol, interval, {"period": PERIOD[interval]})[-250:]

    def history_range(self, symbol, interval, start, end):
        return self._read(
            symbol, interval, {"start": str(start), "end": str(end + timedelta(days=1))}
        )

    def _read(self, symbol, interval, window):
        import yfinance as yf

        df = yf.Ticker(SPECS[symbol][3]).history(
            **window,
            interval={"1h": "60m"}.get(interval, interval),
            auto_adjust=False,
            timeout=5,
        )
        rows = [
            bar(t, r.Open, r.High, r.Low, r.Close, r.Volume)
            for t, r in df.dropna(subset=["Close", "Open", "High", "Low"]).iterrows()
        ]
        if not rows:
            raise ValueError("Empty history")
        return rows

    def quote(self, symbol):
        return quote_from(self.candles(symbol, "1m")[-1], self.name)


class Angel:
    name = "Angel"

    def __init__(self):
        self.client = None
        self.master = []
        self.master_at = 0
        self.last_request = 0
        self.auth_date = None

    def connect(self):
        if self.client and self.auth_date == now().date():
            return self.client
        import pyotp, logzero
        from SmartApi import SmartConnect

        # This SDK logs request headers on failure. Silence its logger before authentication.
        logzero.logger.disabled = True
        c = SmartConnect(api_key=os.environ[KEYS[0]], timeout=5)
        logzero.logger.disabled = True
        response = c.generateSession(
            os.environ[KEYS[1]],
            os.environ[KEYS[2]],
            pyotp.TOTP(os.environ[KEYS[3]]).now(),
        )
        if not response.get("status"):
            raise ValueError("Broker login unavailable")
        self.client = c
        self.auth_date = now().date()
        return c

    def request(self, method, *args):
        sleep(max(0, 1.05 - (monotonic() - self.last_request)))
        self.last_request = monotonic()
        res = getattr(self.connect(), method)(*args)
        if not res or not res.get("status"):
            if res and res.get("errorcode") in ("AG8001", "AG8002", "AB1010"):
                self.client = None
            raise ValueError("Broker data unavailable")
        return res["data"]

    def quote(self, symbol):
        ex, token, *_ = SPECS[symbol]
        q = self.request("getMarketData", "FULL", {ex: [token]})["fetched"][0]
        ts = timestamp(q["exchFeedTime"])
        age = (now() - datetime.fromisoformat(ts)).total_seconds()
        if not session(now()) or not -5 <= age <= 120:
            raise ValueError("Stale quote")
        return {
            **bar(ts, q["open"], q["high"], q["low"], q["ltp"], q.get("tradeVolume")),
            "source": self.name,
            "spot": float(q["ltp"]),
            "depth": q.get("depth") or {"buy": [], "sell": []},
        }

    def candles(self, symbol, interval):
        end = now()
        start = end - timedelta(
            days={"1d": 220, "1h": 35, "15m": 10, "5m": 5, "1m": 2}[interval]
        )
        return self._history(symbol, interval, start, end)[-250:]

    def history_range(self, symbol, interval, start, end):
        return self._history(
            symbol,
            interval,
            datetime.combine(start, time(9, 15), IST),
            datetime.combine(end, time(15, 30), IST),
        )

    def _history(self, symbol, interval, start, end):
        ex, token, *_ = SPECS[symbol]
        fmt = "%Y-%m-%d %H:%M"
        rows = self.request(
            "getCandleData",
            dict(
                exchange=ex,
                symboltoken=token,
                interval=ANGEL_INTERVAL[interval],
                fromdate=start.strftime(fmt),
                todate=end.strftime(fmt),
            ),
        )
        if not rows:
            raise ValueError("Empty history")
        return [bar(*r[:6]) for r in rows]

    def contracts(self, symbol):
        if not self.master or monotonic() - self.master_at > 21600:
            res = httpx.get(
                "https://margincalculator.angelone.in/OpenAPI_File/files/OpenAPIScripMaster.json",
                timeout=12,
            )
            res.raise_for_status()
            self.master = [
                r
                for r in res.json()
                if r["instrumenttype"] == "OPTIDX" and r["name"] in SPECS
            ]
            self.master_at = monotonic()
        rows = [
            (datetime.strptime(r["expiry"], "%d%b%Y").date(), r)
            for r in self.master
            if r["name"] == symbol and r["exch_seg"] == SPECS[symbol][2]
        ]
        expiry = min(d for d, r in rows if d >= now().date())
        return expiry, [r for d, r in rows if d == expiry]

    def chain(self, symbol, spot):
        expiry, rows = self.contracts(symbol)
        # Keep near-ATM resolution and sample both OTM wings within the quote batch.
        strikes = sorted({float(r["strike"]) / 100 for r in rows})
        near = sorted(strikes, key=lambda k: abs(k - spot))[:12]
        wings = [k for k in strikes if k not in near and abs(k / spot - 1) <= 0.045]
        slots = min(24 - len(near), len(wings))
        chosen = set(near) | {
            wings[i] for i in np.linspace(0, len(wings) - 1, slots, dtype=int)
        }
        by_token = {
            str(r["token"]): r for r in rows if float(r["strike"]) / 100 in chosen
        }
        by_token = dict(list(by_token.items())[:48])
        fetched = self.request(
            "getMarketData", "FULL", {SPECS[symbol][2]: list(by_token)}
        )["fetched"]
        out = []
        for q in fetched:
            r = by_token[str(q["symbolToken"])]
            ts = timestamp(q["exchFeedTime"])
            if not -5 <= (now() - datetime.fromisoformat(ts)).total_seconds() <= 120:
                continue
            k = float(r["strike"]) / 100
            p = float(q["ltp"])
            kind = r["symbol"][-2:]
            if p <= 0 or kind not in ("CE", "PE"):
                continue
            book = q.get("depth") or {}
            bids = book.get("buy") or []
            asks = book.get("sell") or []
            days = (
                datetime.combine(expiry, time(15, 30), IST) - datetime.fromisoformat(ts)
            ).total_seconds() / 86400
            try:
                iv = (
                    brentq(
                        lambda v: (
                            black_scholes(spot, k, days, v, 0.065, 0, kind)["price"] - p
                        ),
                        0.001,
                        5,
                    )
                    if days > 0
                    else None
                )
            except ValueError:
                iv = None
            out.append(
                dict(
                    id=str(r["token"]),
                    strike=k,
                    kind=kind,
                    expiry=str(expiry),
                    lot_size=int(r["lotsize"]),
                    premium=p,
                    volume=q.get("tradeVolume"),
                    oi=q.get("opnInterest"),
                    iv=iv,
                    time=ts,
                    bid=bids[0]["price"] if bids else None,
                    ask=asks[0]["price"] if asks else None,
                    depth=book,
                )
            )
        if not out:
            raise ValueError("Missing option quotes")
        return out, {}
