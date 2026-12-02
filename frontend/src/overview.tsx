import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  BrainCircuit,
  ChartNoAxesCombined,
  FlaskConical,
  ScanLine,
  ShieldCheck,
} from "lucide-react";
import {
  useData,
  post,
  IndexName,
  indices,
  Quote,
  Snapshot,
  Result,
  money,
  num,
  clock,
  stamp,
  Source,
} from "./data";
import { Badge, Head, Panel, Stat, Loading, TileLink, Bars } from "./ui";
function TapeItem({ symbol }: { symbol: IndexName }) {
  const { data, error } = useData<Quote>(
    "/market/live?symbol=" + symbol,
    15000,
  );
  return (
    <div className="tapecell">
      <div>
        <b>
          {symbol === "NIFTY"
            ? "NIFTY 50"
            : symbol === "BANKNIFTY"
              ? "NIFTY BANK"
              : "SENSEX"}
        </b>
        <span>{symbol === "SENSEX" ? "BSE" : "NSE"}</span>
      </div>
      {data ? (
        <>
          <strong>{num(data.spot, 2)}</strong>
          <small>{clock(data.time)} IST</small>
          <Badge s={data.source} />
        </>
      ) : (
        <small>{error || "Loading quote…"}</small>
      )}
    </div>
  );
}
export function Tape() {
  return (
    <section className="tape">
      {indices.map((s) => (
        <TapeItem symbol={s} key={s} />
      ))}
    </section>
  );
}
function Preview() {
  const { data, error } = useData<Snapshot>(
    "/surveillance?symbol=NIFTY",
    30000,
  );
  const [state, setState] = useState<{ r?: Result; e?: string; key?: string }>(
    {},
  );
  const option = data?.options
    .filter((o) => o.kind === "CE" && o.lot_size)
    .sort(
      (a, b) =>
        Math.abs(a.strike - data.contract_quote.spot) -
        Math.abs(b.strike - data.contract_quote.spot),
    )[0];
  const key = [data?.quote.time, option?.time, option?.id].join("|");
  useEffect(() => {
    let cancelled = false;
    if (data && option) {
      post<Result>("/risk/evaluate?save=false", {
        symbol: "NIFTY",
        spot: data.contract_quote.spot,
        strike: option.strike,
        premium: option.premium,
        lot_size: option.lot_size,
        days: Math.max(
          0,
          (Date.parse(option.expiry + "T15:30:00+05:30") -
            Date.parse(option.time)) /
            86400000,
        ),
        capital: 100000,
        loss_limit: 2500,
        iv: option.iv || 0.2,
      })
        .then((r) => {
          if (!cancelled) setState({ r, key });
        })
        .catch((e) => {
          if (!cancelled) setState({ e: e.message });
        });
    }
    return () => {
      cancelled = true;
    };
  }, [key]);
  const r = state.key === key ? state.r : undefined;
  const points = r?.curve || [],
    min = Math.min(...points.map((p) => p.pnl)),
    max = Math.max(...points.map((p) => p.pnl));
  const px = (i: number) => 18 + (i * 340) / Math.max(1, points.length - 1);
  const sx = (s: number) =>
    18 +
    ((s - points[0].spot) * 340) /
      (points[points.length - 1].spot - points[0].spot);
  const py = (p: number) => 100 - ((p - min) * 82) / (max - min || 1);
  const line = points
    .map(
      (p, i) =>
        (i ? "L" : "M") + sx(p.spot).toFixed(2) + " " + py(p.pnl).toFixed(2),
    )
    .join(" ");
  return (
    <section className="terminalcard">
      <div className="cardcap">
        <span>
          <i /> CONTRACT PREVIEW
        </span>
        <ScanLine size={17} />
      </div>
      <div className="previewtitle">
        NIFTY <span>/</span> Long call
      </div>
      {data && option && r ? (
        <>
          <p className="contractmeta">
            ₹{num(option.strike, 0)} strike · {r.units} units
          </p>
          <div className="previewgraph">
            <svg
              viewBox="0 0 378 120"
              role="img"
              aria-label="Net expiry payoff curve with break-even line"
            >
              <defs>
                <pattern
                  id="grid"
                  width="34"
                  height="25"
                  patternUnits="userSpaceOnUse"
                >
                  <path
                    d="M34 0H0V25"
                    fill="none"
                    stroke="#a9d5b8"
                    strokeOpacity=".17"
                  />
                </pattern>
              </defs>
              <rect width="378" height="120" fill="url(#grid)" />
              <path
                d={"M0 " + py(0) + "H378"}
                stroke="#b5cebd"
                strokeDasharray="4 5"
              />
              <path d={line} stroke="#cdf895" strokeWidth="3" fill="none" />
              <circle
                cx={px(points.length - 1)}
                cy={py(points[points.length - 1].pnl)}
                r="4"
                fill="#d5ffa4"
              />
            </svg>
            <small>Net payoff at expiry</small>
          </div>
          <div className="previewmetrics">
            <div>
              <small>Maximum loss</small>
              <b>{money(r.max_loss)}</b>
            </div>
            <div>
              <small>Break-even</small>
              <b>{money(r.breakeven, 2)}</b>
            </div>
          </div>
          <div className="sourcepair">
            <Badge s={data.chain_source} />
            {data.contract_quote.source !== data.chain_source && (
              <Badge s={data.contract_quote.source} />
            )}
          </div>
        </>
      ) : (
        <Loading
          error={
            error ||
            state.e ||
            (data && !option
              ? "Lot size unavailable for this sample."
              : undefined)
          }
        />
      )}
    </section>
  );
}
export function Home() {
  return (
    <>
      <div className="homehero">
        <div className="herotext">
          <div className="eyebrow">
            <i /> PRE-TRADE INTELLIGENCE
          </div>
          <h1>
            Before you trade.
            <br />
            <em>
              Understand what
              <br className="xlbreak" /> you risk.
            </em>
          </h1>
          <p>
            Explore the downside of an options position, spot unusual market
            activity, and check what’s driving your decision.
          </p>
          <div className="actions">
            <Link className="primary" to="/trade-lab">
              <FlaskConical size={17} /> Open Trade Lab <ArrowRight size={15} />
            </Link>
            <Link className="secondary" to="/dashboard">
              Dashboard <ArrowUpRight size={16} />
            </Link>
          </div>
        </div>
        <Preview />
      </div>
      <div className="sectitle">
        <h2>Market snapshot</h2>
        <span className="micro">INDEX SPOT · IST</span>
      </div>
      <Tape />
      <div className="sectitle">
        <h2>Your risk workspace</h2>
      </div>
      <div className="featuregrid">
        {[
          {
            to: "/trade-lab",
            icon: ChartNoAxesCombined,
            title: "Model a position",
            text: "See the payoff curve, stress scenarios and cost-adjusted break-even.",
          },
          {
            to: "/surveillance",
            icon: ScanLine,
            title: "Scan for anomalies",
            text: "Inspect volume spikes, expiry wicks and option-chain signals.",
          },
          {
            to: "/behavioural-check",
            icon: BrainCircuit,
            title: "Check your decision",
            text: "Reflect on urgency, social tips and the capital you can afford to risk.",
          },
        ].map(({ to, icon: Icon, title, text }) => (
          <Link key={to} to={to} className="feature">
            <div>
              <span className="iconbox">
                <Icon size={21} />
              </span>
              <ArrowUpRight size={16} />
            </div>
            <h3>{title}</h3>
            <p>{text}</p>
          </Link>
        ))}
      </div>
      <div className="note">
        <ShieldCheck />
        <div>
          <b>What can you lose?</b>
          <p>
            A long option can expire worthless, costing the entire premium plus
            charges. An uncovered short call has unlimited theoretical loss.
            RISKWISE is an educational tool. SEBI has documented widespread
            losses among individual equity F&O traders.{" "}
            <Link to="/wealth-trap">Read the evidence ↗</Link>
          </p>
        </div>
      </div>
    </>
  );
}
type Dash = {
  history: {
    id: number;
    at: string;
    symbol: string;
    side: string;
    kind: string;
    score: number;
    classification: string;
    loss: number | null;
    origin: Source;
  }[];
  summary: {
    total: number;
    average: number | null;
    unlimited: number | null;
    largest: number | null;
  };
  mix: { name: string; value: number }[];
  triggers: boolean[];
  distribution: { lower: number; upper: number; value: number }[];
  example: boolean;
  distribution_trade: string;
};
export function Dashboard() {
  const { data: d, error } = useData<Dash>("/dashboard");
  return (
    <>
      <Head
        k="Risk intelligence"
        title="Dashboard"
        sub="Your saved analyses, downside exposure and decision patterns."
      >
        <Link className="primary" to="/trade-lab">
          New analysis <ArrowRight size={15} />
        </Link>
      </Head>
      <Tape />
      {!d ? (
        <Loading error={error} />
      ) : (
        <>
          <div className="stats">
            <Stat label="Positions analysed" value={d.summary.total} />
            <Stat label="Mean risk score" value={num(d.summary.average)} />
            <Stat
              label="Largest finite loss"
              value={money(d.summary.largest)}
            />
            <Stat
              label="Unbounded positions"
              value={d.summary.unlimited || 0}
            />
          </div>
          <div className="twocol">
            <Panel
              title="Risk classifications"
              caption="Saved analyses grouped by rule score."
            >
              {d.mix.length ? (
                <Bars data={d.mix} />
              ) : (
                <div className="empty">
                  Your first analysis will appear here.
                </div>
              )}
            </Panel>
            <Panel
              title="Simulated P&L distribution"
              caption={
                (d.example ? "Example · " : "Latest position · ") +
                d.distribution_trade +
                " · 1,200 terminal draws"
              }
            >
              <Badge s="Demo" />
              <Bars
                data={d.distribution.map((v) => ({
                  name: num(v.lower / 1000, 1) + "k",
                  value: v.value,
                }))}
              />
              <small>Horizontal axis shows lower P&L bin edge in rupees.</small>
            </Panel>
          </div>
          <Panel
            title="Behavioural triggers"
            action={<TileLink to="/behavioural-check">Decision Check</TileLink>}
          >
            {d.triggers.length ? (
              <div className="chips">
                {d.triggers.some(Boolean)
                  ? [
                      "FOMO",
                      "Social tip",
                      "Revenge",
                      "Screenshot",
                      "Essential funds",
                      "Size drift",
                      "Exit uncertainty",
                      "Peer pressure",
                    ]
                      .filter((_, i) => d.triggers[i])
                      .map((s) => <span key={s}>{s}</span>)
                  : "No triggers selected in the last check."}
              </div>
            ) : (
              <p>Complete a decision check to see your summary.</p>
            )}
          </Panel>
          <Panel
            title="Recent analysis history"
            caption="The latest 30 saved positions."
          >
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {[
                      "Time (IST)",
                      "Position",
                      "Score",
                      "Maximum loss",
                      "Input source",
                    ].map((x) => (
                      <th key={x}>{x}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {d.history.map((h) => (
                    <tr key={h.id}>
                      <td>{stamp(h.at)}</td>
                      <td>
                        {h.symbol} · {h.side} {h.kind}
                      </td>
                      <td>
                        {h.score} · {h.classification}
                      </td>
                      <td>{h.loss === null ? "Unlimited" : money(h.loss)}</td>
                      <td>
                        <Badge s={h.origin} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!d.history.length && (
              <p className="empty">
                No saved positions yet. Run an analysis in the Trade Lab.
              </p>
            )}
          </Panel>
        </>
      )}
    </>
  );
}
