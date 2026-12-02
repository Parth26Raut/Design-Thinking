"""Observational screens. No inference of intent. Unavailable evidence contributes no points."""

from math import log, sqrt
import numpy as np

WEIGHTS = {"reversal": 25, "expiry": 20, "churning": 20, "book": 20, "volatility": 15}


def z(value, history):
    if len(history) < 20 or value is None or any(x is None for x in history[-20:]):
        return None
    mean = np.mean(history[-20:])
    sd = np.std(history[-20:], ddof=1)
    return float((value - mean) / sd) if sd > 1e-10 else None


def max_pain(chain):
    strikes = sorted({o["strike"] for o in chain if o.get("oi") is not None})
    if not strikes or not any((o.get("oi") or 0) > 0 for o in chain):
        return None
    return min(
        strikes,
        key=lambda s: sum(
            (o.get("oi") or 0)
            * max((s - o["strike"]) * (1 if o["kind"] == "CE" else -1), 0)
            for o in chain
        ),
    )


def scan(
    bars, daily, options, observations, symbol, interval, aligned=True, full_chain=None
):
    alerts = []

    def add(key, ts, detail, contract="Spot"):
        alerts.append(
            dict(
                type=key, time=ts, detail=detail, contract=contract, points=WEIGHTS[key]
            )
        )

    returns = [None] + [log(b["close"] / a["close"]) for a, b in zip(bars, bars[1:])]
    volumes = [b.get("volume") for b in bars]
    for i in range(21, len(bars) - 1):
        vz = z(volumes[i], volumes[i - 20 : i])
        rz = z(returns[i], returns[i - 20 : i])
        if vz is None or rz is None or min(vz, rz) <= 2.5:
            continue
        threshold = (bars[i]["close"] + bars[i - 1]["close"]) / 2
        for following in bars[i + 1 : i + 4]:
            if following["close"] <= threshold:
                add(
                    "reversal",
                    following["time"],
                    f"Volume {vz:.1f}σ and return {rz:.1f}σ at {bars[i]['time']}. At least half the spike reversed within three bars.",
                )
                break
    closes = [b["close"] for b in daily]
    rv = (
        np.std(np.diff(np.log(closes[-21:])), ddof=1) * sqrt(252)
        if len(closes) >= 21
        else None
    )
    chain = options if full_chain is None else full_chain
    pain = max_pain(chain)
    oi_rows = [o for o in chain if o.get("oi")]
    wall = max(oi_rows, key=lambda o: o["oi"])["strike"] if oi_rows else None
    latest = bars[-1]
    for o in options if aligned else []:
        strike = o["strike"]
        contract = f"{symbol} {strike:g} {o['kind']}"
        samples = observations.get(o["id"], [])
        for i, s in enumerate(samples):
            if s["time"] < bars[0]["time"] or s["time"] > o["time"]:
                continue
            ts = s["time"]
            if i >= 20:
                prior = samples[i - 20 : i]
                vz = z(s.get("vol_delta"), [v.get("vol_delta") for v in prior])
                oi = s.get("oi")
                prev = prior[-1].get("oi")
                if (
                    vz is not None
                    and vz > 2.5
                    and oi is not None
                    and prev is not None
                    and abs(oi - prev)
                    <= 0.01 * max(1, s["vol_delta"] * s.get("minutes", 1))
                ):
                    add(
                        "churning",
                        ts,
                        f"Interval volume {vz:.1f}σ above baseline. Net OI change {oi - prev:+g} versus {s['vol_delta'] * s.get('minutes', 1):g} interval volume.",
                        contract,
                    )
            bid, ask = s.get("bid"), s.get("ask")
            mid = (bid + ask) / 2 if bid and ask and ask >= bid else None
            spot = s.get("spot")
            far = spot and (strike / spot - 1) * (1 if o["kind"] == "CE" else -1) > 0.02
            imbalance = s.get("imbalance")
            prev = samples[i - 1].get("imbalance") if i else None
            wide = far and mid and (ask - bid) / mid > 0.02
            jump = (
                imbalance is not None
                and prev is not None
                and abs(imbalance) > 0.8
                and abs(imbalance - prev) > 0.5
            )
            if wide or jump:
                explanation = (
                    f"Far-OTM spread {(ask - bid) / mid:.1%} of mid."
                    if wide
                    else f"Five-level depth imbalance moved from {prev:+.2f} to {imbalance:+.2f}."
                )
                add("book", ts, explanation, contract)
        if rv and o.get("iv") and o["iv"] / rv > 1.5:
            add(
                "volatility",
                o["time"],
                f"IV {o['iv']:.1%} is {o['iv'] / rv:.2f}× 20-session realised volatility. Premium is sensitive to IV normalisation.",
                contract,
            )
    if (
        aligned
        and interval != "1d"
        and chain
        and latest["time"][:10] == chain[0]["expiry"]
    ):
        grid = 100 if symbol != "NIFTY" else 50
        for b in bars[-4:]:
            if b["time"][:10] != chain[0]["expiry"]:
                continue
            body = max(abs(b["close"] - b["open"]), b["close"] * 0.00005)
            wick = max(
                b["high"] - max(b["open"], b["close"]),
                min(b["open"], b["close"]) - b["low"],
            )
            nearest = round(b["close"] / grid) * grid
            if (
                wick / body > 3
                and min(abs(b["close"] - nearest), abs(b["close"] - (wall or nearest)))
                <= b["close"] * 0.0005
            ):
                add(
                    "expiry",
                    b["time"],
                    f"Expiry wick/body {wick / body:.1f} near a round strike or observed OI wall.",
                )
        if pain and abs(latest["close"] / pain - 1) > 0.01:
            add(
                "expiry",
                latest["time"],
                f"Spot deviates {abs(latest['close'] / pain - 1):.1%} from sampled-chain max pain {pain:g}.",
            )
    cutoff = bars[-min(3, len(bars))]["time"]
    alerts.sort(key=lambda a: a["time"], reverse=True)
    active = [a for a in alerts if a["time"] >= cutoff]
    score = sum(WEIGHTS[k] for k in {a["type"] for a in active})
    return dict(
        score=score,
        classification="Normal"
        if score == 0
        else "Watchlist"
        if score < 40
        else "Elevated Anomaly"
        if score < 70
        else "High Manipulation Risk",
        alerts=alerts[:400],
        active=active[:100],
        rv=rv,
        max_pain=pain if aligned else None,
        coverage=dict(
            spot_volume=any(v for v in volumes),
            daily_rv=rv is not None,
            comparable_chain=aligned and bool(options),
            oi_baseline=aligned and any(len(v) >= 21 for v in observations.values()),
            depth=aligned and any(o.get("depth", {}).get("buy") for o in options),
        ),
    )
