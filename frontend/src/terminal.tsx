import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowRight, AlertTriangle, ScanLine } from "lucide-react";
import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  ReferenceDot,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  useAction,
  useData,
  post,
  indices,
  Snapshot,
  Result,
  Source,
  Diagnostic,
  Alert,
  IndexName,
  clock,
  stamp,
  money,
  num,
} from "./data";
import { Head, Panel, Badge, Loading, Err, Stat, Curve, Score } from "./ui";

const charges = {
  brokerage: 20,
  sell_stt: 0.0015,
  exercise_stt: 0.0015,
  exchange: 0.0003553,
  sebi: 0.000001,
  gst: 0.18,
  stamp: 0.00003,
  slippage: 0.1,
};
const chargeLabels: Record<string, string> = {
  brokerage: "Brokerage (₹ / entry)",
  sell_stt: "Sell STT fraction",
  exercise_stt: "Exercise STT fraction",
  exchange: "Exchange fee fraction",
  sebi: "SEBI fee fraction",
  gst: "GST fraction",
  stamp: "Stamp fraction",
  slippage: "Entry slippage (points)",
};
function N({
  label,
  v,
  set,
  min = 0,
  optional = false,
  read = false,
  step = "any",
}: {
  label: string;
  v: string | number;
  set?: (x: string) => void;
  min?: number;
  optional?: boolean;
  read?: boolean;
  step?: string;
}) {
  return (
    <label className="field">
      {label}
      <input
        type="number"
        value={v}
        min={min}
        step={step}
        required={!optional}
        readOnly={read}
        onChange={(e) => set?.(e.target.value)}
        placeholder={optional ? "Undeclared" : ""}
      />
    </label>
  );
}
export function TradeLab() {
  const [symbol, sym] = useState("NIFTY"),
    [mode, setMode] = useState("Feed"),
    [side, sideSet] = useState("Long"),
    [kind, kindSet] = useState("CE"),
    [contract, choose] = useState("");
  const [form, setForm] = useState({
    spot: "24500",
    strike: "24500",
    premium: "115",
    lot_size: "65",
    lots: "1",
    days: "7",
    iv: "20",
    rate: "6.5",
    dividend: "0",
    capital: "100000",
    loss_limit: "5000",
  });
  const [verifiedLot, setVerifiedLot] = useState("");
  useEffect(() => setVerifiedLot(""), [symbol, contract]);
  const [fees, setFees] = useState<Record<string, number>>(charges),
    [r, show] = useState<{
      value: Result;
      source: Source;
      title: string;
      spotSource: Source;
    } | null>(null);
  const change = (k: keyof typeof form, v: string) =>
    setForm((f) => ({ ...f, [k]: v }));
  const idx = symbol === "Custom" ? "NIFTY" : symbol;
  const snap = useData<Snapshot>("/surveillance?symbol=" + idx, 30000);
  const diag = useData<Diagnostic>("/behaviour");
  const a = useAction();
  const d = snap.data,
    feed = mode === "Feed" && symbol !== "Custom";
  const options = (d?.options || [])
    .filter((o) => o.kind === kind)
    .sort((a, b) => a.strike - b.strike);
  const opt =
    options.find((o) => o.id === contract) ||
    options.reduce<(typeof options)[number] | undefined>(
      (best, o) =>
        !best ||
        Math.abs(o.strike - (d?.contract_quote.spot || 0)) <
          Math.abs(best.strike - (d?.contract_quote.spot || 0))
          ? o
          : best,
      undefined,
    );
  const s = feed && d ? d.contract_quote.spot : form.spot,
    k = feed && opt ? opt.strike : form.strike,
    p = feed && opt ? opt.premium : form.premium;
  const lot = feed ? opt?.lot_size || verifiedLot : form.lot_size;
  const days =
    feed && opt
      ? Math.max(
          0,
          (Date.parse(opt.expiry + "T15:30:00+05:30") - Date.parse(opt.time)) /
            86400000,
        )
      : Number(form.days);
  const iv = feed && opt?.iv ? opt.iv * 100 : form.iv;
  const source: Source = feed && d ? d.chain_source : "Manual";
  function analyze() {
    return a.run(async () => {
      const flags = (diag.data?.answers || []).flatMap((yes, i) =>
        yes ? [i] : [],
      );
      const value = await post<Result>("/risk/evaluate", {
        symbol,
        side,
        kind,
        spot: +s,
        strike: +k,
        premium: +p,
        lot_size: +lot,
        lots: +form.lots,
        days,
        iv: +iv / 100,
        rate: +form.rate / 100,
        dividend: +form.dividend / 100,
        capital: form.capital === "" ? null : +form.capital,
        loss_limit: form.loss_limit === "" ? null : +form.loss_limit,
        behaviour: flags,
        origin: source === "Exchange" || source === "Yahoo" ? "Public" : source,
        charges: fees,
      });
      show({
        value,
        source,
        spotSource: feed && d ? d.contract_quote.source : "Manual",
        title:
          symbol +
          " · " +
          side +
          " " +
          num(+k, 0) +
          " " +
          kind +
          " · " +
          value.units +
          " units",
      });
    });
  }
  return (
    <>
      <Head
        k="Position modelling"
        title="Options Trade Lab"
        sub="Build one position and inspect the rupee downside before considering the upside."
      />
      <div className="labgrid">
        <Panel title="Position builder" caption="Cash-settled at expiry">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void analyze();
            }}
          >
            <div className="formgrid">
              <label className="field">
                Underlying
                <select
                  value={symbol}
                  onChange={(e) => {
                    sym(e.target.value);
                    choose("");
                    setFees((f) => ({
                      ...f,
                      exchange:
                        e.target.value === "SENSEX" ? 0.000325 : 0.0003553,
                    }));
                    if (e.target.value === "Custom") setMode("Manual");
                  }}
                >
                  {[...indices, "Custom"].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                Input mode
                <select value={mode} onChange={(e) => setMode(e.target.value)}>
                  <option disabled={symbol === "Custom"}>Feed</option>
                  <option>Manual</option>
                </select>
              </label>
              <label className="field">
                Direction
                <select value={side} onChange={(e) => sideSet(e.target.value)}>
                  <option>Long</option>
                  <option>Short</option>
                </select>
              </label>
              <label className="field">
                Option type
                <select
                  value={kind}
                  onChange={(e) => {
                    kindSet(e.target.value);
                    choose("");
                  }}
                >
                  <option value="CE">Call (CE)</option>
                  <option value="PE">Put (PE)</option>
                </select>
              </label>
            </div>
            {feed &&
              (!d ? (
                <Loading error={snap.error} />
              ) : (
                <div className="sourcebox">
                  <span>
                    Model spot <Badge s={d.contract_quote.source} />
                  </span>
                  <small>{stamp(d.contract_quote.time)}</small>
                  <span>
                    Chain <Badge s={d.chain_source} />
                  </span>
                  {opt && (
                    <small>
                      {stamp(opt.time)} · Expiry {opt.expiry}
                    </small>
                  )}
                </div>
              ))}
            {!feed && <Badge s="Manual" />}
            <div className="formgrid">
              <N
                label="Spot price (₹)"
                read={feed}
                v={s}
                set={(v) => change("spot", v)}
                min={0.01}
              />
              {feed ? (
                <label className="field">
                  Strike (₹)
                  <select
                    value={opt?.id || ""}
                    onChange={(e) => choose(e.target.value)}
                  >
                    {options.map((o) => (
                      <option value={o.id} key={o.id}>
                        {num(o.strike, 0)}
                      </option>
                    ))}
                  </select>
                </label>
              ) : (
                <N
                  label="Strike (₹)"
                  v={k}
                  set={(v) => change("strike", v)}
                  min={0.01}
                />
              )}
              <N
                label="Premium (₹)"
                read={feed}
                v={p}
                set={(v) => change("premium", v)}
                min={0.01}
              />
              <N
                label={
                  feed && !opt?.lot_size
                    ? "Lot size · verify manually"
                    : "Lot size"
                }
                read={!!(feed && opt?.lot_size)}
                v={lot}
                set={(v) => (feed ? setVerifiedLot(v) : change("lot_size", v))}
                min={1}
                step="1"
              />
              <N
                label="Number of lots"
                v={form.lots}
                set={(v) => change("lots", v)}
                step="1"
                min={1}
              />
              <N
                label="Days to expiry"
                read={feed}
                v={feed ? Number(days.toFixed(4)) : form.days}
                set={(v) => change("days", v)}
              />
              <N
                label="Available capital (₹)"
                optional
                v={form.capital}
                set={(v) => change("capital", v)}
                min={1}
              />
              <N
                label="Loss limit (₹)"
                optional
                v={form.loss_limit}
                set={(v) => change("loss_limit", v)}
              />
            </div>
            <details>
              <summary>Volatility, carry & charges</summary>
              <div className="formgrid">
                <N
                  label="Annual IV (%)"
                  read={!!(feed && opt?.iv)}
                  v={iv}
                  set={(v) => change("iv", v)}
                  min={0.02}
                />
                <N
                  label="Risk-free rate (%)"
                  v={form.rate}
                  set={(v) => change("rate", v)}
                  min={-10}
                />
                <N
                  label="Dividend yield (%)"
                  v={form.dividend}
                  set={(v) => change("dividend", v)}
                />
                {Object.entries(fees).map(([key, v]) => (
                  <N
                    key={key}
                    label={chargeLabels[key]}
                    v={v}
                    set={(x) => setFees((f) => ({ ...f, [key]: Number(x) }))}
                  />
                ))}
              </div>
            </details>
            <p className="muted">
              {diag.data?.answers
                ? diag.data.answers.filter(Boolean).length +
                  " behavioural triggers included."
                : "No decision check recorded."}{" "}
              <Link to="/behavioural-check">Review ↗</Link>
            </p>
            <Err text={a.error} />
            <button
              className="primary full"
              disabled={a.busy || (feed && (!d || !opt))}
            >
              {a.busy ? "Analysing…" : "Analyse & save position"}{" "}
              <ArrowRight size={16} />
            </button>
          </form>
        </Panel>
        <div>
          {r ? (
            <TradeResult {...r} />
          ) : (
            <section className="waiting">
              <div className="waitingicon">
                <Activity size={40} />
              </div>
              <h2>Your downside, in rupees.</h2>
              <p>
                Analyse a position to see its payoff curve, cost breakdown and
                strike-level anomaly check.
              </p>
              <div className="exampleformula">
                Net P&L = gross payoff − charges
              </div>
            </section>
          )}
        </div>
      </div>
    </>
  );
}
function TradeResult({
  value: r,
  source,
  spotSource,
  title,
}: {
  value: Result;
  source: Source;
  spotSource: Source;
  title: string;
}) {
  return (
    <>
      <Panel title="Analysis result" caption={title}>
        <Badge s={source} />
        {spotSource !== source && <Badge s={spotSource} />}
        <Score score={r.score} band={r.classification + " position risk"} />
        <div className="stats compact">
          <Stat
            label="Maximum loss"
            value={r.max_loss === null ? "Unlimited" : money(r.max_loss)}
          />
          <Stat
            label="Maximum gain"
            value={r.max_gain === null ? "Unlimited" : money(r.max_gain)}
          />
          <Stat
            label="Break-even"
            value={r.breakeven === null ? "Unreachable" : money(r.breakeven, 2)}
          />
        </div>
        <h3>Expiry payoff</h3>
        <Curve data={r.curve} />
      </Panel>
      {r.radar ? (
        <Panel title="Surveillance cross-check">
          <Badge s={r.radar.source} />
          {r.radar.chain_source !== r.radar.source && (
            <Badge s={r.radar.chain_source} />
          )}
          <div className={r.radar.active.length ? "warning" : "message"}>
            <ScanLine size={18} />
            {r.radar.classification} · {r.radar.score}/100 ·{" "}
            {r.radar.active.length} active flags
          </div>
          {r.radar.active.slice(0, 3).map((x, i) => (
            <p key={i}>
              {x.contract} · {x.detail}
            </p>
          ))}
          {!r.radar.strike_covered && (
            <p>
              Selected contract unavailable. Only underlying evidence applies.
            </p>
          )}
          <Link to="/surveillance">Inspect radar ↗</Link>
        </Panel>
      ) : (
        <p className="message">
          Custom underlying · market surveillance unavailable.
        </p>
      )}
      <Panel title="Five-scenario stress matrix">
        <table>
          <thead>
            <tr>
              <th>Spot move</th>
              <th>Expiry spot</th>
              <th>Net P&L</th>
            </tr>
          </thead>
          <tbody>
            {r.scenarios.map((s) => (
              <tr key={s.move}>
                <td>{num(s.move * 100)}%</td>
                <td>{money(s.spot, 2)}</td>
                <td className={s.pnl < 0 ? "negative" : "positive"}>
                  {money(s.pnl, 2)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
      <Panel title="Model details">
        <details>
          <summary>Risk rule contributions</summary>
          {r.rules.map((x) => (
            <div className="detailrow" key={x.id}>
              <span>{x.label}</span>
              <b>
                {x.points}/{x.weight}
              </b>
            </div>
          ))}
        </details>
        <details>
          <summary>Costs at unchanged expiry spot</summary>
          {Object.entries(r.costs).map(([k, v]) => (
            <div className="detailrow" key={k}>
              <span>{k.toUpperCase()}</span>
              <b>{money(v, 2)}</b>
            </div>
          ))}
        </details>
        <details>
          <summary>Black–Scholes pricer & Greeks</summary>
          <p>
            Per long option unit. Theta per calendar day, vega and rho per
            percentage point. At expiry sensitivities are unavailable.
          </p>
          {Object.entries(r.greeks).map(([k, v]) => (
            <div className="detailrow" key={k}>
              <span>
                {k === "parity_error" ? "Put–call parity residual" : k}
              </span>
              <b>{num(v, 6)}</b>
            </div>
          ))}
        </details>
      </Panel>
    </>
  );
}
const types: Record<string, string> = {
  reversal: "Spike & reversal",
  expiry: "Expiry distortion",
  churning: "Volume / OI divergence",
  book: "Spread & depth",
  volatility: "IV inflation",
};
function CandleGlyph({
  x = 0,
  y = 0,
  width = 0,
  height = 0,
  payload,
}: {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  payload?: { high: number; low: number; open: number; close: number };
}) {
  if (!payload) return null;
  const { high, low, open, close } = payload;
  const priceY = (price: number) =>
    y + (height * (high - price)) / (high - low || 1);
  const center = x + width / 2,
    body = Math.min(7, Math.max(1, width * 0.7));
  const color = close >= open ? "#187456" : "#a4523d";
  return (
    <g data-candle="true">
      <line x1={center} x2={center} y1={y} y2={y + height} stroke={color} />
      <rect
        x={center - body / 2}
        y={Math.min(priceY(open), priceY(close))}
        width={body}
        height={Math.max(1, Math.abs(priceY(open) - priceY(close)))}
        fill={color}
      />
    </g>
  );
}
export function Surveillance() {
  const [symbol, setSymbol] = useState<IndexName>("NIFTY"),
    [interval, setInterval] = useState("5m"),
    [filter, setFilter] = useState("All"),
    [chosen, select] = useState<Alert | null>(null);
  const [capture, setCapture] = useState(""),
    [view, setView] = useState("Price line");
  const archive = useData<
    { id: string; market_time: string; source: string }[]
  >("/surveillance/replays?symbol=" + symbol + "&interval=" + interval, 15000);
  const { data: d, error } = useData<Snapshot>(
    capture
      ? "/surveillance/replays/" + capture
      : "/surveillance?symbol=" + symbol + "&interval=" + interval,
    capture ? 0 : 15000,
  );
  useEffect(() => {
    select(null);
  }, [symbol, interval, filter, capture]);
  const alerts = useMemo(
    () =>
      d?.radar.alerts.filter((a) => filter === "All" || a.type === filter) ||
      [],
    [d, filter],
  );
  const marks = useMemo(() => {
    if (!d) return [];
    return d.bars.map((b, i) => {
      const matches = alerts.filter(
        (a) =>
          a.time >= b.time && (!d.bars[i + 1] || a.time < d.bars[i + 1].time),
      );
      return {
        ...b,
        range: [b.low, b.high],
        alert: matches[0],
      };
    });
  }, [d, alerts]);
  return (
    <>
      <Head
        k="Market surveillance"
        title="Anomaly Radar"
        sub="Inspect statistical signals in spot prices, activity and the nearest-expiry option chain."
      />
      <div className="toolbar">
        <label>
          Underlying
          <select
            value={symbol}
            onChange={(e) => {
              setCapture("");
              setSymbol(e.target.value as IndexName);
            }}
          >
            {indices.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label>
          Bar interval
          <select
            value={interval}
            onChange={(e) => {
              setCapture("");
              setInterval(e.target.value);
            }}
          >
            {["1m", "5m", "15m", "1h", "1d"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label>
          Chart
          <select
            aria-label="Chart"
            value={view}
            onChange={(e) => setView(e.target.value)}
          >
            <option>Price line</option>
            <option>Candlesticks</option>
          </select>
        </label>
        <label>
          Observation
          <select value={capture} onChange={(e) => setCapture(e.target.value)}>
            <option value="">Latest feed</option>
            {archive.data?.map((e) => (
              <option key={e.id} value={e.id}>
                {stamp(e.market_time)} · {e.source}
              </option>
            ))}
          </select>
        </label>
        <label>
          Signal
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option>All</option>
            {Object.entries(types).map(([k, t]) => (
              <option value={k} key={k}>
                {t}
              </option>
            ))}
          </select>
        </label>
      </div>
      {!d ? (
        <Loading error={error} />
      ) : (
        <>
          {capture && (
            <div className="message">
              Historical replay · source labels describe the feeds at capture
              time.
            </div>
          )}
          <div className="radartop">
            <Panel
              title="Manipulation risk score"
              caption="Heuristic flags in the latest three bars"
            >
              <Score score={d.radar.score} band={d.radar.classification} />
              <p>
                Patterns alone cannot establish intent. Missing evidence can
                lower the score.
              </p>
            </Panel>
            <Panel title="Feed coverage">
              <div className="detailrow">
                Spot quote <Badge s={d.quote.source} />
              </div>
              <div className="detailrow">
                Chart history <Badge s={d.history_source} />
              </div>
              <div className="detailrow">
                Option chain <Badge s={d.chain_source} />
              </div>
              <small>Quote as of {stamp(d.quote.time)}</small>
            </Panel>
          </div>
          <Panel
            title={symbol + " · Price & volume"}
            caption="Click a highlighted observation or an alert to inspect its trigger."
          >
            <div className="chart radarplot">
              <ResponsiveContainer>
                <ComposedChart
                  data={marks}
                  margin={{ top: 12, left: 4, right: 15, bottom: 5 }}
                >
                  <CartesianGrid vertical={false} strokeDasharray="3 4" />
                  <XAxis
                    type="category"
                    dataKey="time"
                    ticks={marks
                      .filter(
                        (_, i) =>
                          i % Math.max(1, Math.floor(marks.length / 4)) === 0 ||
                          i === marks.length - 1,
                      )
                      .map((b) => b.time)}
                    tickFormatter={(v) =>
                      interval === "1d"
                        ? new Date(v).toLocaleDateString("en-IN", {
                            timeZone: "Asia/Kolkata",
                            month: "short",
                            day: "numeric",
                          })
                        : clock(new Date(v).toISOString())
                    }
                  />
                  <YAxis
                    yAxisId="p"
                    domain={["auto", "auto"]}
                    tickFormatter={(v) => num(v, 0)}
                    width={63}
                  />
                  <YAxis
                    hide
                    yAxisId="v"
                    domain={[0, (v: number) => Math.max(v * 4, 1)]}
                  />
                  <Tooltip labelFormatter={(v) => stamp(String(v))} />
                  <Bar
                    dataKey="volume"
                    isAnimationActive={false}
                    yAxisId="v"
                    fill="#94bda9"
                    name="Volume"
                  />
                  {view === "Candlesticks" ? (
                    <Bar
                      dataKey="range"
                      yAxisId="p"
                      name="Low / high (₹)"
                      shape={<CandleGlyph />}
                      isAnimationActive={false}
                    />
                  ) : (
                    <Area
                      type="linear"
                      yAxisId="p"
                      dataKey="close"
                      name="Close (₹)"
                      stroke="#11735b"
                      fill="#5da88c"
                      fillOpacity={0.1}
                      isAnimationActive={false}
                    />
                  )}{" "}
                  {marks
                    .filter((b) => b.alert)
                    .map((b) => (
                      <ReferenceDot
                        key={b.time}
                        yAxisId="p"
                        x={b.time}
                        y={b.close}
                        r={5}
                        fill="#dd8747"
                        stroke="white"
                        onClick={() => select(b.alert)}
                        style={{ cursor: "pointer" }}
                      />
                    ))}
                </ComposedChart>
              </ResponsiveContainer>
            </div>
            {chosen && (
              <div className="warning">
                <AlertTriangle size={18} />
                <div>
                  <b>
                    {chosen.contract} · {types[chosen.type]}
                  </b>
                  <p>
                    {chosen.detail} · {stamp(chosen.time)}
                  </p>
                </div>
              </div>
            )}
          </Panel>
          <div className="twocol">
            <Panel
              title="Alert feed"
              caption={alerts.length + " recent observations · newest first"}
            >
              <div className="feedlist">
                {alerts.map((a, i) => (
                  <button
                    key={i}
                    onClick={() => select(a)}
                    className={chosen === a ? "selected" : ""}
                  >
                    <small>
                      {stamp(a.time)} · {a.contract}
                    </small>
                    <b>{types[a.type]}</b>
                    <span>{a.detail}</span>
                  </button>
                ))}
                {!alerts.length && (
                  <p>No observations met the selected threshold.</p>
                )}
              </div>
            </Panel>
            <Panel title="Available evidence">
              <div className="detailrow">
                20-day realised volatility{" "}
                <b>{d.radar.rv === null ? "—" : num(d.radar.rv * 100) + "%"}</b>
              </div>
              <div className="detailrow">
                Sampled max pain <b>{money(d.radar.max_pain)}</b>
              </div>
              {Object.entries(d.radar.coverage).map(([k, v]) => (
                <div className="detailrow" key={k}>
                  {k.replaceAll("_", " ")}
                  <b>{v ? "Available" : "Unavailable"}</b>
                </div>
              ))}
              <p>
                Spot indices may report zero volume. Order-book and OI history
                require repeated observations of the same contract.
              </p>
            </Panel>
          </div>
          <Panel
            title="Nearest-expiry option chain"
            caption={d.options[0]?.expiry}
            action={<Badge s={d.chain_source} />}
          >
            <div className="scroll limit">
              <table>
                <thead>
                  <tr>
                    {[
                      "Strike",
                      "Type",
                      "Premium",
                      "Bid",
                      "Ask",
                      "Volume",
                      "OI",
                      "IV",
                      "Lot",
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {[...d.options]
                    .sort((a, b) => a.strike - b.strike)
                    .map((o) => (
                      <tr key={o.id}>
                        <td>{num(o.strike)}</td>
                        <td>{o.kind}</td>
                        <td>{money(o.premium, 2)}</td>
                        <td>{num(o.bid, 2)}</td>
                        <td>{num(o.ask, 2)}</td>
                        <td>{num(o.volume, 0)}</td>
                        <td>{num(o.oi, 0)}</td>
                        <td>{o.iv ? num(o.iv * 100) + "%" : "—"}</td>
                        <td>{o.lot_size || "—"}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      )}
    </>
  );
}
