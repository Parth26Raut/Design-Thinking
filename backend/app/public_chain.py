"""Exchange files are best-effort. Respect provider permissions and throttling."""

import csv, io, os, zipfile
from datetime import datetime, timedelta
import httpx
from .providers import now, timestamp


def number(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


class ExchangeChain:
    name = "Exchange"

    def chain(self, symbol, spot):
        with httpx.Client(
            timeout=5,
            follow_redirects=True,
            headers={"User-Agent": "RISKWISE/2.0 educational analytics"},
        ) as c:
            if symbol == "SENSEX":
                rows = self.bse(c)
            else:
                rows = self.nse(c, symbol)
        if not rows:
            raise ValueError("No public contracts")
        return sorted(rows, key=lambda x: abs(x["strike"] - spot))[:48], {}

    def nse(self, c, symbol):
        base = "https://www.nseindia.com/api/"
        res = c.get(base + "option-chain-contract-info", params={"symbol": symbol})
        res.raise_for_status()
        expiry = res.json()["expiryDates"][0]
        res = c.get(
            base + "option-chain-v3",
            params={"type": "Indices", "symbol": symbol, "expiry": expiry},
        )
        res.raise_for_status()
        records = res.json()["records"]
        ts = timestamp(records["timestamp"])
        exp = datetime.strptime(expiry, "%d-%b-%Y").date().isoformat()
        rows = []
        for item in records["data"]:
            if item.get("expiryDate", expiry) != expiry:
                continue
            for kind in ("CE", "PE"):
                o = item.get(kind, {})
                if not o.get("lastPrice"):
                    continue
                strike = float(item["strikePrice"])
                rows.append(
                    dict(
                        id=f"{symbol}:{exp}:{strike}:{kind}",
                        time=ts,
                        expiry=exp,
                        kind=kind,
                        strike=strike,
                        premium=float(o["lastPrice"]),
                        lot_size=o.get("marketLot"),
                        oi=o.get("openInterest"),
                        volume=o.get("totalTradedVolume"),
                        iv=(number(o.get("impliedVolatility")) or 0) / 100 or None,
                        bid=number(o.get("bidprice", o.get("bidPrice"))),
                        ask=number(o.get("askPrice")),
                        depth={},
                    )
                )
        return rows

    def bse(self, c):
        # Previous completed session. A deployment may supply a licensed mirror of the same UDiFF ZIP.
        date = now().date()
        if now().hour < 17:
            date -= timedelta(days=1)
        while date.weekday() > 4:
            date -= timedelta(days=1)
        template = (
            os.getenv("BSE_CHAIN_URL")
            or "https://www.bseindia.com/download/Bhavcopy/Derivative/BhavCopy_BSE_FO_0_0_0_{date}_F_0000.CSV.zip"
        )
        res = c.get(template.format(date=date.strftime("%Y%m%d")))
        res.raise_for_status()
        rows = []
        with zipfile.ZipFile(io.BytesIO(res.content)) as archive:
            entry = next(
                f
                for f in archive.infolist()
                if f.filename.lower().endswith(".csv") and f.file_size < 100_000_000
            )
            with archive.open(entry) as raw:
                for r in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")):
                    if r["TckrSymb"] != "SENSEX" or r["OptnTp"] not in ("CE", "PE"):
                        continue
                    if (number(r["ClsPric"]) or 0) <= 0 or r[
                        "XpryDt"
                    ] < now().date().isoformat():
                        continue
                    rows.append(
                        dict(
                            id=r["FinInstrmId"],
                            time=timestamp(r["TradDt"] + "T15:30:00"),
                            expiry=r["XpryDt"],
                            kind=r["OptnTp"],
                            strike=float(r["StrkPric"]),
                            premium=float(r["ClsPric"]),
                            lot_size=int(float(r["NewBrdLotQty"]))
                            if r.get("NewBrdLotQty")
                            else None,
                            oi=number(r.get("OpnIntrst")),
                            volume=number(r.get("TtlTradgVol")),
                            iv=None,
                            bid=None,
                            ask=None,
                            depth={},
                        )
                    )
        nearest = min(r["expiry"] for r in rows)
        return [r for r in rows if r["expiry"] == nearest]
