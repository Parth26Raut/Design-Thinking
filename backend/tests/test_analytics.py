import pytest
from app.analytics import (
    Charges,
    Trade,
    net,
    evaluate,
    black_scholes,
    costs,
    band,
    RULES,
)
from pydantic import ValidationError

FREE = Charges(**dict.fromkeys(Charges.model_fields, 0))


def trade(**overrides):
    args = dict(
        spot=100,
        strike=100,
        premium=10,
        lot_size=10,
        lots=2,
        capital=100000,
        loss_limit=10000,
        charges=FREE,
    )
    return Trade(**{**args, **overrides})


@pytest.mark.parametrize(
    "side,kind,at0,at100,at150,loss,gain,be",
    [
        ("Long", "CE", -200, -200, 800, 200, None, 110),
        ("Short", "CE", 200, 200, -800, None, 200, 110),
        ("Long", "PE", 1800, -200, -200, 200, 1800, 90),
        ("Short", "PE", -1800, 200, 200, 1800, 200, 90),
    ],
)
def test_all_payoffs(side, kind, at0, at100, at150, loss, gain, be):
    t = trade(side=side, kind=kind)
    assert [net(t, x) for x in [0, 100, 150]] == [at0, at100, at150]
    result = evaluate(t)
    assert (result["max_loss"], result["max_gain"], result["breakeven"]) == (
        loss,
        gain,
        be,
    )
    assert len(result["scenarios"]) == 5
    assert net(t, be) == pytest.approx(0, abs=1e-10)


@pytest.mark.parametrize("side", ["Long", "Short"])
@pytest.mark.parametrize("kind", ["CE", "PE"])
def test_break_even_including_fees(side, kind):
    t = trade(side=side, kind=kind, charges=Charges())
    r = evaluate(t)
    assert net(t, r["breakeven"]) == pytest.approx(0, abs=1e-8)
    assert r["units"] == 20
    assert r["max_loss"] is None or r["max_loss"] >= 0


def test_unreachable_put_break_even():
    r = evaluate(trade(premium=140, kind="PE"))
    assert r["breakeven"] is None and r["max_gain"] == 0


def test_cost_components():
    t = trade(charges=Charges())
    c = costs(t, 120)
    assert c["stt"] == pytest.approx(0.0015 * 400)
    assert c["stamp"] == pytest.approx(0.00003 * 200)
    assert c["exchange"] == pytest.approx(0.0003553 * 200)
    assert c["gst"] == pytest.approx(0.18 * (20 + c["sebi"] + c["exchange"]))
    assert c["slippage"] == 2
    short = costs(trade(side="Short", charges=Charges()), 120)
    assert short["stt"] == pytest.approx(0.3) and short["stamp"] == 0


@pytest.mark.parametrize("k", ["CE", "PE"])
def test_greeks_against_finite_differences(k):
    def b(s=100, days=90, v=0.23, r=0.04):
        return black_scholes(s, 105, days, v, r, 0.02, k)

    def p(**kw):
        return b(**kw)["price"]

    g = b()
    h = 0.01
    assert g["parity_error"] == pytest.approx(0, abs=1e-11)
    assert g["delta"] == pytest.approx(
        (p(s=100 + h) - p(s=100 - h)) / (2 * h), rel=1e-6
    )
    assert g["gamma"] == pytest.approx(
        (p(s=100 + h) - 2 * p() + p(s=100 - h)) / h**2, rel=1e-6
    )
    assert g["vega"] == pytest.approx(
        (p(v=0.23001) - p(v=0.22999)) / 0.00002 / 100, rel=1e-6
    )
    assert g["rho"] == pytest.approx(
        (p(r=0.04001) - p(r=0.03999)) / 0.00002 / 100, rel=1e-6
    )
    assert g["theta"] == pytest.approx(
        (p(days=90 - h) - p(days=90 + h)) / (2 * h), rel=1e-6
    )


def test_expired():
    assert black_scholes(95, 100, 0, 0.2, 0.05, 0, "PE")["price"] == 5
    assert black_scholes(95, 100, 0, 0.2, 0.05, 0, "CE")["delta"] is None


@pytest.mark.parametrize(
    "rule,on,off",
    [
        ("absolute", {"lots": 300}, {"lots": 1}),
        ("capital", {"capital": 1000}, {"capital": 100000}),
        ("limit", {"loss_limit": 100}, {"loss_limit": 200}),
        ("asymmetry", {"strike": 130}, {"strike": 50}),
        ("expiry", {"days": 1}, {"days": 4}),
        ("iv", {"days": 365, "premium": 1}, {"days": 0}),
        ("tail", {"side": "Short"}, {"side": "Short", "kind": "PE"}),
        ("cost", {"charges": Charges()}, {"charges": FREE}),
        ("missing", {"capital": None}, {"capital": 10000}),
        ("behaviour", {"behaviour": [1]}, {"behaviour": []}),
    ],
)
def test_rule_thresholds(rule, on, off):
    def extract(changes):
        r = evaluate(trade(**changes))
        assert r["score"] == sum(x["points"] for x in r["rules"])
        return next(x for x in r["rules"] if x["id"] == rule)

    positive, negative = extract(on), extract(off)
    assert positive["active"] and positive["points"] == positive["weight"]
    assert not negative["active"] and negative["points"] == 0


def test_weights_and_class_ranges():
    assert sum(w for _, w, _ in RULES) == 100
    assert [band(v) for v in (0, 24, 25, 49, 50, 74, 75, 100)] == [
        "Low",
        "Low",
        "Moderate",
        "Moderate",
        "High",
        "High",
        "Severe",
        "Severe",
    ]


@pytest.mark.parametrize(
    "kw",
    [
        {"iv": 0},
        {"spot": float("nan")},
        {"lots": 0},
        {"lot_size": 1.5},
        {"loss_limit": -1},
    ],
)
def test_invalid_trade(kw):
    with pytest.raises(ValidationError):
        trade(**kw)
