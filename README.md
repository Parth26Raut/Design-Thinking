# RISKWISE v2.0

**Understand the downside before chasing the upside.** A local, single-user workbench for Indian index options. Enter a position, inspect net expiry P&L after costs, examine statistical anomalies, and save a decision record. The study module compares risk-literacy gains in two randomly assigned groups.

## Run the downloaded app on Windows

1. Extract the ZIP. Open PowerShell in the extracted folder containing `start.py`.
2. Install Python 3.12 with the Python launcher if it is not already installed.
3. Run:

```powershell
py -3.12 start.py --offline
```

Open **http://127.0.0.1:8000** when Uvicorn reports that startup is complete. The first run needs internet to install Python packages. After installation, offline mode uses the bundled frontend and deterministic market replay, including its fonts. Node.js and broker credentials are unnecessary for this launch path. Stop with Ctrl+C. On macOS or Linux, run `python3.12 start.py --offline`. Add `--port 8010` if port 8000 is in use.

### Connect Angel One later

Copy `.env.example` to `.env` **at the project root**. In PowerShell use `Copy-Item .env.example .env`; on macOS/Linux use `cp .env.example .env`. Set `MARKET_MODE=auto`. Enter the four Angel credentials in that file on the backend machine. Keep it outside source control. Start with `py -3.12 start.py` and open **Settings → Check data connection**. The SDK uses server-side PIN/TOTP login. A redirect callback is not part of this authentication flow. An account/app enabled for the requested data and any applicable broker network requirements are prerequisites to live access.

| Variable | Meaning |
| --- | --- |
| MARKET_MODE | `auto` tries the available providers. `offline` disables provider network calls. |
| ANGEL_API_KEY, ANGEL_CLIENT_ID, ANGEL_PIN, ANGEL_TOTP_SECRET | Broker credentials read by FastAPI. Never use Vite-prefixed variables for these values. |
| PUBLIC_CHAIN_ENABLED | Enables best-effort exchange chain retrieval in regular market hours. Set false to skip. |
| BSE_CHAIN_URL | Optional configured UDiFF ZIP mirror with a `{date}` YYYYMMDD placeholder. |
| RISKWISE_DB | Optional SQLite path. Default is `riskwise.sqlite` at the root. |
| RISKWISE_HOSTS | Comma-separated host names accepted by the backend. Default is local loopback names. |

## Develop with two servers

Use Python 3.12 and Node.js 22.12+ or 24 LTS. Start both terminals in the extracted root.

**Terminal 1 · Windows PowerShell**
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
$env:MARKET_MODE = "offline"
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 1 · macOS/Linux**
```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
MARKET_MODE=offline ../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 · either platform**
```bash
cd frontend
npm ci
npm run dev
```

Open **http://127.0.0.1:5173**. Vite proxies `/api` to FastAPI. The API explorer is at **http://127.0.0.1:8000/api/docs**. To rebuild the bundled UI, run `npm run build` in `frontend` and restart FastAPI. FastAPI then serves the application and API together, including deep links.

## Try the whole workflow

1. Open **Decision Check**, complete the eight reflections, and save. The next Trade Lab analysis includes the selected triggers.
2. In **Trade Lab**, choose an index and contract or switch to manual inputs. Compare long and short calls, inspect exercise costs and the five stress scenarios, and expand the Greeks. Each **Analyse & save** creates one history entry. The landing preview saves none.
3. Open **Surveillance**. Change the index and chart interval. Click an orange observation or an alert. After data has been captured, choose a historical observation to replay the evidence available then.
4. Open **Dashboard** for your history, risk classes, unbounded exposures and the modelled terminal P&L distribution. **Wealth Traps** links eight essays to behavioural hypotheses and the SEBI source.
5. In **Research Lab**, seed the 24-person demo cohort or enrol an anonymous participant in the local study. Open the participant’s assessment from their row. The control group proceeds straight to the post-test. The intervention group receives the learning content first. The CSV exports only the selected cohort.
6. **Risk Literacy** supports independent practice. **Methodology** explains assumptions and thresholds. **Settings** displays connection state without returning any credentials.

## Tests and verification

From `backend`, run `../.venv/bin/python -m pytest -q` (Windows: `..\.venv\Scripts\python.exe -m pytest -q`). Tests use disposable databases, fixed anomaly fixtures, offline quotes, and mocked provider responses. To verify the TypeScript project and generate distribution assets, run `npm ci` and `npm run build` from `frontend`.

Optional browser workflow check from the root, with the project environment activated:
```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/smoke_browser.py
```
This starts an isolated offline server, verifies desktop workflows and mobile navigation, and removes its temporary database. Set `CHROMIUM_PATH` to use a specific installed browser executable.

## Architecture and operating scope

| Location | Contents |
| --- | --- |
| backend/app/analytics.py | Pydantic inputs, payoff bounds, price-dependent costs, Greeks and ten risk rules |
| backend/app/providers.py, public_chain.py, market.py | Broker, public and offline adapters, source selection, caches and contract observations |
| backend/app/radar.py, replay.py | Five statistical screens and bounded, durable evidence captures |
| backend/app/main.py, store.py, education.py | Versioned API, SQLite persistence, diagnostic, quiz state machine and RCT allocation |
| frontend/src | React 19 routes and data hooks, Tailwind CSS layout, Recharts figures, Lucide icons |
| frontend/dist | Prebuilt UI served by FastAPI |
| docs/methodology.md, docs/api.md | Equations, defaults, missing-data policy, endpoints, examples and source references |

The intended deployment is one trusted local profile with a single backend worker. SQLite stores analysis inputs, behavioural responses, anonymous study results and radar captures. Provider sampling state and sessions are process-local. Use SQLite’s backup utility or stop the server before copying the database. Separately backed-up WAL files can contain uncheckpointed writes.

The software provides educational decision support. Its explanations follow deterministic rules and reproducible calculations. It has no order entry, brokerage-account management or automated trading workflow. The local manager can see all local study records. A shared public deployment requires identity and participant isolation, authenticated access, HTTPS, an appropriate market-data licence, and operational review of the hosting environment. This ZIP does not establish public distribution rights or a validated surveillance accuracy rate.

**Data availability.** Index spot volume and depth can be absent. BSE public contracts use delayed end-of-day files. Public sites can throttle or change schemas. Synthetic options use their own replay spot in the Trade Lab. All monetary fee calculations are estimates. The live broker integration requires a user account for end-to-end verification.
