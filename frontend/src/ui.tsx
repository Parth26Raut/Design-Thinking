import type { ReactNode } from "react";
import {
  ArrowUpRight,
  Activity,
  AlertTriangle,
  LoaderCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  BarChart,
  Bar,
} from "recharts";
import { money, num, Source } from "./data";
export const labels: Record<Source, string> = {
  Angel: "LIVE • Angel One SmartAPI",
  Yahoo: "DELAYED • Free Public Feed (yfinance)",
  Exchange: "DELAYED • Exchange file / chain",
  Public: "DELAYED • Public feed",
  Demo: "SIMULATED • Offline Demo Data",
  Manual: "MANUAL • User assumptions",
};
export function Badge({ s }: { s: Source }) {
  return (
    <span className={"badge " + s}>
      <i />
      {labels[s]}
    </span>
  );
}
export function Head({
  k,
  title,
  sub,
  children,
}: {
  k: string;
  title: string;
  sub: string;
  children?: ReactNode;
}) {
  return (
    <header className="pagehead">
      <div className="eyebrow">
        <i />
        {k}
      </div>
      <div className="headrow">
        <h1>{title}</h1>
        {children}
      </div>
      <p>{sub}</p>
    </header>
  );
}
export function Panel({
  title,
  caption,
  children,
  action,
}: {
  title: string;
  caption?: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <section className="panel">
      <div className="panelhead">
        <div>
          <h2>{title}</h2>
          {caption && <p>{caption}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}
export function Loading({ error }: { error?: string }) {
  return (
    <div className="message" role="status">
      {error ? (
        <AlertTriangle size={18} />
      ) : (
        <LoaderCircle className="spin" size={18} />
      )}{" "}
      {error || "Loading workspace…"}
    </div>
  );
}
export function Err({ text }: { text: string }) {
  return text ? (
    <div role="alert" className="warning">
      {text}
    </div>
  ) : null;
}
export function TileLink({
  to,
  children,
}: {
  to: string;
  children: ReactNode;
}) {
  return (
    <Link className="textlink" to={to}>
      {children}
      <ArrowUpRight size={16} />
    </Link>
  );
}
export function Stat({
  label,
  value,
  note,
}: {
  label: string;
  value: ReactNode;
  note?: string;
}) {
  return (
    <div className="stat">
      <small>{label}</small>
      <strong>{value}</strong>
      {note && <p>{note}</p>}
    </div>
  );
}
export function Score({ score, band }: { score: number; band: string }) {
  return (
    <div
      className="scorebox"
      data-level={score >= 70 ? "high" : score >= 40 ? "elevated" : "base"}
    >
      <div className="scoreline">
        <Activity size={17} />
        {band}
        <b>
          {score}
          <small> / 100</small>
        </b>
      </div>
      <div className="meter">
        <i style={{ width: score + "%" }} />
      </div>
    </div>
  );
}
export function Curve({ data }: { data: { spot: number; pnl: number }[] }) {
  return (
    <div className="chart">
      <ResponsiveContainer>
        <AreaChart
          data={data}
          margin={{ top: 10, right: 16, bottom: 8, left: 14 }}
        >
          <defs>
            <linearGradient id="curvefill" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#82c994" stopOpacity=".5" />
              <stop offset="100%" stopColor="#82c994" stopOpacity=".03" />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 4" vertical={false} />
          <XAxis
            dataKey="spot"
            type="number"
            domain={["dataMin", "dataMax"]}
            tickFormatter={(v) => num(v, 0)}
            tickCount={5}
          />
          <YAxis tickFormatter={(v) => num(v, 0)} width={62} />
          <Tooltip
            formatter={(v) => money(Number(v), 2)}
            labelFormatter={(v) => "Expiry spot " + money(Number(v), 2)}
          />
          <ReferenceLine y={0} stroke="#9e5d4b" strokeDasharray="5 3" />
          <Area
            name="Net P&L"
            dataKey="pnl"
            type="linear"
            fill="url(#curvefill)"
            stroke="#148069"
            strokeWidth={3}
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
export function Bars({
  data,
  unit = "",
}: {
  data: { name: string; value: number }[];
  unit?: string;
}) {
  return (
    <div className="chart smallchart">
      <ResponsiveContainer>
        <BarChart
          data={data}
          margin={{ left: 0, right: 10, top: 12, bottom: 8 }}
        >
          <CartesianGrid vertical={false} strokeDasharray="3 4" />
          <XAxis dataKey="name" tickLine={false} />
          <YAxis allowDecimals={false} width={35} />
          <Tooltip formatter={(v) => String(v) + unit} />
          <Bar
            dataKey="value"
            name="Value"
            fill="#227e68"
            radius={[4, 4, 0, 0]}
            maxBarSize={48}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
