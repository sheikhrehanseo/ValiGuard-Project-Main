# ValiGuard AI | Windows commands and FYP demonstration

Use **PowerShell** in the folder containing [start_project.py](start_project.py). Run the launcher in **Terminal A** and checks in **Terminal B**. Keep the launcher running while you present. In VS Code, press **Ctrl+Shift+V** to open this file as a clickable preview.

[Start and stop](#start-and-stop) · [Live proof](#live-proof) · [Simulation](#simulation) · [API reference](#api-reference) · [QIE endpoints](#qie-endpoints) · [Database](#database) · [First setup](#first-setup) · [Testing and model](#testing-and-model) · [Troubleshooting](#troubleshooting)

**Defense shortcuts** · [Dashboard](http://127.0.0.1:3001/) · [Model health](http://127.0.0.1:5000/health) · [Worker status](http://127.0.0.1:5000/api/v1/qie/node/status) · [QIE status](https://rpc.cosmos.directory/qie/status) · [Explorer](https://mainnet.qie.digital/) · [Check a receipt](#check-a-receipt) · [Read stored results](#read-stored-results)

## Start and stop

Open each terminal in the project root. On this laptop you can use the following command from anywhere.

```powershell
Set-Location -LiteralPath "$HOME\Desktop\Uni\Work-FYP\ValiGuard-Project-Main"
$env:PYTHONUTF8 = '1'
```

**For the defense, start here.** Choose **one** command in Terminal A. No database reset, manual migration, local validator or virtual environment activation is required for a normal start.

| What you want | Command | What runs |
|---|---|---|
| **Real QIE mainnet** | `.\venv\Scripts\python.exe start_project.py` | Live worker, mempools, blocks, receipts and `valiguard.db` |
| **Demo without the HTTP simulator** | `.\venv\Scripts\python.exe start_project.py --demo` | Browser-generated sample feed, Flask on `valiguard_demo.db`, live worker off |
| **Demo with the HTTP simulator** | `.\venv\Scripts\python.exe start_project.py --demo --simulate` | Same sample dashboard plus authenticated test traffic through Flask, the model and the demo database |
| **Real mode with simulation** | Unsupported | `--simulate` alone starts real mode and skips the simulator. Never point the standalone simulator at the live backend. |

Append `--no-browser` to any supported start command to open the dashboard manually. Use `.\venv\Scripts\python.exe start_project.py --help` to show the available switches.

1. Wait for **ValiGuard is running**. Check the printed mode and database. The launcher migrates the selected database, starts Flask and starts Next.js from `new_frontend/`.
2. Open [Dashboard](http://127.0.0.1:3001/) and [API health](http://127.0.0.1:5000/health). In real mode select **Connect wallet** and sign the ValiGuard message with MetaMask. Login requires a message signature and no transfer.
3. **Stop** with **Ctrl+C** in Terminal A. Stop any separate simulator in Terminal B first. Wait for ports 5000 and 3001 to be free before switching modes. Reload the page after switching.

> **What the demo proves.** The demo dashboard generates sample updates about every 3 seconds, even with no HTTP simulator. Its rows and counts need not match the simulator. To prove actual scoring, show the simulator terminal and [read the stored results](#read-stored-results). Use real mode to demonstrate live QIE and authenticated WebSocket delivery. The demo UI can run without a real wallet. Public RPC checks can still use the network in demo mode.

## Live proof

### A two-minute walkthrough

| Step | Open or run | What to point out |
|---|---|---|
| 1. Prove the backend is running | [Health](http://127.0.0.1:5000/health) | `status` should be `ok`. Check `model_loaded` separately. |
| 2. Prove the chain is live | [ValiGuard node](http://127.0.0.1:5000/api/v1/qie/node/status) beside [upstream QIE status](https://rpc.cosmos.directory/qie/status) | Compare `data.node.chain_id` with `result.node_info.network` and the heights. Refresh after 30 seconds. Small differences are normal. |
| 3. Check EVM and pending feeds | [EVM status](http://127.0.0.1:5000/api/v1/qie/evm/status) and [Tendermint mempool](https://rpc.cosmos.directory/qie/unconfirmed_txs) | Look for `data.evm.online`, `block_height` and `result.n_txs`. An empty mempool is a valid response. |
| 4. Verify a real transaction | [Dashboard](http://127.0.0.1:3001/) → **Transactions** → open a confirmed EVM transfer. Copy its hash into [QIE Explorer](https://mainnet.qie.digital/). | Match the parent hash, status and addresses. A single parent may have multiple token movements. Local `#log`, `#tt` and `#msg` suffixes identify movements. Use the copy button. |
| 5. Explain the AI result | **Alerts** → filter by severity → inspect a transaction. Then open **Analytics**. | Show the original trigger, model assessment, volume baseline, sender frequency, UTC timing and measured inference samples when available. |
| 6. Explain validator and bridge data | **Validators** and **Overview → Bridge QIE** | Compare voting power with the [active validator set](https://rpc.cosmos.directory/qie/validators?page=1&per_page=100). Settled native QIE excludes pending, failed, unverified and unrelated token amounts. |

**Run the ten independent connection checks in Terminal B.** These also work while the dashboard is stopped. They check Tendermint status, block, mempool and validators, EVM chain, block, pending interface and balance, explorer transactions and staking validators.

```powershell
.\venv\Scripts\python.exe scripts/check_live_connections.py --timeout 8
$LASTEXITCODE
```

Exit code `0` means all ten checks passed. For `1`, look for the check with `"ok": false`. The balance probe uses the zero address. It does not display your wallet balance.

**Show a compact live status** while Flask is running.

```powershell
$api = 'http://127.0.0.1:5000'
Invoke-RestMethod "$api/health"
$status = (Invoke-RestMethod "$api/api/v1/qie/node/status").data
$status.node | Select-Object chain_id, online, healthy, syncing, height
$status.feed_health
(Invoke-RestMethod "$api/api/v1/qie/evm/status").data.evm | Select-Object online, block_height
```

**Show the live worker advancing.** Run twice, a few blocks apart. The checkpoint appears after the real worker saves its progress. This command omits the internal database key.

```powershell
if (Test-Path -LiteralPath '.\data\ingestion_checkpoint.json') {
    $state = Get-Content -LiteralPath '.\data\ingestion_checkpoint.json' -Raw | ConvertFrom-Json
    $state.PSObject.Properties.Value | Select-Object tm_block_height, evm_block_height, updated_at
}
```

### Check a receipt

Copy the hash of a confirmed EVM transfer from the real dashboard. Paste it when prompted. This queries QIE directly, so you can compare the receipt with the dashboard and explorer. For a token transfer, the receipt's `to` can be the contract. Token recipients appear in the transfer logs.

```powershell
$txHash = (Read-Host 'Paste a confirmed EVM parent hash').Trim()
if ($txHash -notmatch '^0x[0-9a-fA-F]{64}$') { throw 'Use a full EVM hash without a movement suffix.' }
$body = @{ jsonrpc = '2.0'; id = 3; method = 'eth_getTransactionReceipt'; params = @($txHash) } | ConvertTo-Json -Compress
$reply = Invoke-RestMethod -Uri 'https://rpc1mainnet.qie.digital' -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 10
if ($reply.error) { throw $reply.error.message }
if ($null -eq $reply.result) { throw 'This provider returned no receipt for that hash.' }
$reply.result | Select-Object transactionHash, status, from, to, @{Name='Height'; Expression={[Convert]::ToInt64($_.blockNumber, 16)}}
```

Receipt status `0x1` means successful execution and `0x0` means failed execution. A missing receipt alone cannot prove a failed transaction.

### Read stored results

For the simplest live demonstration, sign in, press **F12 → Network → Fetch/XHR**, open **Transactions**, **Alerts** or **Analytics**, and select the **Response** tab for `history`, `alerts` or `daily-stats`. A plain browser tab does not attach the dashboard's bearer token. A `401` on a protected URL is expected.

For printed results in **either mode**, paste this entire block in Terminal B. It signs a one-time login challenge with a temporary in-memory test wallet using the project's existing helper. It reads the running backend's records without submitting transactions, changing alerts or printing the token. This is a separate login from your MetaMask session. To read another protected endpoint, add a line such as `print(read("analytics/open-anomalies"))` above the closing `'@` line.

```powershell
@'
import requests
from scripts.generate_mock_traffic import _get_auth_token

base = "http://127.0.0.1:5000"
headers = {"Authorization": "Bearer " + _get_auth_token(base, 10)}

def read(path):
    reply = requests.get(base + "/api/v1/" + path, headers=headers, timeout=30)
    reply.raise_for_status()
    return reply.json()["data"]

history = read("bridge/history?sort=recent&limit=5")
alerts = read("alerts?limit=3")
print("Transactions:", history["total"], "Alerts:", alerts["total"])
for tx in history["transactions"]:
    print(tx["id"], tx["status"], tx["anomaly_score"], tx["tx_hash"])
for alert in alerts["alerts"]:
    print(alert["severity"], alert["reason"])
if history["transactions"]:
    tx_id = history["transactions"][0]["id"]
    detail = read(f"bridge/history?transaction_id={tx_id}&limit=1")["transactions"][0]
    print("Latest model:", detail["model_version"])
    print("Reason:", detail["reason"])
    print("Observed states:", detail["status_history"])
'@ | .\venv\Scripts\python.exe -
```

**Projector privacy.** Show the response for a data request. Keep `.env`, wallet recovery phrases, private keys, browser storage, request headers, the `auth/verify` response and Socket.IO authentication frames off screen.

## Simulation

For the automatic continuous simulator, use `--demo --simulate` in Terminal A. To control rate, duration or scenarios, start **only** the following in Terminal A.

```powershell
.\venv\Scripts\python.exe start_project.py --demo
```

Confirm Terminal A says **demo** and **valiguard_demo.db**. The standalone script sends writes to whichever API is listening. Leave external alert webhooks unset for a private rehearsal. Choose **one** example in Terminal B.

```powershell
# Mixed traffic for about a minute
.\venv\Scripts\python.exe scripts/generate_mock_traffic.py --api-url http://127.0.0.1:5000 --rate 1 --duration 60 --seed 7
```

```powershell
# Warm up with normal transfers, then submit a large transfer
.\venv\Scripts\python.exe scripts/generate_mock_traffic.py --api-url http://127.0.0.1:5000 --scenarios normal --rate 1 --duration 20
.\venv\Scripts\python.exe scripts/generate_mock_traffic.py --api-url http://127.0.0.1:5000 --scenarios large-sweep --rate 1 --duration 1
```

```powershell
# Repeated sends from one address, including repeated amounts
.\venv\Scripts\python.exe scripts/generate_mock_traffic.py --api-url http://127.0.0.1:5000 --scenarios burst,replay --duration 15
```

```powershell
# Optional scenario check. This also writes warm-up and test rows.
.\venv\Scripts\python.exe scripts/generate_mock_traffic.py --api-url http://127.0.0.1:5000 --verify
```

- `--scenarios` accepts `normal`, `large-sweep`, `burst` and `replay` in a comma-separated list. `--duration 0` runs until Ctrl+C. `--rate` controls single-transfer pacing. Bursts run in groups and the continuous loop caps sends at 90 per minute.
- `--verify` checks target tiers. A `MISS` returns a nonzero exit code. Actual scores depend on history, time and model behavior. Read the printed score and reason. Simulated hashes have no corresponding mainnet explorer entry.
- Normal/Low is below 40. **Medium** starts at 40, **High** at 60 and **Critical** at 80. The three upper tiers generate automatic alerts. Unscored records are shown separately.
- Run [Read stored results](#read-stored-results) before and after. The demo worker is off, so HTTP simulator records can remain pending. No on-chain confirmation is generated.

## API reference

**Local addresses.** [Next.js dashboard](http://127.0.0.1:3001/) · [Contact page](http://127.0.0.1:3001/contact) · [Flask API index](http://127.0.0.1:5000/) · [Proxied health check](http://127.0.0.1:3001/health). Dashboard sections use the sidebar on `/`. Next.js forwards `/api/*`, `/health` and `/socket.io/` to Flask. Use the same browser hostname throughout a login.

### Public GET links

| Method and path | What you can verify |
|---|---|
| [GET /](http://127.0.0.1:5000/), [GET /dashboard](http://127.0.0.1:5000/dashboard), [GET /dashboard.html](http://127.0.0.1:5000/dashboard.html) | API information JSON. The actual dashboard runs on port 3001. |
| [GET /health](http://127.0.0.1:5000/health) | Service, timestamp, model loaded |
| [GET /api/v1/qie/node/status](http://127.0.0.1:5000/api/v1/qie/node/status) | Chain ID, height, synchronization, model and feed health |
| [GET /api/v1/qie/evm/status](http://127.0.0.1:5000/api/v1/qie/evm/status) | EVM connection and latest block height |
| [GET /api/v1/qie/account/{address}](http://127.0.0.1:5000/api/v1/qie/account/0x0000000000000000000000000000000000000000) | Public example using the zero address. Replace it with a public `0x…` or `qie1…` address. Check `data.success` before reading `balance` and `denom`. |

### Login and authenticated GET requests

Use `http://127.0.0.1:5000` plus the path below. POST bodies are JSON. Protected requests use `Authorization: Bearer <JWT>`. The dashboard manages this automatically. A raw API key is unnecessary.

| Method | Full path | Access and inputs |
|---|---|---|
| POST | `/api/v1/auth/request-nonce` | Public. Send `address`, a 40-hex-digit EVM address with `0x` prefix. Returns a single-use nonce and message valid for 5 minutes. |
| POST | `/api/v1/auth/verify` | Public. Send `address`, `nonce` and the EIP-191 `signature` of the exact message. Returns JWT, expiry and operator flag. |
| GET | `/api/v1/auth/me` | Signed in. Current wallet address, expiry and `is_operator`. |
| GET | `/api/v1/qie/validator/info?address=<operator_address>` | Signed in. Use a validator operator address from the staking response. Inspect `found` and `details`. |
| GET | `/api/v1/bridge/history?limit=5&offset=0&sort=recent` | Signed in. Returns `data.transactions`. Use `transaction_id=<id>` to include stored model features, version and status history. |
| GET | `/api/v1/alerts?resolved=false&limit=5` | Signed in. Trigger reason, model reason, severity, status and related transaction. |
| GET | `/api/v1/analytics/open-anomalies` | Signed in. Open anomalies in the rolling 24-hour window. |
| GET | `/api/v1/analytics/daily-stats` | Signed in. Optional `date=YYYY-MM-DD` in UTC. Daily totals, seven-day traffic, risk tiers, bridge routes and liquidity. |
| GET | `/api/v1/analytics/model-accuracy` | Signed in. Saved model evaluation from `metrics_latest.json`. Check `anomaly_eval_source` before explaining accuracy. |
| GET | `/api/v1/analytics/validator-stats` | Signed in. Validator totals and activity, voting power and source, node and bridge summaries. |

**History and alert filters.** Both support `transaction_id`, `tx_hash`, `severity`, `from`, `to`, `limit` (1–100) and `offset` (0 or greater). Dates accept `YYYY-MM-DD` or ISO timestamps. History also accepts `source_chain`, `flagged=true|false` and `sort=timestamp|recent`. Alerts also accept `alert_id` and `resolved=true|false`. URL-encode a movement suffix such as `#log2` as `%23log2`.

### Requests that change data

**Reference only during a live presentation.** Scoring and validation save records. Use the simulator on the demo database for a write demonstration. The broadcast route can submit a real network transaction.

| Method | Full path | Access, body and effect |
|---|---|---|
| POST | `/api/v1/bridge/validate-cross-chain` | Signed in. `transaction_hash`, `source_chain`, `dest_chain`, positive `amount`, optional `sender`, `receiver`, `timestamp`. Validates, scores and persists. |
| POST | `/api/v1/bridge/anomaly-score` | Signed in. Requires a new `transaction_hash`. Supply `amount`, `sender`, `receiver`, `source_chain` and `dest_chain` for useful scoring. Simulator uses this endpoint. Duplicate hashes can return `409`. |
| POST | `/api/v1/bridge/alert` | Signed in. `transaction_hash`, `severity` (medium/high/critical), `reason` and optional `timestamp`. Creates a manual alert. |
| PATCH | `/api/v1/alerts/<int:alert_id>/resolve` | Operator. Replace the placeholder with the numeric alert ID. Resolves one alert. |
| POST or PATCH | `/api/v1/alerts/resolve-bulk` | Operator. Body `{"alert_ids":[1,2]}` resolves matching open alerts. |
| POST | `/api/v1/qie/transaction/broadcast` | Signed in. Signed EVM `raw_tx` or structured `tx_type`, `from_address`, `to_address`, `amount` and optional `memo`. **Do not use for login or testing.** |

**Socket.IO.** The dashboard connects through `/socket.io/` with JWT authentication. In real mode open **F12 → Network → WS**, reload, select the Socket.IO connection and look at incoming messages. If the transport falls back to polling, inspect Fetch/XHR. The server emits `new_transaction`, `new_anomaly`, `new_alert`, `alert_resolved` and `node_status`. Pausing the visible feed leaves alert delivery active.

**Outbound alerts.** The backend can POST JSON to `VALIGUARD_ALERT_WEBHOOK_URL` or its fallback `WEBHOOK_URL`. This optional destination is configured locally. Treat the URL as private.

## QIE endpoints

These are the upstream services configured for this Windows project. The public browser links work independently of Flask. A provider can return empty results or temporarily restrict a method.

| Source | Direct links and requests used |
|---|---|
| Tendermint · `QIE_RPC_URL` | `https://rpc.cosmos.directory/qie` · [Status](https://rpc.cosmos.directory/qie/status) · [Peer information](https://rpc.cosmos.directory/qie/net_info) · [Latest block](https://rpc.cosmos.directory/qie/block) · [Unconfirmed transactions](https://rpc.cosmos.directory/qie/unconfirmed_txs) · [Validators](https://rpc.cosmos.directory/qie/validators?page=1&per_page=100) |
| EVM · `QIE_EVM_RPC_URL` | `https://rpc1mainnet.qie.digital` accepts JSON-RPC POST. Use the commands below. Chain ID `1990` in decimal, `0x7c6` in hex. Tendermint reports `qie_1990-1`. |
| Explorer | [Home](https://mainnet.qie.digital/) · [Transactions](https://mainnet.qie.digital/txs) · [Validators](https://mainnet.qie.digital/validators) |
| Explorer API · `QIE_EXPLORER_API_URL` | `https://mainnet.qie.digital/api/v2` · [Recent](https://mainnet.qie.digital/api/v2/main-page/transactions) · [Transactions](https://mainnet.qie.digital/api/v2/transactions) · [Pending](https://mainnet.qie.digital/api/v2/transactions?filter=pending) · [Token transfers](https://mainnet.qie.digital/api/v2/token-transfers) |
| Bridge discovery and activity | [Smart contracts](https://mainnet.qie.digital/api/v2/smart-contracts?q=Bridge) · [Bridge search](https://mainnet.qie.digital/api/v2/search?q=bridge) · Explorer API paths `/addresses/{address}` and `/addresses/{address}/counters` |
| Validator directory · `QIE_VALIDATOR_DIRECTORY_URL` | [QIE validator directory](https://validators.cosmos.directory/chains/qie) |
| Cosmos REST · `QIE_COSMOS_REST_URL` | `https://rest.cosmos.directory/qie` · [Staking validators](https://rest.cosmos.directory/qie/cosmos/staking/v1beta1/validators?pagination.limit=200) · `/cosmos/staking/v1beta1/validators/{operator_address}` · `/cosmos/bank/v1beta1/balances/{address}` |
| IBC channel discovery | [Channels](https://rest.cosmos.directory/qie/ibc/core/channel/v1/channels?pagination.limit=100) · [Channel 0 counterparty](https://rest.cosmos.directory/qie/ibc/core/channel/v1/channels/channel-0/ports/transfer/client_state) · Cosmos REST path `/ibc/core/channel/v1/channels/{channel_id}/ports/{port_id}/client_state` |

**Read chain ID and latest EVM height directly.** Run in PowerShell with internet access. Opening the bare EVM server in a browser sends GET and may fail even when the RPC works.

```powershell
$evm = 'https://rpc1mainnet.qie.digital'
$body = '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'
$r = Invoke-RestMethod -Uri $evm -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 10
if ($r.error) { throw $r.error.message }
[Convert]::ToInt64($r.result, 16)

$body = '{"jsonrpc":"2.0","id":2,"method":"eth_blockNumber","params":[]}'
$r = Invoke-RestMethod -Uri $evm -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 10
if ($r.error) { throw $r.error.message }
[Convert]::ToInt64($r.result, 16)
```

**Other protocol calls in the project**

| Interface | Methods and purpose |
|---|---|
| Tendermint RPC | `status`, `block`, `block_results`, `unconfirmed_txs`, `tx_search` and `abci_query` for synchronization, pending observations, execution outcomes, reconciliation, validators and balances. The validator set uses paged `GET /validators`. |
| EVM reads | `eth_chainId`, `eth_blockNumber`, `eth_syncing`, `eth_getBlockByNumber` (latest, numbered and pending), `txpool_content` when supported, `eth_getTransactionByHash`, `eth_getTransactionReceipt`, `eth_getBalance`, `eth_getTransactionCount`, `eth_getCode` and `eth_call` for token metadata and bridge status. |
| Wallet | MetaMask via ethers. `eth_accounts`, `eth_requestAccounts`, `accountsChanged` and `personal_sign` for the login challenge. |
| Network writes | `eth_sendRawTransaction` and `broadcast_tx_sync` belong to the explicit broadcast path. Monitoring and login do not require them. |

## Database

**Normal startup already runs Alembic.** The defaults are `valiguard.db` for real mode and `valiguard_demo.db` for demo mode. A separate PowerShell window does not inherit the launcher's demo selection. The database CLI reads `DATABASE_URL`, even when Terminal A is running `--demo`.

### Inspect, initialize and back up

Use a fresh terminal for maintenance. Use these readouts with the normal root `.env` for the live database.

```powershell
.\venv\Scripts\python.exe backend/manage_db.py health
.\venv\Scripts\python.exe backend/manage_db.py stats
.\venv\Scripts\python.exe -m alembic -c backend/alembic.ini current
.\venv\Scripts\python.exe -m alembic -c backend/alembic.ini heads
```

For an **empty or existing database**, stop the app and use the migration command to initialize or upgrade it without deliberately dropping data. The two commands below are alternatives.

```powershell
.\venv\Scripts\python.exe backend/manage_db.py migrate
# Equivalent Alembic command from the project root
.\venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
```

`.\venv\Scripts\python.exe backend/manage_db.py init` creates missing ORM tables. It does not record the Alembic revision. On a new installation use **migrate** or the launcher first to avoid a later “table already exists” error.

**Backup before a reset.** Stop the launcher and simulator. This block takes a consistent SQLite snapshot of each existing default database, including committed WAL changes, and copies the live checkpoint. Check the printed backup folder before continuing.

```powershell
@'
from pathlib import Path
from datetime import datetime
import shutil, sqlite3

folder = Path("backups") / datetime.now().strftime("before-reset-%Y%m%d-%H%M%S")
folder.mkdir(parents=True, exist_ok=False)
for name in ("valiguard.db", "valiguard_demo.db"):
    path = Path(name)
    if path.is_file():
        source = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        target = sqlite3.connect(folder / name)
        try:
            source.backup(target)
            if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise RuntimeError("Snapshot check failed for " + name)
            print("Verified", folder / name)
        finally:
            target.close()
            source.close()
checkpoint = Path("data/ingestion_checkpoint.json")
if checkpoint.is_file():
    print("Checkpoint", shutil.copy2(checkpoint, folder))
'@ | .\venv\Scripts\python.exe -
if ($LASTEXITCODE -ne 0) { throw 'Backup failed. Stop here.' }
```

The project also offers `.\venv\Scripts\python.exe backend/manage_db.py backup --dir backups` for a closed SQLite file. It copies only the main file. Prefer the snapshot above if a `-wal` file remains. The existing CLI command `.\venv\Scripts\python.exe backend/manage_db.py export --dir exports` writes table CSVs. These may contain wallet addresses. This is separate from the dashboard.

### Reset live data and restart

**Destructive.** Use only when intentionally clearing the live history, alerts, scores, bridges and validator rows. Stop both terminals' running processes and verify the backup first. Never use a reset to troubleshoot a temporary RPC outage.

[reset_database.py](scripts/reset_database.py) drops tables in the root `valiguard.db` without prompting and then calls Alembic. The block below explicitly aligns Alembic with that file and asks for confirmation. It assumes the default SQLite paths. Skip it for custom databases.

```powershell
if ((Read-Host 'Type RESET LIVE to erase valiguard.db') -eq 'RESET LIVE') {
    $oldDb = $env:DATABASE_URL
    try {
        $env:DATABASE_URL = 'sqlite:///./valiguard.db'
        .\venv\Scripts\python.exe scripts/reset_database.py
        if ($LASTEXITCODE -ne 0) { throw 'Reset failed. Check migration output.' }
        if (Test-Path -LiteralPath '.\data\ingestion_checkpoint.json') {
            Remove-Item -LiteralPath '.\data\ingestion_checkpoint.json' -ErrorAction Stop
        }
        .\venv\Scripts\python.exe start_project.py
    } finally {
        $env:DATABASE_URL = $oldDb
    }
}
```

To reset without starting, omit the `start_project.py` line. Clearing the checkpoint starts block scanning near the current head. It does not rebuild the entire chain history. Previously saved live records survive an ordinary restart without a reset.

### Demo database only

**Do not use `scripts/reset_database.py` for demo data.** Use this block to check the demo database. For an intentional reset or sample seed, uncomment only the desired line after taking a backup. Stop the app before running maintenance. The reset command asks you to type `yes`. The `finally` block restores the previous shell setting.

```powershell
$oldDb = $env:DATABASE_URL
try {
    $env:DATABASE_URL = 'sqlite:///./valiguard_demo.db'
    .\venv\Scripts\python.exe backend/manage_db.py migrate
    if ($LASTEXITCODE -ne 0) { throw 'Demo migration failed.' }
    .\venv\Scripts\python.exe backend/manage_db.py health

    # Optional destructive reset of the selected demo database
    # .\venv\Scripts\python.exe backend/manage_db.py reset

    # Optional one-time sample rows on an empty demo database
    # .\venv\Scripts\python.exe backend/manage_db.py seed

    .\venv\Scripts\python.exe backend/manage_db.py stats
} finally {
    $env:DATABASE_URL = $oldDb
}
```

Start again with `.\venv\Scripts\python.exe start_project.py --demo` or add `--simulate`. Seed data is inserted directly. Use the HTTP simulator to demonstrate the actual model and authentication flow.

## First setup

Skip this section on an already working laptop. The installed environment checked here used Python 3.12.7 and Node.js 24.12.0. Keep the root `.env` private. If moving to another machine, **include `new_frontend/`**. This workspace's `.gitignore` excludes it and the launcher explicitly uses it.

```powershell
# From the project root. Create the environment only if missing.
if (-not (Test-Path -LiteralPath '.\venv\Scripts\python.exe')) {
    py -3.12 -m venv venv
}
.\venv\Scripts\python.exe --version
.\venv\Scripts\python.exe -m pip install -r requirements.txt
node --version
npm.cmd --version
npm.cmd --prefix new_frontend ci
if (-not (Test-Path -LiteralPath '.\.env')) {
    Copy-Item -LiteralPath '.\.env.example' -Destination '.\.env'
}
```

Before first login, set a private random `VALIGUARD_JWT_SECRET` in the root `.env`. Keep existing working values. The sample file supplies public QIE URLs and the two database defaults. In a private terminal, this optional command generates a value for that setting.

```powershell
.\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

**Configuration checklist**

| Setting | Expected behavior |
|---|---|
| `DATABASE_URL`, `DEMO_DATABASE_URL` | `sqlite:///./valiguard.db` and `sqlite:///./valiguard_demo.db` must point to different files. |
| `VALIGUARD_CHECKPOINT_PATH` | `./data/ingestion_checkpoint.json` in real mode. Launcher disables it for demo. |
| `QIE_RPC_PROTOCOL`, `QIE_CHAIN_ID`, `MEMPOOL_ENABLED`, `QIE_EVM_RPC_ENABLED` | `tendermint`, `qie_1990-1`, `1` and `1` respectively. See [QIE endpoints](#qie-endpoints) for public URLs. |
| `VALIGUARD_INGESTION_WORKER`, `NEXT_PUBLIC_DEMO_MODE` | Launcher sets `1` and `false` for real, `0` and `true` for demo. Restart when changing modes. |
| `FRONTEND_ORIGIN`, `NEXT_PUBLIC_API_URL` | Local ports 3001 and 5000. `VALIGUARD_BACKEND_URL` takes precedence for Next.js rewrites. |
| `VALIGUARD_OPERATOR_WALLETS`, `VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST` | Control who can resolve alerts. Check `is_operator` in `/api/v1/auth/me`. |
| `VALIGUARD_ML_DETECTOR`, `VALIGUARD_FLAGGED_WALLETS`, `VALIGUARD_WATCHLIST_PATH`, `VALIGUARD_BRIDGE_CONTRACTS` | Optional detector, watchlist and registered contract settings. |

### Manual startup and production build

The launcher is the easiest way to start both processes. For debugging real mode manually, use separate terminals in the root, with the application's normal live `.env`. Do not run the launcher at the same time.

```powershell
# Terminal A, real backend
.\venv\Scripts\python.exe backend/manage_db.py migrate
if ($LASTEXITCODE -eq 0) {
    $env:VALIGUARD_INGESTION_WORKER = '1'
    $env:MEMPOOL_ENABLED = '1'
    .\venv\Scripts\python.exe -m backend.app
}
```

```powershell
# Terminal B, development frontend
$env:NEXT_PUBLIC_DEMO_MODE = 'false'
npm.cmd --prefix new_frontend run dev
```

To run the optimized frontend **instead of** the dev server, stop the dev server first. Build for the intended mode. The public demo flag is compiled into the frontend. Use a backend with the matching database and worker settings.

```powershell
$env:NEXT_PUBLIC_DEMO_MODE = 'false'  # 'true' for a demo build
npm.cmd --prefix new_frontend run build
if ($LASTEXITCODE -eq 0) { npm.cmd --prefix new_frontend run start }
```

### QIE orchestration

Windows uses remote QIE RPCs. Run these independently of the launcher to show the Python orchestration module. The first command previews settings, the second performs one remote check, and the last verifies remote synchronization with retries.

```powershell
.\venv\Scripts\python.exe backend/qie_setup_manager.py setup --target remote --dry-run
.\venv\Scripts\python.exe backend/qie_setup_manager.py status --target remote --remote-sync-check --no-wait-sync
.\venv\Scripts\python.exe backend/qie_setup_manager.py setup --target remote
```

Remote verification does not deploy or register a local validator. Optional commands for explaining the other targets follow.

```powershell
.\venv\Scripts\python.exe backend/qie_setup_manager.py --help
.\venv\Scripts\python.exe backend/qie_setup_manager.py resources
.\venv\Scripts\python.exe backend/qie_setup_manager.py network
.\venv\Scripts\python.exe backend/qie_setup_manager.py setup --target docker --dry-run
.\venv\Scripts\python.exe backend/qie_setup_manager.py setup --target wsl --dry-run
.\venv\Scripts\python.exe backend/qie_setup_manager.py setup --target local --dry-run
```

Removing `--dry-run` on self-hosted targets can write configuration and start a node. Docker generates `Dockerfile.qie` and `docker-compose.qie.yml`. WSL expects an installed and configured Linux node. `local` targets Linux. The setup manager uses [QIE releases](https://github.com/qieadmin/qiev3-mainnet/releases) with `QIE_RELEASE_TAG`, optional `QIE_GENESIS_URL`, `QIE_SEEDS` and `QIE_PERSISTENT_PEERS`. A self-hosted node commonly exposes [Tendermint status](http://127.0.0.1:26657/status) and EVM RPC on port 8545. These ports are unnecessary for Windows remote mode.

## Testing and model

Run from the root. The temporary database setting keeps test imports away from the live database. The launcher and simulator can stay stopped.

```powershell
$oldDb = $env:DATABASE_URL
$oldCheckpoint = $env:VALIGUARD_CHECKPOINT_PATH
try {
    $env:DATABASE_URL = 'sqlite:///:memory:'
    $env:VALIGUARD_CHECKPOINT_PATH = ''
    .\venv\Scripts\python.exe -m pytest -q --disable-warnings --tb=short
} finally {
    $env:DATABASE_URL = $oldDb
    $env:VALIGUARD_CHECKPOINT_PATH = $oldCheckpoint
}
npm.cmd --prefix new_frontend test
```

**Show trained model evidence** without retraining.

```powershell
Get-Item -LiteralPath '.\backend\ml\models\isolation_forest_latest.joblib' | Select-Object Name,Length,LastWriteTime
Get-Content -LiteralPath '.\backend\ml\models\metrics_latest.json' -Raw | ConvertFrom-Json |
    Select-Object model_version, split_mode, anomaly_eval_source, train_samples, test_samples, accuracy, precision, recall, f1_score, mean_inference_ms
.\venv\Scripts\python.exe backend/ml/train_model.py --help
```

The saved metrics describe the model's evaluation dataset. The current file labels the anomaly examples `qie_calibrated_synthetic`. Use the real dashboard's inference panel for current session timings. An empty sample list is possible before new scored events arrive.

**Optional retraining changes files.** Back up `backend/ml/models/` first. Training replaces the latest model, metrics and training CSV. Restart the backend afterward. These commands are alternatives and are unnecessary for a normal demonstration.

| Task | Command |
|---|---|
| Synthetic training | `.\venv\Scripts\python.exe backend/ml/train_model.py` |
| Persisted transaction training, at least 50 normal rows | `.\venv\Scripts\python.exe backend/ml/train_model.py --from-db --limit 5000 --train-ratio 0.8` |
| Training with tuning | `.\venv\Scripts\python.exe backend/ml/train_model.py --from-db --limit 5000 --tune` |

## Troubleshooting

| Symptom | First action |
|---|---|
| Port 3001 or 5000 is busy | Run `Get-NetTCPConnection -LocalPort 3001,5000 -State Listen -ErrorAction SilentlyContinue \| Select-Object LocalPort,OwningProcess`. Stop the previous launcher with Ctrl+C. |
| Health works but QIE shows Offline or #0 | Run the ten checks and compare upstream status. Flask can be reachable while QIE is unavailable. A failed probe can remain cached for 30 seconds. Recheck before restarting. |
| WebSocket connected, mempool unavailable | The socket connects your browser to Flask. Check the upstream feeds separately. `empty` means no pending entries were returned. `unavailable` means no usable pending feed was obtained. |
| EVM receipts unknown | Wait for a nonempty EVM block and a receipt check. Check the worker and EVM status. A demo backend has no live worker. |
| Wallet balance unavailable | Check `data.success` on the account API. A failed query does not establish a zero balance. |
| Protected endpoint returns 401 or 403 | For 401 reconnect the wallet and sign in. For 403 check operator permissions. Use the dashboard's authenticated request to display protected results. |
| Demo numbers differ from the simulator | The demo UI generates its own examples. Use the simulator output and [stored results](#read-stored-results) for backend proof. |
| No new mainnet transfers or bridge chart at zero | Compare two block heights and check the live checkpoint. A block may contain zero transactions. Only verified settled native QIE contributes to bridge liquidity. |
| Model unavailable | Check `/health` and the latest model file. Verify the project's Python environment. Avoid retraining or resetting the database during the defense. |

**Where to show the implementation** — [launcher](start_project.py) · [Flask routes](backend/app.py) · [wallet login](backend/auth/routes.py) · [Socket.IO](backend/socket_manager.py) · [QIE RPCs](backend/qie_node_manager.py) · [ingestion](backend/ingestion/worker.py) · [scoring](backend/ml/anomaly_model.py) · [simulator](scripts/generate_mock_traffic.py) · [dashboard](new_frontend/src/app/page.js) · [proxy](new_frontend/next.config.ts) · [database CLI](backend/manage_db.py).
