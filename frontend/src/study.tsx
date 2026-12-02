import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  Check,
  Download,
  FlaskConical,
  Plus,
  ShieldCheck,
} from "lucide-react";
import {
  useAction,
  useData,
  post,
  api,
  Diagnostic,
  Study,
  Quiz,
  num,
} from "./data";
import { Head, Panel, Loading, Err, Stat, Bars } from "./ui";
export function Behaviour() {
  const { data, error } = useData<Diagnostic>("/behaviour");
  const [answers, set] = useState<(boolean | null)[]>(Array(8).fill(null)),
    [saved, save] = useState<string[] | null>(null);
  const a = useAction();
  useEffect(() => {
    if (data?.answers) set(data.answers);
  }, [data]);
  return (
    <>
      <Head
        k="Behavioural finance"
        title="Decision Check"
        sub="Eight short reflections on the decision behind your position."
      />
      {!data ? (
        <Loading error={error} />
      ) : (
        <Panel
          title="Before you analyse"
          caption={answers.filter((v) => v !== null).length + " of 8 responses"}
        >
          {data.items.map(([topic, q], i) => (
            <div className="question" key={topic}>
              <div>
                <small>{topic}</small>
                <h3>{q}</h3>
              </div>
              <div className="seg">
                {[true, false].map((b) => (
                  <button
                    aria-pressed={answers[i] === b}
                    className={answers[i] === b ? "on" : ""}
                    key={String(b)}
                    onClick={() => {
                      set((v) => v.map((old, j) => (j === i ? b : old)));
                      save(null);
                    }}
                  >
                    {b ? "Yes" : "No"}
                  </button>
                ))}
              </div>
            </div>
          ))}
          <Err text={a.error} />
          <button
            className="primary"
            disabled={a.busy || answers.includes(null)}
            onClick={() =>
              a.run(async () =>
                save(
                  (
                    await post<{ feedback: string[] }>("/behaviour", {
                      answers,
                    })
                  ).feedback,
                ),
              )
            }
          >
            Save decision check <Check size={16} />
          </button>
        </Panel>
      )}
      {saved && (
        <Panel title="Your reflection">
          {saved.length ? (
            saved.map((s) => <p key={s}>• {s}</p>)
          ) : (
            <p>
              No triggers selected. Keep your written budget with the analysis.
            </p>
          )}
          <Link className="textlink" to="/trade-lab">
            Continue to Trade Lab <ArrowRight size={16} />
          </Link>
        </Panel>
      )}
    </>
  );
}
const essays = [
  [
    "Social proof",
    "Visible wins can make a strategy seem common and repeatable. A feed selects what gets shared, while quiet losses disappear from view. Before accepting a claim, ask about the full trade record, the period covered and transaction costs.",
    "Selective exposure",
    "Perceived success rate",
    "Request the complete track record.",
  ],
  [
    "The expiry clock",
    "An option has a deadline. Near expiry, a small move in spot can change delta sharply near the strike, and time value can disappear quickly. Compare a flat-spot scenario with the result you expected when you first saw the premium.",
    "Short time horizon",
    "Pressure to act",
    "Recheck the flat-spot payoff.",
  ],
  [
    "The screenshot effect",
    "A single realised profit reveals little about position size or the losses taken to reach it. A vivid screenshot can become an anchor for your own target. Write a downside estimate before reviewing another trader’s result.",
    "Salient profit screenshot",
    "Anchored expectations",
    "Estimate downside independently.",
  ],
  [
    "Chasing a loss",
    "A previous loss can make returning to a starting balance feel like the next trade’s purpose. Increasing size changes the downside even if the market thesis stays the same. Compare the new size against your original rupee limit.",
    "Recent loss",
    "Escalating position size",
    "Restore the original loss limit.",
  ],
  [
    "Cheap premium illusion",
    "A small quoted premium is a per-unit amount. Lot size and the number of lots determine the cash at risk. A cheap out-of-the-money option can expire worthless even when the index moves in your preferred direction.",
    "Low unit price",
    "Underestimated exposure",
    "Calculate premium × total units.",
  ],
  [
    "Liquidity mirage",
    "An attractive last price may come from an earlier trade. A thin book or wide spread changes what a buyer or seller could actually receive. Record the observation time, the quoted spread and which depth levels are available.",
    "Stale last price",
    "Optimistic fill assumption",
    "Inspect the current spread.",
  ],
  [
    "Volatility before news",
    "Anticipated uncertainty can already be embedded in a premium. After the announcement, implied volatility may fall even if spot moves favourably. Use vega as a local sensitivity and compare multiple scenarios before interpreting a premium change.",
    "Anticipated event",
    "Inflated premium",
    "Stress an IV decline.",
  ],
  [
    "Essential capital",
    "Money reserved for tuition or rent carries consequences beyond its market value. A position can fit an account balance while exceeding a household loss budget. Identify committed expenses first and distinguish disposable funds from the displayed balance.",
    "Available account balance",
    "Essential-fund exposure",
    "Separate committed expenses.",
  ],
];
export function Wealth() {
  const [i, set] = useState(0);
  const e = essays[i];
  return (
    <>
      <Head
        k="Gen Z observatory"
        title="Wealth Trap Observatory"
        sub="Eight mechanisms that can shape a first options trade."
      />
      <div className="evidence">
        <div className="eyebrow">SEBI · EQUITY DERIVATIVES STUDY</div>
        <strong>93%</strong>
        <div>
          <h2>Individual traders who incurred losses</h2>
          <p>
            Across FY22–FY24, aggregate losses exceeded ₹1.8 lakh crore. The
            study covers individual equity F&O traders across ages. It cannot
            estimate the odds for one Gen Z trader or one index option.
          </p>
          <a
            href="https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-crores-over-three-years_86906.html"
            target="_blank"
            rel="noreferrer"
          >
            Read the SEBI release ↗
          </a>
        </div>
      </div>
      <Panel
        title="Causal hypothesis map"
        caption="Choose a topic to explore one plausible pathway and an interruption."
      >
        <div className="chips">
          {essays.map(([name], j) => (
            <button
              key={name}
              className={i === j ? "on" : ""}
              onClick={() => set(j)}
            >
              {name}
            </button>
          ))}
        </div>
        <div className="causal">
          <div>
            <small>Exposure</small>
            <b>{e[2]}</b>
          </div>
          <ArrowRight />
          <div>
            <small>Decision effect</small>
            <b>{e[3]}</b>
          </div>
          <ArrowRight />
          <div>
            <small>Interruption</small>
            <b>{e[4]}</b>
          </div>
        </div>
        <h3>{e[0]}</h3>
        <p>{e[1]}</p>
        <small>
          Illustrative behavioural hypothesis. Causality requires empirical
          testing.
        </small>
      </Panel>
    </>
  );
}
export function Learn() {
  const [params] = useSearchParams();
  const person = params.get("participant");
  const storage = "riskwise.quiz." + (person || "practice");
  const [q, set] = useState<Quiz | null>(null),
    [answers, answer] = useState<number[]>(Array(7).fill(-1));
  const a = useAction();
  useEffect(() => {
    let live = true;
    set(null);
    const key = localStorage.getItem(storage);
    if (key)
      api<Quiz>("/learn/" + key)
        .then((r) => {
          if (live) set(r);
        })
        .catch(() => {
          if (live) localStorage.removeItem(storage);
        });
    return () => {
      live = false;
    };
  }, [storage]);
  async function start() {
    const v = await post<Quiz>("/learn/start", { participant: person });
    set(v);
    localStorage.setItem(storage, v.id);
    answer(Array(7).fill(-1));
  }
  return (
    <>
      <Head
        k="Risk education"
        title="Risk Literacy Challenge"
        sub="Measure what changes between two seven-question assessments."
      />
      {!q ? (
        <Panel
          title={
            person ? "Study participant assessment" : "Start a learning session"
          }
          caption="Questions are sampled from a 21-item bank."
        >
          <p>
            Complete the baseline assessment, follow your learning path, then
            take a fresh post-test. Your progress is stored in this local
            workspace.
          </p>
          <button
            className="primary"
            disabled={a.busy}
            onClick={() => a.run(start)}
          >
            Begin pre-test <ArrowRight size={16} />
          </button>
        </Panel>
      ) : q.stage === "lesson" ? (
        <Panel
          title="Learning intervention"
          caption={"Baseline score · " + num(q.pre) + "%"}
        >
          {q.lessons.map(([t, p]) => (
            <article className="lesson" key={t}>
              <h3>{t}</h3>
              <p>{p}</p>
            </article>
          ))}
          <button
            className="primary"
            disabled={a.busy}
            onClick={() =>
              a.run(async () =>
                set(await post<Quiz>("/learn/" + q.id + "/continue")),
              )
            }
          >
            Take post-test <ArrowRight size={16} />
          </button>
        </Panel>
      ) : q.stage === "complete" ? (
        <Panel title="Learning outcome">
          <div className="stats compact">
            <Stat label="Pre-test" value={num(q.pre) + "%"} />
            <Stat label="Post-test" value={num(q.post) + "%"} />
            <Stat
              label="Score change"
              value={num((q.post || 0) - (q.pre || 0)) + " pp"}
            />
          </div>
          <Bars
            data={[
              { name: "Pre-test", value: q.pre || 0 },
              { name: "Post-test", value: q.post || 0 },
              { name: "Change (pp)", value: (q.post || 0) - (q.pre || 0) },
            ]}
          />
          {person ? (
            <Link to="/research-lab">Return to study ↗</Link>
          ) : (
            <button
              className="secondary"
              onClick={() => a.run(start)}
              disabled={a.busy}
            >
              Start another session
            </button>
          )}
        </Panel>
      ) : (
        <Panel
          title={q.stage === "pre" ? "Pre-test" : "Post-test"}
          caption={
            (q.arm ? q.arm + " cohort · " : "") +
            answers.filter((v) => v >= 0).length +
            " of 7 answered"
          }
        >
          {q.questions.map((item, i) => (
            <fieldset className="quizitem" key={q.stage + i}>
              <legend>
                {i + 1}. {item.prompt}
              </legend>
              {item.choices.map((s, j) => (
                <label key={s}>
                  <input
                    name={"q" + i}
                    type="radio"
                    checked={answers[i] === j}
                    onChange={() =>
                      answer((v) => v.map((x, k) => (i === k ? j : x)))
                    }
                  />
                  {s}
                </label>
              ))}
            </fieldset>
          ))}
          <button
            className="primary"
            disabled={a.busy || answers.includes(-1)}
            onClick={() =>
              a.run(async () => {
                set(
                  await post<Quiz>("/learn/" + q.id + "/submit", {
                    stage: q.stage,
                    answers,
                  }),
                );
                answer(Array(7).fill(-1));
                window.scrollTo(0, 0);
              })
            }
          >
            Submit assessment <Check size={16} />
          </button>
        </Panel>
      )}
      <Err text={a.error} />
    </>
  );
}
export function Research() {
  const [demo, setDemo] = useState(false),
    [rev, refresh] = useState(0);
  const { data: d, error } = useData<Study>("/research?demo=" + demo, 0, rev);
  const a = useAction();
  return (
    <>
      <Head
        k="Behavioural research"
        title="Research & Experiment Lab"
        sub="Randomly assign anonymous participants and compare changes in risk literacy."
      />
      <div className="toolbar">
        <div className="seg">
          {[false, true].map((v) => (
            <button
              key={String(v)}
              className={demo === v ? "on" : ""}
              onClick={() => setDemo(v)}
            >
              {v ? "Demo cohort" : "Local study"}
            </button>
          ))}
        </div>
        <button
          className="secondary"
          disabled={a.busy}
          onClick={() =>
            a.run(async () => {
              await post("/research/seed");
              setDemo(true);
              refresh((v) => v + 1);
            })
          }
        >
          <FlaskConical size={15} /> Seed demo cohort
        </button>
        <button
          className="primary"
          disabled={a.busy}
          onClick={() =>
            a.run(async () => {
              await post("/research/enrol");
              setDemo(false);
              refresh((v) => v + 1);
            })
          }
        >
          <Plus size={15} /> Enrol participant
        </button>
      </div>
      <Err text={a.error} />
      {!d ? (
        <Loading error={error} />
      ) : (
        <>
          <div className="stats">
            <Stat label="Enrolled" value={d.rows.length} />
            <Stat label="Control completions" value={d.completed.Control} />
            <Stat
              label="Intervention completions"
              value={d.completed.Intervention}
            />
            <Stat
              label="Estimated ATE"
              value={d.ate === null ? "—" : num(d.ate) + " pp"}
            />
          </div>
          <Panel
            title="Difference in mean gains"
            caption={
              demo
                ? "Synthetic outcomes for demonstration."
                : "Complete-case estimate · percentage points"
            }
          >
            <p>
              Intervention gain {num(d.means.Intervention)} pp · Control gain{" "}
              {num(d.means.Control)} pp. Each gain is post-test minus pre-test.
              Both arms need at least one completed participant. Missing
              follow-ups and small groups limit interpretation.
            </p>
          </Panel>
          <Panel
            title="Cohort manager"
            action={
              <a
                className="secondary"
                href={"/api/v1/research/export.csv?demo=" + demo}
              >
                <Download size={15} /> CSV
              </a>
            }
          >
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {[
                      "Anonymous ID",
                      "Assignment",
                      "Pre (%)",
                      "Post (%)",
                      "Assessment",
                    ].map((s) => (
                      <th key={s}>{s}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {d.rows.map((p) => (
                    <tr key={p.id}>
                      <td>{p.id}</td>
                      <td>{p.arm}</td>
                      <td>{num(p.pre)}</td>
                      <td>{num(p.post)}</td>
                      <td>
                        {p.demo ? (
                          "Synthetic"
                        ) : p.post !== null ? (
                          "Complete"
                        ) : (
                          <Link to={"/learn-risk?participant=" + p.id}>
                            Open session ↗
                          </Link>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!d.rows.length && (
              <p className="empty">
                Enrol a participant to begin the local study.
              </p>
            )}
          </Panel>
        </>
      )}
    </>
  );
}
export function Method() {
  const { data, error } =
    useData<{ id: string; weight: number; label: string }[]>("/methodology");
  return (
    <>
      <Head
        k="Model documentation"
        title="Methodology"
        sub="Inspect the assumptions, equations and thresholds behind each result."
      />
      <Panel title="Cash-settled expiry payoff">
        <p>
          Let Q be lots × lot size, K the strike, S the terminal index level, P
          the entry premium, and d = +1 for long or −1 for short. Intrinsic
          value I is max(S−K, 0) for calls and max(K−S, 0) for puts.
        </p>
        <code className="equation">Net P&L = d × Q × (I − P) − C(S)</code>
        <p>
          C includes entry brokerage, premium-turnover exchange and SEBI fees,
          GST on those service fees and brokerage, buy-side stamp, sell-premium
          STT, long exercise STT on intrinsic value and entry slippage. Charges
          are editable estimates. Break-even solves net P&L = 0 over S ≥ 0.
          Finite bounds include S = 0 and S = K.
        </p>
      </Panel>
      <Panel title="European option sensitivity">
        <code className="equation">
          d₁ = [ln(S/K) + (r − q + σ²/2)T] / (σ√T)
          <br />
          d₂ = d₁ − σ√T
          <br />
          Call = Se⁻ᵠᵀ N(d₁) − Ke⁻ʳᵀ N(d₂)
          <br />
          Put = Ke⁻ʳᵀ N(−d₂) − Se⁻ᵠᵀ N(−d₁)
        </code>
        <p>
          T = calendar days / 365. Delta and gamma are first and second spot
          derivatives. Theta is per day. Vega and rho measure a
          one-percentage-point change. Parity residual = call − put −
          (discounted spot − discounted strike). The model assumes constant
          volatility and carry. Jumps, changing spreads and margin calls fall
          outside it.
        </p>
      </Panel>
      <Panel
        title="Pre-trade risk rules"
        caption="Each true condition earns its entire weight. The maximum score is 100."
      >
        {data ? (
          data.map((v) => (
            <div className="detailrow" key={v.id}>
              <span>{v.label}</span>
              <b>{v.weight} pts</b>
            </div>
          ))
        ) : (
          <Loading error={error} />
        )}
        <p>
          Low 0–24 · Moderate 25–49 · High 50–74 · Severe 75–100. Thresholds are
          educational judgements.
        </p>
      </Panel>
      <Panel title="Surveillance thresholds">
        <p>
          Compare volume and log returns with their preceding 20 bars using
          sample standard deviation. Reversal requires both z-scores above 2.5
          and at least a 50% retracement within three bars (25 points). Expiry
          wicks above 3× body near round strikes or OI walls, or a sampled
          max-pain deviation above 1%, add 20 points.
        </p>
        <p>
          Option volume z above 2.5 with absolute OI change within 1% of
          interval volume adds 20 points. A spread above 2% of midpoint more
          than 2% OTM, or five-level imbalance above 0.8 in magnitude changing
          by more than 0.5, adds 20. IV / 20-day realised volatility above 1.5
          adds 15. Unique active families contribute once.
        </p>
        <p>
          Normal 0 · Watchlist 1–39 · Elevated Anomaly 40–69 · High Manipulation
          Risk 70–100. Evidence is observational. Static demo sequences,
          incomplete chains, quote staleness and missing index volume limit
          coverage.
        </p>
      </Panel>
      <Panel title="Research estimator">
        <code className="equation">
          ATE estimate = mean(post − pre | intervention) − mean(post − pre |
          control)
        </code>
        <p>
          Allocation is independently random. The control arm proceeds directly
          to its post-test. Practice and synthetic cohorts are excluded from
          local experimental estimates. Full equations, source notes and
          limitations are in docs/methodology.md.
        </p>
      </Panel>
    </>
  );
}
type Status = {
  mode: string;
  smartapi_configured: boolean;
  smartapi_authenticated: boolean;
  public_chain: boolean;
  polling_seconds: number;
  workspace: string;
};
export function Settings() {
  const [rev, refresh] = useState(0);
  const { data: d, error } = useData<Status>("/status", 15000, rev);
  const a = useAction();
  const [check, setCheck] = useState("");
  return (
    <>
      <Head
        k="Local workspace"
        title="Settings & Connections"
        sub="Inspect server-side market data configuration and source availability."
      />
      <Panel title="Connection status" action={<ShieldCheck size={21} />}>
        {d ? (
          <>
            {[
              ["Market mode", d.mode],
              [
                "SmartAPI credentials",
                d.smartapi_configured ? "Configured" : "Not configured",
              ],
              [
                "Broker session",
                d.smartapi_authenticated
                  ? "Authenticated"
                  : "No active session",
              ],
              [
                "Exchange chain adapter",
                d.public_chain ? "Enabled" : "Disabled",
              ],
              ["Quote poll interval", d.polling_seconds + " seconds"],
            ].map(([k, v]) => (
              <div key={k} className="detailrow">
                <span>{k}</span>
                <b>{v}</b>
              </div>
            ))}
            <button
              className="secondary"
              disabled={a.busy}
              onClick={() =>
                a.run(async () => {
                  const r = await api<{ source: string }>(
                    "/market/live?symbol=NIFTY",
                  );
                  setCheck("NIFTY quote resolved through " + r.source + ".");
                  refresh((v) => v + 1);
                })
              }
            >
              {a.busy ? "Checking…" : "Check data connection"}
            </button>
            <p aria-live="polite">{check}</p>
            <Err text={a.error} />
          </>
        ) : (
          <Loading error={error} />
        )}
      </Panel>
      <Panel title="Configure market access">
        <p>
          Copy the root .env.example file to .env. Set MARKET_MODE=offline for a
          reproducible replay, or auto to try the configured providers. Restart
          FastAPI after changes.
        </p>
        <code className="equation">
          ANGEL_API_KEY
          <br />
          ANGEL_CLIENT_ID
          <br />
          ANGEL_PIN
          <br />
          ANGEL_TOTP_SECRET
        </code>
        <p>
          Enter those values only in the server environment. The app requests
          market data and contains no order routes. The default deployment uses
          one local SQLite profile. See README.md for local startup and hosting
          boundaries.
        </p>
      </Panel>
    </>
  );
}
