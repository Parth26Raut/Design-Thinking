from datetime import datetime
import pytest
from app.market import MarketDataService
from app.providers import IST, Angel, Demo, MINUTES
from app.public_chain import ExchangeChain
import httpx, io, zipfile


@pytest.mark.parametrize("symbol", ["NIFTY", "BANKNIFTY", "SENSEX"])
@pytest.mark.parametrize("interval", list(MINUTES))
def test_offline_contract(symbol, interval, monkeypatch):
    monkeypatch.setenv("MARKET_MODE", "offline")
    service = MarketDataService()
    d = service.snapshot(symbol, interval)
    assert d["quote"]["source"] == d["chain_source"] == d["history_source"] == "Demo"
    assert d["bars"] == sorted(d["bars"], key=lambda b: b["time"])
    for b in d["bars"]:
        assert (
            b["low"]
            <= min(b["open"], b["close"])
            <= max(b["open"], b["close"])
            <= b["high"]
        )
    assert len(d["options"][0]["depth"]["buy"]) == 5
    assert 0 <= d["radar"]["score"] <= 100


def test_provider_cache_and_cooldown(monkeypatch):
    monkeypatch.setenv("MARKET_MODE", "auto")
    monkeypatch.delenv("ANGEL_PIN", raising=False)
    service = MarketDataService()
    calls = []

    def fail(symbol):
        calls.append(symbol)
        raise RuntimeError("unavailable")

    monkeypatch.setattr(service.yahoo, "quote", fail)
    assert service.quote("NIFTY")["source"] == "Demo"
    assert service.quote("NIFTY")["source"] == "Demo" and calls == ["NIFTY"]


def test_mixed_fallback_model_quote(monkeypatch):
    monkeypatch.setenv("MARKET_MODE", "auto")
    monkeypatch.delenv("ANGEL_PIN", raising=False)
    monkeypatch.setenv("PUBLIC_CHAIN_ENABLED", "false")
    s = MarketDataService()
    monkeypatch.setattr(
        s.yahoo,
        "quote",
        lambda sym: {**Demo().quote(sym), "source": "Yahoo", "spot": 999},
    )
    monkeypatch.setattr(s.yahoo, "candles", Demo().candles)
    d = s.snapshot("NIFTY")
    assert d["quote"]["spot"] == 999 and d["contract_quote"]["source"] == "Demo"
    assert not d["radar"]["coverage"]["comparable_chain"]


def test_full_angel_normalisation(monkeypatch):
    import app.providers as p

    t = datetime(2026, 12, 1, 11, 0, tzinfo=IST)
    monkeypatch.setattr(p, "now", lambda: t)
    a = Angel()
    book = {
        "buy": [{"price": 12, "quantity": 5}] * 5,
        "sell": [{"price": 13, "quantity": 7}] * 5,
    }
    q = dict(
        symbolToken="10",
        exchFeedTime="01-Dec-2026 11:00:00",
        open=100,
        high=110,
        low=90,
        ltp=101,
        tradeVolume=42,
        opnInterest=19,
        depth=book,
    )
    calls = []

    def request(*args):
        calls.append(args)
        return {"fetched": [q]}

    monkeypatch.setattr(a, "request", request)
    assert a.quote("NIFTY")["spot"] == 101
    monkeypatch.setattr(
        a,
        "contracts",
        lambda symbol: (
            t.date(),
            [dict(token="10", strike="2450000", symbol="NIFTY24500CE", lotsize="65")],
        ),
    )
    rows, _ = a.chain("NIFTY", 24500)
    assert (
        rows[0]["strike"] == 24500
        and rows[0]["lot_size"] == 65
        and len(rows[0]["depth"]["sell"]) == 5
    )
    assert calls == [
        ("getMarketData", "FULL", {"NSE": ["99926000"]}),
        ("getMarketData", "FULL", {"NFO": ["10"]}),
    ]
    q["exchFeedTime"] = "01-Dec-2026 10:00:00"
    with pytest.raises(ValueError):
        a.quote("NIFTY")


def test_angel_history_arguments(monkeypatch):
    a = Angel()
    calls = []

    def request(*args):
        calls.append(args)
        return [["2026-12-01T10:00:00+05:30", 100, 102, 99, 101, 50]]

    monkeypatch.setattr(a, "request", request)
    assert a.candles("SENSEX", "15m")[0]["close"] == 101
    assert (
        calls[0][1]["exchange"] == "BSE" and calls[0][1]["interval"] == "FIFTEEN_MINUTE"
    )


def test_public_nse_parser():
    def handler(req):
        if "contract-info" in req.url.path:
            return httpx.Response(200, json={"expiryDates": ["01-Dec-2026"]})
        return httpx.Response(
            200,
            json={
                "records": {
                    "timestamp": "01-Dec-2026 11:00:00",
                    "data": [
                        {
                            "strikePrice": 24500,
                            "CE": {
                                "lastPrice": 100,
                                "bidprice": 99,
                                "askPrice": 101,
                                "impliedVolatility": 18,
                            },
                        }
                    ],
                }
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        row = ExchangeChain().nse(c, "NIFTY")[0]
    assert (
        row["iv"] == 0.18 and row["expiry"] == "2026-12-01" and row["lot_size"] is None
    )


def test_public_bse_parser(monkeypatch):
    monkeypatch.setattr(
        "app.public_chain.now", lambda: datetime(2026, 12, 1, 12, tzinfo=IST)
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(
            "file.csv",
            "TckrSymb,OptnTp,ClsPric,XpryDt,TradDt,FinInstrmId,StrkPric,NewBrdLotQty,OpnIntrst,TtlTradgVol\nSENSEX,PE,105,2026-12-03,2026-11-30,901,80400,20,1000,52\n",
        )
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, content=buf.getvalue())
        )
    ) as c:
        row = ExchangeChain().bse(c)[0]
    assert row["kind"] == "PE" and row["lot_size"] == 20 and row["volume"] == 52


def test_duplicate_snapshot_and_volume_rate():
    service = MarketDataService()
    row = dict(
        id="A",
        time="2026-12-01T10:00:00+05:30",
        volume=100,
        oi=200,
        bid=1,
        ask=2,
        depth={},
    )
    for _ in range(2):
        service.record("NIFTY", "Angel", [row], 100)
    service.record(
        "NIFTY",
        "Angel",
        [{**row, "time": "2026-12-01T10:00:30+05:30", "volume": 150}],
        100,
    )
    seq = service.samples[("NIFTY", "Angel", "A")]
    assert len(seq) == 2 and seq[1]["vol_delta"] == 100
