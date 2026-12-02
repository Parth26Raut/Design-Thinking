"""Single-leg, cash-settled European index options. Rates are fractions."""

from math import exp, log, sqrt
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from scipy.special import ndtr
import numpy as np

Index = Literal["NIFTY", "BANKNIFTY", "SENSEX"]
Interval = Literal["1m", "5m", "15m", "1h", "1d"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Charges(Strict):
    brokerage: float = Field(20, ge=0, le=10000)
    sell_stt: float = Field(0.0015, ge=0, le=0.1)
    exercise_stt: float = Field(0.0015, ge=0, le=0.1)
    exchange: float | None = Field(None, ge=0, le=0.1)
    sebi: float = Field(0.000001, ge=0, le=0.1)
    gst: float = Field(0.18, ge=0, le=0.5)
    stamp: float = Field(0.00003, ge=0, le=0.1)
    slippage: float = Field(
        0.1, ge=0, le=10000, description="Adverse entry points per unit"
    )


class Trade(Strict):
    symbol: Literal["NIFTY", "BANKNIFTY", "SENSEX", "Custom"] = "NIFTY"
    side: Literal["Long", "Short"] = "Long"
    kind: Literal["CE", "PE"] = "CE"
    spot: float = Field(gt=0, le=1e8)
    strike: float = Field(gt=0, le=1e8)
    premium: float = Field(gt=0, le=1e7)
    lot_size: int = Field(ge=1, le=100000)
    lots: int = Field(1, ge=1, le=10000)
    days: float = Field(7, ge=0, le=3650)
    iv: float = Field(0.2, gt=0.0001, le=5)
    rate: float = Field(0.065, ge=-0.1, le=0.5)
    dividend: float = Field(0, ge=0, le=0.5)
    capital: float | None = Field(None, gt=0, le=1e12)
    loss_limit: float | None = Field(None, ge=0, le=1e12)
    behaviour: list[int] = Field(default_factory=list, max_length=8)
    origin: Literal["Manual", "Angel", "Public", "Demo"] = "Manual"
    charges: Charges = Field(default_factory=Charges)


def black_scholes(s, k, days, v, r, q, kind):
    t = days / 365
    sign = 1 if kind == "CE" else -1
    if not t:
        return dict(
            price=max(sign * (s - k), 0),
            delta=None,
            gamma=None,
            theta=None,
            vega=None,
            rho=None,
            parity_error=0,
        )
    a, b = exp(-q * t), exp(-r * t)
    d1 = (log(s / k) + (r - q + v * v / 2) * t) / (v * sqrt(t))
    d2 = d1 - v * sqrt(t)
    pdf = exp(-d1 * d1 / 2) / sqrt(2 * np.pi)
    call, put = (
        s * a * ndtr(d1) - k * b * ndtr(d2),
        k * b * ndtr(-d2) - s * a * ndtr(-d1),
    )
    theta = -s * a * pdf * v / (2 * sqrt(t)) + sign * (
        q * s * a * ndtr(sign * d1) - r * k * b * ndtr(sign * d2)
    )
    return dict(
        price=call if sign == 1 else put,
        delta=sign * a * ndtr(sign * d1),
        gamma=a * pdf / (s * v * sqrt(t)),
        theta=theta / 365,
        vega=s * a * pdf * sqrt(t) / 100,
        rho=sign * k * t * b * ndtr(sign * d2) / 100,
        parity_error=call - put - (s * a - k * b),
    )


def costs(t, terminal):
    c = t.charges
    units = t.lot_size * t.lots
    value = t.premium * units
    long = t.side == "Long"
    intrinsic = max((terminal - t.strike) * (1 if t.kind == "CE" else -1), 0)
    exch = (
        c.exchange
        if c.exchange is not None
        else (0.000325 if t.symbol == "SENSEX" else 0.0003553)
    )
    exchange = value * exch
    sebi = value * c.sebi
    return dict(
        brokerage=c.brokerage,
        exchange=exchange,
        sebi=sebi,
        gst=(exchange + sebi + c.brokerage) * c.gst,
        stamp=value * c.stamp if long else 0,
        stt=intrinsic * units * c.exercise_stt if long else value * c.sell_stt,
        slippage=units * c.slippage,
    )


def net(t, s):
    intrinsic = max(0, (s - t.strike) * (1 if t.kind == "CE" else -1))
    return (1 if t.side == "Long" else -1) * (
        intrinsic - t.premium
    ) * t.lots * t.lot_size - sum(costs(t, s).values())


RULES = [
    ("absolute", 12, "Maximum loss exceeds ₹25,000"),
    ("capital", 16, "More than 5% of available capital is at risk"),
    ("limit", 16, "Declared loss limit is exceeded"),
    ("asymmetry", 8, "Loss in the ±10% stress band exceeds twice its upside"),
    ("expiry", 8, "Three days or less to expiry near the strike (within 2%)"),
    ("iv", 8, "A five-point IV move models over 10% of the premium"),
    ("tail", 14, "An uncovered short call has unbounded loss"),
    ("cost", 6, "Entry and settlement costs at spot exceed 3% of premium"),
    ("missing", 6, "Capital or personal loss limit is missing"),
    ("behaviour", 6, "At least one decision-check trigger was selected"),
]


def evaluate(t):
    long = t.side == "Long"
    call = t.kind == "CE"
    units = t.lot_size * t.lots
    flat = net(t, t.strike)
    zero = net(t, 0)
    loss = None if call and not long else max(0, -min(flat, zero))
    gain = None if call and long else max(0, max(flat, zero))
    slope = units * ((1 - t.charges.exercise_stt) if long else -1)
    intrinsic_be = -flat / slope
    be = t.strike + (1 if call else -1) * intrinsic_be
    if intrinsic_be < 0 or be < 0:
        be = None
    moves = [-0.10, -0.05, 0, 0.05, 0.10]
    scenarios = [
        dict(move=m, spot=t.spot * (1 + m), pnl=net(t, t.spot * (1 + m))) for m in moves
    ]
    values = [p["pnl"] for p in scenarios]
    # Include the kink if it lies inside the stress interval.
    if 0.9 * t.spot <= t.strike <= 1.1 * t.spot:
        values.append(flat)
    bs = black_scholes(t.spot, t.strike, t.days, t.iv, t.rate, t.dividend, t.kind)
    charges = costs(t, t.spot)
    flags = [
        loss is None or loss > 25000,
        t.capital is not None and (loss is None or loss > 0.05 * t.capital),
        t.loss_limit is not None and (loss is None or loss > t.loss_limit),
        max(0, -min(values)) > 2 * max(0, max(values)),
        t.days <= 3 and abs(t.strike / t.spot - 1) <= 0.020000001,
        abs(bs["vega"] or 0) * 5 > 0.1 * t.premium,
        not long and call,
        sum(charges.values()) > 0.03 * t.premium * units,
        t.capital is None or t.loss_limit is None,
        bool(t.behaviour),
    ]
    rules = [
        dict(id=key, weight=w, label=label, active=bool(flag), points=w if flag else 0)
        for (key, w, label), flag in zip(RULES, flags)
    ]
    score = sum(x["points"] for x in rules)
    xs = sorted(
        set(
            [
                *np.linspace(
                    min(t.spot, t.strike, be or t.spot) * 0.85,
                    max(t.spot, t.strike, be or t.spot) * 1.15,
                    81,
                ),
                t.strike,
                t.spot,
            ]
            + ([be] if be else [])
        )
    )
    return dict(
        score=score,
        classification=band(score),
        max_loss=loss,
        max_gain=gain,
        breakeven=be,
        costs=charges,
        scenarios=scenarios,
        curve=[dict(spot=x, pnl=net(t, x)) for x in xs],
        greeks=bs,
        rules=rules,
        units=units,
    )


def band(score):
    return (
        "Low"
        if score < 25
        else "Moderate"
        if score < 50
        else "High"
        if score < 75
        else "Severe"
    )
