import { useEffect, useState } from "react";
export type Source =
  | "Angel"
  | "Yahoo"
  | "Exchange"
  | "Demo"
  | "Manual"
  | "Public";
export const indices = ["NIFTY", "BANKNIFTY", "SENSEX"] as const;
export type IndexName = (typeof indices)[number];
export type Candle = {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number | null;
};
export type Quote = Candle & { source: Source; spot: number };
export type Contract = {
  id: string;
  strike: number;
  kind: "CE" | "PE";
  expiry: string;
  premium: number;
  lot_size: number | null;
  iv: number | null;
  time: string;
  oi: number | null;
  bid: number | null;
  ask: number | null;
  volume: number | null;
  depth: {
    buy?: { price: number; quantity: number }[];
    sell?: { price: number; quantity: number }[];
  };
};
export type Alert = {
  time: string;
  type: string;
  detail: string;
  contract: string;
  points: number;
};
export type Radar = {
  score: number;
  classification: string;
  active: Alert[];
  alerts: Alert[];
  coverage: Record<string, boolean>;
  rv: number | null;
  max_pain: number | null;
};
export type Snapshot = {
  symbol: IndexName;
  interval: string;
  quote: Quote;
  contract_quote: Quote;
  history_source: Source;
  chain_source: Source;
  bars: Candle[];
  options: Contract[];
  radar: Radar;
};
export type Result = {
  score: number;
  classification: string;
  max_loss: number | null;
  max_gain: number | null;
  breakeven: number | null;
  costs: Record<string, number>;
  scenarios: { move: number; spot: number; pnl: number }[];
  curve: { spot: number; pnl: number }[];
  greeks: Record<string, number | null>;
  rules: {
    id: string;
    label: string;
    points: number;
    weight: number;
    active: boolean;
  }[];
  units: number;
  radar:
    | (Radar & {
        source: Source;
        chain_source: Source;
        strike_covered: boolean;
      })
    | null;
};
export type Diagnostic = {
  items: [string, string, string][];
  answers: boolean[] | null;
};
export type Participant = {
  id: string;
  arm: string;
  demo: number;
  pre: number | null;
  post: number | null;
};
export type Study = {
  rows: Participant[];
  means: Record<string, number | null>;
  completed: Record<string, number>;
  ate: number | null;
};
export type Quiz = {
  id: string;
  arm: string | null;
  stage: "pre" | "post" | "lesson" | "complete";
  questions: { prompt: string; choices: string[] }[];
  lessons: [string, string][];
  pre: number | null;
  post: number | null;
};
export const money = (v: number | null, digits = 0) =>
  v === null
    ? "—"
    : new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: digits,
        minimumFractionDigits: digits,
      }).format(v);
export const num = (v: number | null, d = 1) =>
  v === null ? "—" : v.toLocaleString("en-IN", { maximumFractionDigits: d });
export const clock = (t: string) =>
  new Date(t).toLocaleTimeString("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
export const stamp = (t: string) =>
  new Date(t).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }) + " IST";
export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const r = await fetch("/api/v1" + path, options);
  if (!r.ok) {
    let message = "Request failed (" + r.status + ")";
    try {
      const body = await r.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail))
        message = body.detail
          .map(
            (d: { loc: string[]; msg: string }) =>
              d.loc.slice(1).join(".") + " " + d.msg,
          )
          .join(", ");
    } catch {
      /* non-JSON response */
    }
    throw Error(message);
  }
  return r.json();
}
export const post = <T>(path: string, payload: unknown = {}) =>
  api<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
export function useData<T>(path: string, ms = 0, revision = 0) {
  const [state, set] = useState<{ path: string; data?: T; error?: string }>({
    path,
  });
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function run() {
      try {
        const data = await api<T>(path, { signal: controller.signal });
        if (!controller.signal.aborted) set({ path, data });
      } catch (e) {
        if (!controller.signal.aborted)
          set({
            path,
            error: e instanceof Error ? e.message : "Connection unavailable",
          });
      } finally {
        if (ms && !controller.signal.aborted) timer = setTimeout(run, ms);
      }
    }
    void run();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [path, ms, revision]);
  return state.path === path ? state : { path };
}
export function useAction() {
  const [busy, work] = useState(false),
    [error, setError] = useState("");
  async function run(fn: () => Promise<void>) {
    if (busy) return;
    work(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      work(false);
    }
  }
  return { busy, error, run };
}
