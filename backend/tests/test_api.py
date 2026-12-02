import csv, io
import pytest
from fastapi.testclient import TestClient
import app.main as m
from app.education import QUESTIONS
from app.market import MarketDataService


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MARKET_MODE", "offline")
    monkeypatch.setenv("RISKWISE_DB", str(tmp_path / "test.sqlite"))
    monkeypatch.setattr(m, "market", MarketDataService())
    with TestClient(m.app, base_url="http://localhost") as c:
        yield c


API = "/api/v1"


@pytest.mark.parametrize(
    "route",
    [
        "/market/live",
        "/market/history?interval=1d",
        "/market/chain",
        "/surveillance",
        "/status",
        "/methodology",
        "/dashboard",
        "/behaviour",
        "/research",
        "/research/export.csv",
        "/surveillance/replays",
    ],
)
def test_routes(client, route):
    assert client.get(API + route).status_code == 200


def test_validation_and_no_secrets(client, monkeypatch):
    monkeypatch.setenv("ANGEL_PIN", "secret-test-pin")
    assert "secret-test-pin" not in client.get(API + "/status").text
    assert client.get(API + "/market/live?symbol=BAD").status_code == 422
    assert client.get(API + "/market/history?interval=tick").status_code == 422
    assert client.post(API + "/risk/evaluate", json={}).status_code == 422
    assert client.get(API + "/orders").status_code == 404


def test_preview_and_save(client):
    data = dict(
        spot=24500, strike=24500, premium=120, side="Short", kind="CE", lot_size=65
    )
    d = client.post(API + "/risk/evaluate?save=false", json=data).json()
    assert (
        d["max_loss"] is None and d["radar"]["active"] and d["radar"]["strike_covered"]
    )
    assert client.get(API + "/dashboard").json()["summary"]["total"] == 0
    client.post(API + "/risk/evaluate", json=data).raise_for_status()
    dash = client.get(API + "/dashboard").json()
    assert (
        dash["summary"]["unlimited"] == 1
        and sum(b["value"] for b in dash["distribution"]) == 1200
    )
    assert (
        client.post(API + "/risk/evaluate", json={**data, "symbol": "Custom"}).json()[
            "radar"
        ]
        is None
    )
    assert (
        client.post(API + "/risk/evaluate", json={**data, "behaviour": [8]}).status_code
        == 422
    )


def test_behaviour(client):
    assert client.get(API + "/behaviour").json()["answers"] is None
    answers = [True, False] * 4
    assert (
        len(
            client.post(API + "/behaviour", json={"answers": answers}).json()[
                "feedback"
            ]
        )
        == 4
    )
    assert client.get(API + "/behaviour").json()["answers"] == answers
    assert client.get(API + "/dashboard").json()["triggers"] == answers
    assert client.post(API + "/behaviour", json={"answers": [True]}).status_code == 422


def test_research_seed_is_idempotent_and_separate(client):
    for _ in range(2):
        client.post(API + "/research/seed").raise_for_status()
    data = client.get(API + "/research?demo=true").json()
    assert len(data["rows"]) == 24
    assert data["ate"] == pytest.approx(
        data["means"]["Intervention"] - data["means"]["Control"]
    )
    assert not client.get(API + "/research").json()["rows"]
    rows = list(
        csv.DictReader(
            io.StringIO(client.get(API + "/research/export.csv?demo=true").text)
        )
    )
    assert len(rows) == 24 and rows[0]["synthetic"] == "True"


def answer(q, correct):
    key = {r[0]: r[2] for r in QUESTIONS}
    return [(key[i["prompt"]] + (0 if correct else 1)) % 3 for i in q["questions"]]


@pytest.mark.parametrize("arm", ["Control", "Intervention"])
def test_randomised_workflows(client, monkeypatch, arm):
    monkeypatch.setattr(m.secrets, "choice", lambda values: arm)
    person = client.post(API + "/research/enrol").json()
    begin = lambda: client.post(
        API + "/learn/start", json={"participant": person["id"]}
    ).json()
    q = begin()
    assert q["arm"] == arm and begin()["id"] == q["id"]
    path = API + "/learn/" + q["id"]
    assert client.get(path).json() == q
    payload = {"stage": "pre", "answers": answer(q, False)}
    nxt = client.post(path + "/submit", json=payload).json()
    assert (
        nxt["pre"] == 0
        and client.post(path + "/submit", json=payload).status_code == 409
    )
    if arm == "Intervention":
        assert nxt["stage"] == "lesson" and nxt["lessons"]
        nxt = client.post(path + "/continue").json()
    assert not nxt["lessons"] and nxt["stage"] == "post"
    assert not {x["prompt"] for x in nxt["questions"]} & {
        x["prompt"] for x in q["questions"]
    }
    assert client.post(path + "/continue").status_code == 409
    out = client.post(
        path + "/submit", json={"stage": "post", "answers": answer(nxt, True)}
    ).json()
    assert out["stage"] == "complete" and out["post"] == 100 and not out["questions"]
    report = client.get(API + "/research").json()
    assert report["rows"][0]["post"] == 100 and report["ate"] is None


def test_unknown_and_bad_session(client):
    assert client.get(API + "/learn/missing").status_code == 404
    assert (
        client.post(API + "/learn/start", json={"participant": "missing"}).status_code
        == 404
    )
    q = client.post(API + "/learn/start", json={}).json()
    assert (
        client.post(
            API + "/learn/" + q["id"] + "/submit",
            json={"stage": "pre", "answers": [10] * 7},
        ).status_code
        == 422
    )


def test_replay_capture(client):
    r = client.get(API + "/surveillance").json()
    client.get(API + "/surveillance")
    entries = client.get(API + "/surveillance/replays").json()
    assert len(entries) == 1
    assert client.get(API + "/surveillance/replays/" + entries[0]["id"]).json() == r
    assert client.get(API + "/surveillance/replays/missing").status_code == 404


def test_windowed_history(client):
    route = API + "/market/history?symbol=NIFTY&interval=5m"
    data = client.get(route + "&start=2026-12-01&end=2026-12-01").json()
    assert data["source"] == "Demo" and all(
        b["time"].startswith("2026-12-01") for b in data["bars"]
    )
    assert client.get(route + "&start=2026-12-01").status_code == 422
    assert client.get(route + "&start=2026-11-01&end=2026-12-01").status_code == 422
    assert client.get(route + "&start=2000-01-01&end=2000-01-02").status_code == 404


def test_browser_origin_checks(client):
    assert (
        client.post(
            API + "/research/enrol", headers={"Origin": "https://example.invalid"}
        ).status_code
        == 403
    )
    assert (
        client.get(API + "/status", headers={"Host": "unknown.invalid"}).status_code
        == 400
    )
