# ValiGuard AI

ValiGuard AI monitors QIE mainnet transactions and shows security alerts alongside validator health and bridge activity. Open a flagged transfer to see when it was observed, what triggered the alert, and how its risk score compares with historical activity.

[Quick start](#quick-start) · [Run modes](#run-modes) · [Verify live data](#verify-live-data) · [Risk scoring](#risk-scoring) · [Commands and API reference](commands.md)

## Quick start

Use **Python 3.12**, **Node.js 20.9 or newer** and **npm**. The local stack uses ports **3001** and **5000**. The demo works without a wallet. Live monitoring uses public QIE endpoints by default, and the dashboard uses MetaMask for sign-in. Windows users can run both modes without WSL, Docker or a local validator.

```sh
git clone https://github.com/sheikhrehanseo/ValiGuard-Project-Main.git
cd ValiGuard-Project-Main
```

Run the setup for your platform from the repository root. These commands preserve an existing `.env` and start the demo.

### Windows PowerShell

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix new_frontend ci
if (-not (Test-Path -LiteralPath '.env')) { Copy-Item .env.example .env }
.\venv\Scripts\python.exe start_project.py --demo
```

### Linux, macOS or WSL

```bash
python3.12 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
npm --prefix new_frontend ci
test -f .env || cp .env.example .env
./venv/bin/python start_project.py --demo
```

[The launcher](start_project.py) applies Alembic migrations to the selected database, starts Flask, waits for the health check, then starts the Next.js development server and opens the [dashboard](http://127.0.0.1:3001/). The trained model is included. You can skip manual database initialization, seeding and training.

**Try the demo.** Open **Transactions**, pause the feed and select a row. Inspect the risk assessment, resume the feed, then open **Alerts** to filter by severity. In live mode, pausing freezes the visible rows while alerts continue to arrive.

## Run modes

Stop the launcher with **Ctrl+C** before changing modes. Use the virtual environment's Python from the quick start, or activate it and use the shorter commands below.

| Command | Dashboard | Backend and default storage |
|---|---|---|
| `python start_project.py` | Live QIE data after wallet sign-in | Polls mainnet and saves observations in `valiguard.db` |
| `python start_project.py --demo` | Browser-generated sample activity | Live ingestion is off. Flask uses `valiguard_demo.db` |
| `python start_project.py --demo --simulate` | Same browser-generated demo | An additional HTTP client submits synthetic transactions for scoring and storage in `valiguard_demo.db` |

**The two demo feeds are independent.** The browser generates its own rows about every three seconds. To verify the [simulator](scripts/generate_mock_traffic.py), watch its terminal output or [query the stored results](commands.md#read-stored-results). Its authenticated requests exercise the Flask API, model and database, so the simulator's totals can differ from the screen.

- Append `--no-browser` to suppress the automatic browser launch.
- `--simulate` alone starts live mode and skips the generator. Run the standalone generator only against a demo backend.
- Keep `DATABASE_URL` and `DEMO_DATABASE_URL` pointed at separate databases. Live ingestion saves block heights in `data/ingestion_checkpoint.json` by default. Demo mode disables checkpointing.

## Verify live data

After the [quick start](#quick-start), stop the demo and run these commands from the project root. On Linux, macOS or WSL, substitute `./venv/bin/python` for the Windows interpreter path. The first command checks the configured Tendermint, EVM, explorer and staking services independently of Flask.

```powershell
.\venv\Scripts\python.exe scripts/check_live_connections.py --timeout 8
.\venv\Scripts\python.exe start_project.py
```

Open the [dashboard](http://127.0.0.1:3001/), select **Connect wallet** and sign the one-time EIP-191 message in MetaMask. Login does not transfer funds. Flask verifies the signature and issues a JWT for protected API requests and Socket.IO events.

| Check | What to look for |
|---|---|
| [Flask health](http://127.0.0.1:5000/health) | `status: ok` and `model_loaded: true` |
| [Node and feed status](http://127.0.0.1:5000/api/v1/qie/node/status) | `data.node.online`, `healthy`, `height` and `data.feed_health` |
| [EVM status](http://127.0.0.1:5000/api/v1/qie/evm/status) | `data.evm.online` and the latest EVM block height |
| [QIE Tendermint status](https://rpc.cosmos.directory/qie/status) | Compare the upstream chain ID `qie_1990-1` and block height with the dashboard. The EVM chain ID is `1990`. |
| [QIE Explorer](https://mainnet.qie.digital/) | Copy a confirmed EVM transaction's parent hash from the dashboard and compare its receipt with the explorer. |

A connected WebSocket confirms the browser can reach Flask. Check QIE connectivity separately. **Empty** means the provider returned no pending entries. **Unavailable** means the worker could not obtain a usable pending feed. A node probe can remain cached for 30 seconds. [Troubleshooting](commands.md#troubleshooting) covers offline readings, wallet errors and port conflicts.

## How monitoring works

```mermaid
flowchart LR
    Q["QIE RPCs and explorer"] --> W["Ingestion worker"]
    W --> S["Normalize and score"]
    S --> DB[("SQLite by default")]
    DB --> API["Flask API"]
    S -->|After commit| WS["Socket.IO"]
    API --> UI["Next.js dashboard"]
    WS --> UI
```

- **Transactions.** The [worker](backend/ingestion/worker.py) polls Tendermint and EVM pending feeds independently of block processing. It reconciles receipts, token transfers and IBC messages. A transfer first seen in a block can appear directly as confirmed or failed.
- **Bridge analytics.** The charts distinguish transaction counts, network volume and settled bridge liquidity. Bridge QIE counts confirmed native QIE on identified bridge or IBC routes. Pending transfers, failed transfers and other tokens stay out of that total.
- **Validators.** The dashboard combines sync status, validator activity and voting power. The [node setup manager](backend/qie_setup_manager.py) supports separate Linux, Docker and WSL workflows. `python backend/qie_setup_manager.py setup --target remote` verifies remote synchronization without deploying or registering a validator.

## Risk scoring

The [scoring engine](backend/ml/anomaly_model.py) uses a scikit-learn **Isolation Forest** with features for transfer value, sender frequency and UTC time patterns. It keeps separate rolling histories for each asset, adjusts sensitivity to recent traffic and applies additional rules for large value deviations and watchlisted addresses. The **0–100 anomaly score** helps prioritize transactions for review.

| Score | Dashboard label | Automatic alert |
|---|---|---|
| 0–39 | Normal (Low) | No |
| 40–59 | Medium | Yes |
| 60–79 | High | Yes |
| 80–100 | Critical | Yes |

If the model is unavailable, incoming transactions remain **unscored** until scoring can recover. Alert history retains the original trigger alongside later assessments.

**Analytics → ML inference** shows the latest, average, 95th percentile and maximum inference times for up to 100 live events in the current session. It counts measurements of 100 ms or more as missed targets. Demo mode has no live timing samples. The [saved evaluation metrics](backend/ml/models/metrics_latest.json) describe a separate evaluation that uses QIE-calibrated synthetic anomaly examples.

## Configuration and development

The launcher loads defaults from the root [`.env` template](.env.example) after you copy it to `.env`. Existing shell variables take precedence over file values. The launcher sets the ingestion worker and frontend mode according to `--demo`. Keep secrets and private webhook URLs out of Git.

| Setting | Purpose |
|---|---|
| `QIE_RPC_URL`, `QIE_EVM_RPC_URL`, `MEMPOOL_ENABLED`, `QIE_EVM_RPC_ENABLED` | Select the upstream providers and enabled feeds. Keep both providers on the same network. |
| `VALIGUARD_JWT_SECRET` | Set a private random value for persistent sign-in sessions. Local development falls back to a per-process secret. Production requires a valid configured secret. |
| `VALIGUARD_OPERATOR_WALLETS`, `VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST` | Comma-separated wallets allowed to resolve alerts. With an empty list, local development allows verified wallets. Production or strict mode (`1`) denies resolution with an empty list. |
| `VALIGUARD_BRIDGE_CONTRACTS`, `VALIGUARD_FLAGGED_WALLETS` | Additional bridge contracts and addresses to watch |
| `VALIGUARD_ALERT_WEBHOOK_URL` | Optional outbound alert destination. Leave this and the fallback `WEBHOOK_URL` unset to keep simulated alerts local. |

The active dashboard is [`new_frontend/`](new_frontend/). The older `frontend/` directory is retained for reference. The [Next.js proxy](new_frontend/next.config.ts) forwards `/api/*`, `/health` and `/socket.io/` to Flask on port 5000. The [SQLAlchemy database layer](backend/database/db.py) defaults to SQLite and also accepts PostgreSQL connection URLs.

### Tests and build

Run from the project root with the development server stopped. The PowerShell example uses an in-memory database for backend tests and restores the previous setting afterward.

```powershell
$oldDb = $env:DATABASE_URL
try {
    $env:DATABASE_URL = 'sqlite:///:memory:'
    .\venv\Scripts\python.exe -m pytest -q
} finally {
    $env:DATABASE_URL = $oldDb
}
npm.cmd --prefix new_frontend test
npm.cmd --prefix new_frontend run build
```

See [commands.md](commands.md) for the complete HTTP and Socket.IO reference, mainnet receipt checks, simulator scenarios, database backups and resets, and optional model retraining.
