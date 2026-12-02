import os
from datetime import datetime
from threading import RLock
from time import monotonic
from typing import Protocol
from .providers import Angel, Yahoo, Demo, KEYS, MINUTES, now, session
from .public_chain import ExchangeChain
from .radar import scan


class SpotProvider(Protocol):
    name: str

    def quote(self, symbol: str) -> dict: ...
    def candles(self, symbol: str, interval: str) -> list: ...


class ChainProvider(Protocol):
    name: str

    def chain(self, symbol: str, spot: float) -> tuple[list, dict]: ...


class MarketDataService:
    def __init__(self):
        self.angel = Angel()
        self.yahoo = Yahoo()
        self.demo = Demo()
        self.public = ExchangeChain()
        self.cache = {}
        self.samples = {}
        self.lock = RLock()

    @property
    def configured(self):
        return all(os.getenv(k) for k in KEYS)

    @property
    def offline(self):
        return os.getenv("MARKET_MODE", "auto").lower() == "offline"

    def status(self):
        return dict(
            mode="offline" if self.offline else "auto",
            smartapi_configured=self.configured,
            smartapi_authenticated=bool(
                self.angel.client and self.angel.auth_date == now().date()
            ),
            public_chain=os.getenv("PUBLIC_CHAIN_ENABLED", "true").lower() == "true",
            polling_seconds=15,
            workspace="Single local profile",
        )

    def fetch(self, provider, method, key, args, ttl):
        cache_key = (provider.name, method, *key)
        with self.lock:
            if len(self.cache) > 256:
                self.cache.pop(next(iter(self.cache)))
            value = self.cache.get(cache_key)
            if value and value[0] > monotonic():
                if value[1] is None:
                    raise ValueError("Provider cooling down")
                return value[1]
            try:
                result = getattr(provider, method)(*args)
            except Exception:
                self.cache[cache_key] = (monotonic() + 120, None)
                raise ValueError("Source unavailable") from None
            self.cache[cache_key] = (monotonic() + ttl, result)
            return result

    def providers(self, live=False):
        if self.offline:
            return [self.demo]
        return (
            [self.angel] if self.configured and (not live or session(now())) else []
        ) + [self.yahoo, self.demo]

    def quote(self, symbol):
        for p in self.providers(True):
            try:
                return self.fetch(
                    p, "quote", (symbol,), (symbol,), 15 if p.name == "Angel" else 60
                )
            except ValueError:
                continue
        raise RuntimeError("No quote")

    def candles(self, symbol, interval):
        for p in self.providers():
            try:
                rows = self.fetch(
                    p,
                    "candles",
                    (symbol, interval),
                    (symbol, interval),
                    60 if interval != "1d" else 1800,
                )
                return p.name, rows
            except ValueError:
                continue
        raise RuntimeError("No history")

    def history_range(self, symbol, interval, start, end):
        for p in self.providers():
            try:
                rows = self.fetch(
                    p,
                    "history_range",
                    (symbol, interval, start, end),
                    (symbol, interval, start, end),
                    300,
                )
                return p.name, rows
            except ValueError:
                continue
        raise ValueError("No provider covers the requested dates")

    def chain(self, symbol, quote):
        providers = []
        if quote["source"] == "Angel":
            providers.append(self.angel)
        if (
            not self.offline
            and quote["source"] != "Demo"
            and self.status()["public_chain"]
            and session(now())
        ):
            providers.append(self.public)
        providers.append(self.demo)
        for p in providers:
            try:
                # Demo contracts always use the replay's own spot and clock.
                s = self.demo.quote(symbol)["spot"] if p is self.demo else quote["spot"]
                opts, obs = self.fetch(
                    p, "chain", (symbol,), (symbol, s), 15 if p is self.angel else 180
                )
            except ValueError:
                continue
            if p is not self.demo:
                with self.lock:
                    self.record(symbol, p.name, opts, s)
                    obs = {
                        o["id"]: list(self.samples.get((symbol, p.name, o["id"]), []))
                        for o in opts
                    }
            return p.name, opts, obs
        raise RuntimeError("No chain")

    def record(self, symbol, source, opts, spot):
        for o in opts:
            key = (symbol, source, o["id"])
            seq = self.samples.setdefault(key, [])
            if seq and seq[-1]["time"] >= o["time"]:
                continue
            if seq and seq[-1]["time"][:10] != o["time"][:10]:
                seq.clear()
            prev = seq[-1] if seq else {}
            v = o.get("volume")
            pv = prev.get("volume")
            gap = (
                (
                    datetime.fromisoformat(o["time"])
                    - datetime.fromisoformat(prev["time"])
                ).total_seconds()
                if prev
                else 0
            )
            bid = sum(b.get("quantity", 0) for b in o["depth"].get("buy", [])[:5])
            ask = sum(b.get("quantity", 0) for b in o["depth"].get("sell", [])[:5])
            # Normalize volume to units/minute, and never bridge long gaps in sampling.
            rate = (
                (v - pv) * 60 / gap
                if v is not None and pv is not None and v >= pv and 0 < gap <= 240
                else None
            )
            seq.append(
                dict(
                    time=o["time"],
                    volume=v,
                    vol_delta=rate,
                    oi=o.get("oi"),
                    bid=o.get("bid"),
                    ask=o.get("ask"),
                    spot=spot,
                    imbalance=(bid - ask) / (bid + ask) if bid + ask else None,
                    minutes=gap / 60,
                )
            )
            del seq[:-120]
        if len(self.samples) > 1000:
            active = {(symbol, source, o["id"]) for o in opts}
            for key in list(self.samples):
                if key not in active and len(self.samples) > 800:
                    del self.samples[key]

    def snapshot(self, symbol, interval="5m", strike=None, kind=None):
        quote = self.quote(symbol)
        cs, opts, obs = self.chain(symbol, quote)
        hs, bars = self.candles(symbol, interval)
        ds, daily = self.candles(symbol, "1d")
        contract_ts = datetime.fromisoformat(opts[0]["time"])
        bar_ts = datetime.fromisoformat(bars[-1]["time"])
        aligned = (
            (cs == "Demo") == (hs == "Demo")
            and abs((contract_ts - bar_ts).total_seconds())
            <= max(MINUTES[interval] * 60, 300)
            and contract_ts.date() == bar_ts.date()
        )
        daily = (
            [r for r in daily if r["time"][:10] < bars[-1]["time"][:10]]
            if (hs == "Demo") == (ds == "Demo")
            else []
        )
        selected = (
            opts
            if strike is None
            else [
                o
                for o in opts
                if o["strike"] == strike and (not kind or o["kind"] == kind)
            ]
        )
        radar = scan(
            bars,
            daily,
            selected,
            {o["id"]: obs.get(o["id"], []) for o in selected},
            symbol,
            interval,
            aligned,
            opts,
        )
        contract_quote = self.demo.quote(symbol) if cs == "Demo" else quote
        return dict(
            symbol=symbol,
            interval=interval,
            quote=quote,
            contract_quote=contract_quote,
            history_source=hs,
            chain_source=cs,
            daily_source=ds,
            bars=bars,
            options=opts,
            radar=radar,
        )
