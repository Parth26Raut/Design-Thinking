import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Link,
  useLocation,
} from "react-router-dom";
import { useEffect, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  BookOpen,
  Brain,
  ChartNoAxesCombined,
  ChevronRight,
  Compass,
  FlaskConical,
  GraduationCap,
  Grid2X2,
  Menu,
  Radar,
  Settings2,
  ShieldCheck,
  X,
} from "lucide-react";
import { Home, Dashboard } from "./overview";
import { TradeLab, Surveillance } from "./terminal";
import { Behaviour, Learn, Wealth, Research, Method, Settings } from "./study";
import "@fontsource-variable/inter/wght.css";
import "./style.css";
const groups = [
  {
    name: "Workspace",
    items: [
      ["/", "Overview", Compass],
      ["/dashboard", "Dashboard", Grid2X2],
      ["/trade-lab", "Trade Lab", ChartNoAxesCombined],
      ["/surveillance", "Surveillance", Radar],
    ],
  },
  {
    name: "Decision science",
    items: [
      ["/behavioural-check", "Decision Check", Brain],
      ["/wealth-trap", "Wealth Traps", BookOpen],
      ["/learn-risk", "Risk Literacy", GraduationCap],
      ["/research-lab", "Research Lab", FlaskConical],
    ],
  },
  {
    name: "Resources",
    items: [
      ["/methodology", "Methodology", ShieldCheck],
      ["/settings", "Settings", Settings2],
    ],
  },
] as const;
function Shell() {
  const [open, setOpen] = useState(false),
    { pathname } = useLocation();
  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [pathname]);
  const active = groups
    .flatMap((g) => [...g.items])
    .find((v) => v[0] === pathname);
  return (
    <>
      <a href="#main" className="skip">
        Skip to content
      </a>
      {open && (
        <button
          className="scrim"
          onClick={() => setOpen(false)}
          aria-label="Close navigation"
        />
      )}
      <aside className={open ? "rail open" : "rail"}>
        <Link to="/" className="brand">
          <img src="/mark.svg" alt="" />
          <b>RISKWISE</b>
          <em>2.0</em>
        </Link>
        <button
          className="mobileclose"
          onClick={() => setOpen(false)}
          aria-label="Close navigation"
        >
          <X />
        </button>
        <nav>
          {groups.map((g) => (
            <div key={g.name}>
              <div className="navlabel">{g.name}</div>
              {g.items.map(([path, name, Icon]) => (
                <NavLink end to={path} key={path}>
                  <Icon size={17} />
                  {name}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="railfoot">
          <ShieldCheck size={16} />
          <span>Educational workspace</span>
        </div>
      </aside>
      <div className="shell">
        <div className="topbar">
          <button
            className="mobilemenu"
            onClick={() => setOpen(true)}
            aria-label="Open navigation"
          >
            <Menu />
          </button>
          <span>Workspace</span>
          <ChevronRight size={13} />
          <b>{active?.[1] || "Page"}</b>
          <Link className="topright" to="/settings">
            <i /> Local workspace <ArrowUpRight size={13} />
          </Link>
        </div>
        <main id="main">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/trade-lab" element={<TradeLab />} />
            <Route path="/surveillance" element={<Surveillance />} />
            <Route path="/behavioural-check" element={<Behaviour />} />
            <Route path="/wealth-trap" element={<Wealth />} />
            <Route path="/learn-risk" element={<Learn />} />
            <Route path="/research-lab" element={<Research />} />
            <Route path="/methodology" element={<Method />} />
            <Route path="/settings" element={<Settings />} />
            <Route
              path="*"
              element={
                <section>
                  <h1>Page unavailable</h1>
                  <Link to="/">Return to overview</Link>
                </section>
              }
            />
          </Routes>
          <footer>
            <span>
              <Activity size={14} /> RISKWISE v2.0
            </span>
            <span>Educational analytics · Indian index options</span>
          </footer>
        </main>
      </div>
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <Shell />
  </BrowserRouter>,
);
