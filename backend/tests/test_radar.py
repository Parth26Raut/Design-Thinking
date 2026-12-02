from copy import deepcopy
import pytest
from app.providers import Demo
from app.radar import scan, z, max_pain, WEIGHTS


def fixture():
    d = Demo()
    bars = deepcopy(d.candles("NIFTY", "5m"))
    daily = d.candles("NIFTY", "1d")[:-1]
    opts, obs = d.chain("NIFTY", d.quote("NIFTY")["spot"])
    return bars, daily, opts, obs


@pytest.mark.parametrize("key", list(WEIGHTS))
def test_deterministic_detectors(key):
    r = scan(*fixture(), "NIFTY", "5m")
    assert any(a["type"] == key for a in r["active"])
    assert r["score"] == 100


def test_prior_windows_only():
    b, d, o, s = fixture()
    assert not any(
        a["type"] == "reversal"
        for a in scan(b[:46], d, [], {}, "NIFTY", "5m")["alerts"]
    )
    confirmed = scan(b[:47], d, [], {}, "NIFTY", "5m")["alerts"]
    assert any(
        x["time"] == b[46]["time"] and x["type"] == "reversal" for x in confirmed
    )


def test_incompatible_chain_excluded():
    b, d, o, s = fixture()
    r = scan(b, d, o, s, "NIFTY", "5m", False)
    assert {a["type"] for a in r["alerts"]} == {"reversal"}
    assert r["max_pain"] is None and not r["coverage"]["comparable_chain"]


def test_no_volume_no_spike():
    b, d, o, s = fixture()
    for bar in b:
        bar["volume"] = 0
    r = scan(b, [], [], {}, "NIFTY", "5m")
    assert r["score"] == 0 and r["rv"] is None
    assert not r["coverage"]["spot_volume"]


def test_non_expiry_disables_wick():
    b, d, o, s = fixture()
    r = scan(b, d, [{**x, "expiry": "2030-01-01"} for x in o], s, "NIFTY", "5m")
    assert "expiry" not in {a["type"] for a in r["alerts"]}


def test_churn_requires_flat_oi():
    b, d, o, s = fixture()
    opt = next(x for x in o if x["strike"] == 24500)
    obs = deepcopy(s[opt["id"]])
    obs[-1]["oi"] += 2000
    r = scan(b, d, [opt], {opt["id"]: obs}, "NIFTY", "5m")
    assert "churning" not in {a["type"] for a in r["alerts"]}


def test_strike_scope_preserves_chain_pain():
    b, d, o, s = fixture()
    out = scan(b, d, [o[0]], s, "NIFTY", "5m", True, o)
    assert out["max_pain"] == max_pain(o)


def test_spread_only_and_imbalance_only():
    b, d, o, s = fixture()
    r = scan(b, d, o, s, "NIFTY", "5m")
    details = [a["detail"] for a in r["alerts"] if a["type"] == "book"]
    assert any("Far-OTM" in x for x in details)
    assert any("imbalance moved" in x for x in details)


def test_no_variance_or_baseline():
    assert z(8, [5] * 20) is None and z(8, list(range(19))) is None
    assert max_pain([]) is None
