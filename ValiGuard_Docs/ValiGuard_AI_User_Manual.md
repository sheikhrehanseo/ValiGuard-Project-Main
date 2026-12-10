## Chapter X: User Manual

> **Document Integration Note:** This chapter documents the **ValiGuard AI Console** implemented in `new_frontend` (`valiguard-console`, served on port `3001`) and continues the University of Lahore Final Year Project documentation following Chapters 1–4 in [ValiGuard_AI_Phase_1_Documentation.md](./ValiGuard_AI_Phase_1_Documentation.md). Replace `X` with the final chapter number (for example, `6` or `7`) when compiling the complete thesis document, and place captured PNG screenshots into a `screenshots/` subfolder next to this file (or embed them directly in your word processor).

---

### X.1 Introduction

#### X.1.1 Purpose of the User Manual
This User Manual provides complete operational instructions for deploying, authenticating, navigating, and managing the **ValiGuard AI** validator security monitoring console (`new_frontend`). It is written for blockchain validator operators, network administrators, security analysts, and project evaluators who interact with the system's web interface and startup tooling.

By following this manual, users will be able to:
1. Configure and launch the full ValiGuard AI stack (Flask REST/Socket.IO backend and Next.js dashboard) in either **Live Mode** (QIE Mainnet) or **Demo Mode** (simulated preview).
2. Authenticate securely using an EVM Web3 wallet (MetaMask) via EIP-191 nonce signing without entering passwords or exposing private keys.
3. Monitor node synchronization, 7-day transaction/bridge volume, risk distributions, live scored transactions, and validator consensus participation.
4. Investigate AI-generated anomaly explanations, filter historical incidents, and resolve security alerts individually or in bulk.

#### X.1.2 Intended Audience and Access Roles
The console distinguishes between three interaction states based on authentication and operator allowlist configuration:

**Table X.1: User Roles and Console Capabilities**

| Role / State | Authentication Requirement | Permitted Actions in `new_frontend` |
| :--- | :--- | :--- |
| **Unauthenticated Visitor** | None (before wallet sign-in) | View public QIE node block height and sync status, read **QIE news** briefings, preview sample 7-day network traffic, check **Profile** session status, and submit a **Contact support** request. |
| **Read-Only Authenticated User** | Signed EIP-191 wallet challenge (address not in `VALIGUARD_OPERATOR_WALLETS` when allowlist is enforced) | Full access to live WebSocket feeds, KPI metrics, 7-day traffic & risk charts, paginated **Transactions**, **Analytics** & bridge routes, **Validators**, and **Alerts** filtering/history. Alert resolution controls remain hidden (`Read-Only Session`). |
| **Authorized Validator Operator** | Signed EIP-191 wallet challenge (`is_operator: true`) | All Read-Only capabilities plus single-click **Resolve** and multi-select **Resolve Selected** bulk alert resolution across **Overview**, **Alerts**, and live toast notifications. |

---

### X.2 System Prerequisites and Environment Setup

#### X.2.1 Software and Hardware Prerequisites
Before launching ValiGuard AI, ensure the host environment satisfies the following requirements:
* **Operating System:** Windows 10/11 (with PowerShell; WSL2 recommended if running a local `qied` validator node) or Linux/macOS.
* **Python Runtime:** Python **3.12+** with virtual environment (`venv`) and packages installed from `requirements.txt` (`requests`, `flask`, `flask-socketio`, `scikit-learn`, `sqlalchemy`, `alembic`, `eth-account`, `pyjwt`, etc.).
* **Node.js Runtime:** Node.js **20.9+** and `npm` for building and running the Next.js 16 (`new_frontend`) console.
* **Web Browser & Wallet:** Modern Chromium, Firefox, or Edge browser with the **MetaMask** (or compatible EIP-1193) wallet extension installed for Live Mode sign-in.
* **Recommended Host Resources (when co-located with a local `qied` node):** Minimum 8 GB RAM and 100 GB SSD storage, plus stable low-latency internet connectivity.

#### X.2.2 Initial Installation
Run the following commands from the repository root (`ValiGuard-Project-Main`):

1. **Create and populate the Python virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(On Linux/WSL, activate with `source venv/bin/activate`.)*

2. **Install `new_frontend` Node.js dependencies:**
   ```powershell
   cd new_frontend
   npm ci
   cd ..
   ```

#### X.2.3 Environment Configuration
Copy `.env.example` to `.env` in the repository root and configure parameters as needed:

**Table X.2: Key Configuration Variables for Users and Operators**

| Variable | Default / Example | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | `sqlite:///./valiguard.db` | Primary database connection string (SQLite for local runs, PostgreSQL for production). |
| `DEMO_DATABASE_URL` | `sqlite:///./valiguard_demo.db` | Isolated database automatically used when launching with `--demo`. |
| `QIE_RPC_URL` | `https://rpc.cosmos.directory/qie` | Tendermint RPC endpoint (set to `http://localhost:26657` when monitoring a local `qied` node). |
| `QIE_EVM_RPC_URL` | `https://rpc1mainnet.qie.digital` | Standard EVM JSON-RPC endpoint (set to `http://localhost:8545` for a local node). |
| `QIE_CHAIN_ID` | `qie_1990-1` | Target QIE Network chain identifier (EVM Chain ID `1990`). |
| `VALIGUARD_OPERATOR_WALLETS` | *(empty in dev)* | Comma-separated `0x...` addresses permitted to resolve alerts (`is_operator`). |
| `VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST` | `0` | Set to `1` to deny alert resolution unless the wallet is explicitly listed in `VALIGUARD_OPERATOR_WALLETS`. |
| `VALIGUARD_JWT_SECRET` | *(random per process in dev)* | Strong secret (>= 16 characters) required in production to sign 24-hour HS256 JWT tokens. |
| `VALIGUARD_BACKEND_URL` | `http://127.0.0.1:5000` | Upstream Flask backend URL proxied by Next.js `/api/*`, `/health`, and `/socket.io/`. |
| `NEXT_PUBLIC_DEMO_MODE` | `false` | Set to `true` only for simulated demo previews (`Demo data` badge in UI). |
| `NEXT_PUBLIC_SUPPORT_EMAIL` | *(unset)* | Optional email address used by `/contact` to generate a `mailto:` draft instead of copying to clipboard. |

---

### X.3 Launching the Application

#### X.3.1 Live QIE Mainnet Mode (Recommended)
1. *(Optional pre-flight check)* Verify all 10 live QIE RPC, EVM RPC, Explorer v2, and Cosmos REST endpoints are reachable:
   ```powershell
   .\venv\Scripts\python.exe scripts/check_live_connections.py
   ```
   A return code of `0` confirms all network checks passed without modifying the database or broadcasting any transactions.

2. **Start the full ValiGuard stack** using the canonical launcher from the repository root:
   ```powershell
   # Windows
   .\venv\Scripts\python.exe start_project.py
   ```
   ```bash
   # Linux / WSL
   ./venv/bin/python start_project.py
   ```
   The launcher executes Alembic database migrations (`alembic upgrade head`), starts the Flask + Socket.IO API on **`http://127.0.0.1:5000`**, starts the `new_frontend` Next.js server on **`http://127.0.0.1:3001`**, and opens **`http://localhost:3001`** automatically in the default browser. Pass `--no-browser` if you prefer to open the URL manually.

#### X.3.2 Demo / Preview Mode (Simulated Data)
To evaluate the interface without connecting to live QIE mainnet ingestion or contaminating the live database:
```powershell
.\venv\Scripts\python.exe start_project.py --demo --simulate
```
* `--demo` switches the frontend build/runtime flag (`NEXT_PUBLIC_DEMO_MODE=true`), disables the live `IngestionWorker`, and isolates records inside `valiguard_demo.db`.
* `--simulate` additionally starts `scripts/generate_mock_traffic.py` to generate synthetic HTTP traffic against the local demo API.
* To run a frontend-only UI preview inside `new_frontend` without starting the backend:
  ```powershell
  cd new_frontend
  $env:NEXT_PUBLIC_DEMO_MODE = 'true'
  npm run dev
  ```
  *(Note: When returning to Live Mode in the same PowerShell session, stop the server, clear `$env:NEXT_PUBLIC_DEMO_MODE`, and restart.)*

#### X.3.3 Manual Startup and Production Verification
If starting services separately during development or deployment:
1. **Start Backend:** `.\venv\Scripts\python.exe -m backend.app` (listens on port `5000`).
2. **Start Frontend (`new_frontend`):**
   * Development: `npm run dev` (serves port `3001`).
   * Production build & verification:
     ```powershell
     cd new_frontend
     npm test
     npm run build
     npm start
     ```

---

### X.4 Console Layout and Navigation

Upon opening `http://localhost:3001`, ValiGuard AI renders a dark-themed operational workspace built around a fixed left navigation rail, a persistent top bar, and a scrollable main content canvas.

> **[UI Screenshot Placeholder — Figure X.1]**  
> **Screen / State to Capture:** Initial landing screen (`Overview` tab) in **Live mode** before connecting a wallet. Capture the left sidebar showing `QIE node` block height and sync status, the top bar with `Live mode` and the `Connect wallet` button, the `Socket/API` feed indicator, and the locked telemetry cards (`Connect your wallet for live history` / `Preview sample history`).  
> **Suggested Image Path:** `![ValiGuard AI Initial Unauthenticated Overview](./screenshots/01_overview_unauthenticated.png)`

**Figure X.1: ValiGuard AI Console Initial State Prior to Wallet Authentication**

#### X.4.1 Left Navigation Rail (Sidebar)
The left sidebar (`240 px` wide on desktop; accessible via a slide-over drawer on mobile viewports below `768 px`) contains:
1. **Brand Header:** Displays the **ValiGuard** shield emblem and wordmark.
2. **Workspace Context Card:** Identifies the active network context (`QIE network` — `Validator workspace`).
3. **Monitoring Navigation Links:**
   * **Overview:** Single-pane operational triage combining KPIs, 7-day traffic, risk distribution, active alerts, validator voting power, and recent transactions.
   * **Transactions:** Full paginated feed (`15` per page) with transaction types, entry lifecycle flags, and risk badges.
   * **Analytics:** 24-hour mean risk score, ML inference & WebSocket latency, peak TPS, 7-day transaction bar chart, settled bridge liquidity chart, and paginated bridge routes (`5` per page).
   * **Validators:** Paginated card grid (`6` per page) of active and standby QIE validators.
   * **QIE news:** Built-in reference briefings explaining node consensus, anomaly scoring, voting power, and verified bridge routes.
   * **Alerts:** Searchable, filterable incident audit log (`50` per page) with single and bulk alert resolution. Displays a live numeric count badge whenever unresolved alerts are present after sign-in.
4. **Node Status Readout (`QIE node`):** Continuously displays the latest observed block height (e.g., `#1,245,032` or `—` when offline) alongside a color-coded status indicator:
   * **Green dot (`Synced`):** Node is online and caught up with chain tip.
   * **Yellow dot (`Syncing`):** Node is reachable and actively catching up.
   * **Red dot (`Offline` / `Status unavailable`):** Node RPC or backend API is unreachable.
   * **Slate dot (`Sync unknown`):** Synchronization state cannot be determined.
5. **Account & Support Links:** Quick navigation to **Profile** (`Operator profile`) and **Contact support** (`/contact`).

#### X.4.2 Top Application Bar and System Status Indicators
* **Breadcrumb Trail:** Shows `Workspace > <Current Section>` on desktop screens (replaced by the mobile menu toggle and `ValiGuard` title on narrow screens).
* **Data Source Mode Pill:** Explicitly indicates **`Live mode`** (connected to real backend API/QIE data) or **`Demo data`** (simulated feed).
* **Feed Status Pill (top-right of the workspace heading):** Reports real-time transport health:
  * **`Socket connected`** (green dot): Live Socket.IO stream active (`< 100 ms` event delivery).
  * **`API polling`** (slate dot): Backend REST API reachable; polling active every `5` seconds before Socket.IO handshake completes.
  * **`Demo feed`** (green dot): Simulated 3-second update loop active.
  * **`API offline`** (red dot): Flask backend unreachable; triggers an inline warning notice with a **`Retry`** button.
* **Unavailable Model Notice:** If the backend API is online in Live Mode while the Isolation Forest artifact is missing (`model_loaded: false`), an amber warning banner informs the operator: *"The anomaly model is unavailable. Incoming transactions are recorded as unscored."*

---

### X.5 Web3 Wallet Authentication and Session Roles

ValiGuard AI protects operational analytics, transaction history, validator telemetry, and alert resolution actions behind cryptographic **EIP-191 Web3 signature authentication**. Public QIE node status loads immediately without login, while protected panels show a lock prompt until a wallet signs in.

> **[UI Screenshot Placeholder — Figure X.2]**  
> **Screen / State to Capture:** MetaMask wallet signature prompt overlaid on the ValiGuard console after clicking `Connect wallet`, displaying the EIP-191 sign-in message (`ValiGuard AI wants you to sign in with your Ethereum account...`) and the `Signing in...` status indicator under the wallet button.  
> **Suggested Image Path:** `![Web3 EIP-191 Wallet Sign-In Flow](./screenshots/02_wallet_metamask_sign.png)`

**Figure X.2: Cryptographic EIP-191 Nonce Signing via MetaMask**

#### X.5.1 Connecting and Signing In (Live Mode)
1. Click **`Connect wallet`** in the top-right header (or click the `Connect wallet` button inside any locked section such as **Validators** or **Alerts**).
2. Select your account in the **MetaMask** popup and approve the account access request.
3. Wait briefly while the dashboard requests a single-use cryptographic nonce from `/api/v1/auth/request-nonce` (valid for `300` seconds). The button label updates to `Connecting...` and displays `Signing in...`.
4. Review the EIP-191 `personal_sign` challenge in MetaMask and click **Sign**.
   * *Security Note:* Signing this off-chain message proves ownership of the wallet address. It incurs **zero gas fees** and never broadcasts an on-chain transaction or reveals a private key.
5. Upon verification (`/api/v1/auth/verify`), the server issues a **24-hour HS256 JWT Bearer token** stored locally in the browser, queries `/api/v1/auth/me` to determine operator privileges, and opens the authenticated Socket.IO telemetry stream.
6. The top-right button updates to display a green indicator dot, your truncated wallet address (e.g., `0xAb12...89Ef`), and your live QIE balance retrieved from the configured QIE backend (`/api/v1/qie/account/<address>`), independent of whichever network MetaMask currently displays. If the RPC balance lookup fails, it explicitly displays `QIE balance unavailable` rather than a false zero.

#### X.5.2 Connecting in Demo Mode
When `NEXT_PUBLIC_DEMO_MODE=true` is enabled and MetaMask is absent, clicking **`Connect wallet`** generates an ephemeral local signer in browser storage, authenticates against the backend nonce endpoint using that ephemeral wallet, and displays a **`DEMO`** tag next to the wallet address.

#### X.5.3 Session Renewal and Disconnecting
* **Automatic Token Renewal:** If the 24-hour JWT expires while the console remains open, `authedFetch` intercepts the HTTP `401` (or Socket.IO rejection) and presents a single MetaMask sign prompt to refresh the session seamlessly.
* **Disconnecting:** Click the connected wallet pill in the top-right corner at any time to clear the local JWT, terminate the Socket.IO connection, and return the console to its public unauthenticated state.

---

### X.6 Functional Walkthrough of Console Views

#### X.6.1 Network Overview (`Overview` Tab)
The **Overview** workspace serves as the primary command view (`Network overview — Bridge activity, validator health and transaction risk.`).

> **[UI Screenshot Placeholder — Figure X.3]**  
> **Screen / State to Capture:** Full **Overview** view after signing in (`Socket connected` visible). Capture the 4-column KPI strip at the top, the `Network traffic` 7-day line chart (`Transactions` selected), the `Risk distribution` panel, and scroll or capture the full page showing `Security alerts`, `Validator voting power`, and `Recent transactions` below.  
> **Suggested Image Path:** `![ValiGuard AI Authenticated Network Overview](./screenshots/03_overview_authenticated.png)`

**Figure X.3: Authenticated Network Overview Dashboard**

The Overview screen is organized into four vertical tiers:
1. **Key Performance Metric Strip (4 KPIs):**
   * **Active bridges:** Count of verified/active cross-chain bridge routes tracked in the database.
   * **Open anomalies:** Number of distinct transactions with an unresolved `Medium`, `High`, or `Critical` alert created within the preceding 24 hours. Resolving an alert decrements this counter immediately.
   * **Low-risk share:** Percentage of scored transactions for the current UTC day with an anomaly score below `40` (excludes unscored records).
   * **Model accuracy:** Evaluation accuracy percentage reported by the active trained ML model artifact (`metrics_latest.json`).
2. **Network Traffic & Risk Distribution Row:**
   * **Network traffic (`Last 7 days`):** Displays the 7-day rolling total and an interactive Chart.js area-line plot across three switchable metrics:
     * **`Transactions`:** Distinct transactions recorded per UTC day.
     * **`Network QIE`:** Total observed native QIE transfer volume per UTC day.
     * **`Bridge QIE`:** Confirmed QIE volume settled on verified bridge and IBC routes per UTC day.
     * *Unauthenticated Preview:* Users who have not yet signed in can click **`Preview sample history`** inside this panel (and **`Close sample`** to dismiss) to inspect how the 7-day trend chart behaves.
   * **Risk distribution:** Shows the total transactions **`scored today`** (UTC), a proportional horizontal stacked bar, and exact counts + percentages for **`Normal`**, **`Medium`**, **`High`**, and **`Critical`**. Click **`Inspect alerts →`** to jump directly to the **Alerts** tab.
3. **Operational Triage Row:**
   * **Security alerts:** Lists up to **4** latest unresolved detections with severity icon, relative age, plain-English reason summary, anomaly score, model confidence, and (for operators) an inline **`Resolve`** button. Click **`View all >`** to open the full **Alerts** workspace.
   * **Validator voting power:** Displays current node block height, sync state, network average uptime, and the top **4** validators with `Online`/`Offline` badges and proportional voting-power bars. Click **`View validators >`** to open the full **Validators** grid.
4. **Recent transactions:** Previews the **6** newest scored transactions (`Tx Hash`, `Type`, `Age`, `From`, `Amount`, and color-coded `Risk` badge). Click **`Full Feed >`** to open the **Transactions** tab.

#### X.6.2 Transaction History (`Transactions` Tab)
The **Transactions** view (`Transactions — Inspect recent transfers, execution status and risk scores.`) provides a full paginated audit table ordered newest-first (`Latest first`), displaying **15 transactions per page**. When viewing Page 1 in Live Mode, newly ingested mempool and confirmed transactions stream directly into the top of the table via Socket.IO without refreshing the browser.

> **[UI Screenshot Placeholder — Figure X.4]**  
> **Screen / State to Capture:** **Transactions** tab showing populated rows across multiple transaction types (`Native Transfer`, `Cross-Chain Bridge`, `Token Transfer`, `Smart Contract Call`, etc.), `Entry` badges (`CONFIRMED`, `PENDING`, `RAW`), `Risk` badges (`Normal`, `Medium`, `High`, `Critical`), and the pagination bar at the bottom.  
> **Suggested Image Path:** `![Transactions Paginated History Table](./screenshots/04_transactions_history.png)`

**Figure X.4: Paginated Transaction History with Entry Status and Risk Badges**

**Table X.3: Transactions Table Column Reference**

| Column | Description |
| :--- | :--- |
| **Tx Hash** | Truncated cryptographic transaction hash (`0x...`). Hovering the mouse cursor over the hash displays the complete hash via tooltip. |
| **Type** | Automatically derived classification based on decoded chain/contract metadata: `Cross-Chain Bridge`, `<Source> → <Dest>`, `ERC-20 Approval`, `Oracle Update`, `Prediction Contract`, `DEX Swap / LP`, `Token Transfer`, `Native Transfer`, `Smart Contract Call`, or `Raw Consensus Tx`. |
| **Age** | Live-updating relative elapsed time since observation (`Xs ago`, `Xm ago`, `Xh ago`, `Xd ago`), refreshed every second. |
| **From** | Truncated sender address (`prefix...suffix`), or `—` for undecodable raw entries. |
| **Amount** | Transferred quantity paired with its verified asset symbol (`QIE`, ERC-20 symbol, or `unknown asset` if token metadata is unavailable); displays `—` for raw entries. |
| **Entry** | Execution/decoding badge: `CONFIRMED` (emerald), `PENDING` (amber mempool entry), `FAILED` (red), or `RAW` (slate undecoded consensus entry). |
| **Risk** | Color-coded ML classification badge: `Normal`, `Medium`, `High`, `Critical`, or `Unscored` (when the model was unavailable at ingestion). |

Use the **`Previous`**, numbered page buttons, and **`Next`** controls at the bottom of the table to browse historical pages.

#### X.6.3 Network Analytics (`Analytics` Tab)
The **Analytics** workspace (`Network analytics — Explore traffic history and settled bridge liquidity.`) presents macro-level traffic, latency, throughput, and per-route bridge liquidity telemetry.

> **[UI Screenshot Placeholder — Figure X.5]**  
> **Screen / State to Capture:** Top portion of the **Analytics** tab showing the 3 KPI summary cards (`Average anomaly score`, `Pipeline latency` + `WebSocket push`, `Peak throughput today`), the `Daily transactions · Last 7 days` bar chart, and the `Settled bridge liquidity` bar chart.  
> **Suggested Image Path:** `![Network Analytics Charts and Latency Cards](./screenshots/05_analytics_charts.png)`

**Figure X.5: Network Analytics Summary Metrics, Daily Traffic, and Settled Bridge Liquidity Charts**

1. **Performance & Risk Summary Cards:**
   * **Average anomaly score:** Mean risk score across all anomaly detections recorded during the current 24h UTC day.
   * **Pipeline latency:** Measured ML inference execution time in milliseconds (targeting `< 100 ms`), accompanied by the measured **`WebSocket push`** end-to-end delivery latency (`ms`). Displays `Unavailable` / `—` until a live WebSocket transaction event arrives.
   * **Peak throughput today:** Maximum number of stored transactions observed within a single second (`TPS`) during the current UTC day.
2. **Daily transactions · Last 7 days:** Bar chart visualizing distinct daily network transaction counts over the past 7 UTC days.
3. **Settled bridge liquidity (`settled-bridge-liquidity`):** Bar chart displaying confirmed native `QIE` liquidity settled exclusively across **verified bridge and IBC routes** (up to top 8 routes). Ordinary payments, pending transfers, and failed transfers are intentionally excluded to preserve bridge-accounting accuracy.
4. **Bridge routes (Paginated `5` per page):** Lists every observed bridge or contract route, clearly distinguishing **`Verified Bridge`** routes from general **`Chain Activity`**, along with transaction counts, settled vs. observed `QIE` totals, non-QIE token `asset_volumes`, flagged transaction counts, and **`Route Active`** status badges.

> **[UI Screenshot Placeholder — Figure X.6]**  
> **Screen / State to Capture:** Lower portion of the **Analytics** tab showing the `Bridge routes` panel with `Verified Bridge` and `Chain Activity` badges, settled/observed QIE figures, and pagination controls (`Page 1 of N`).  
> **Suggested Image Path:** `![Bridge Routes Breakdown Panel](./screenshots/06_analytics_bridge_routes.png)`

**Figure X.6: Paginated Bridge Routes and Contract Telemetry Panel**

#### X.6.4 Network Validators (`Validators` Tab)
The **Validators** workspace (`Validators — Inspect voting power, uptime and node participation.`) summarizes network consensus health (`<X> Active (Online) • <Y> Standby (Offline) • Avg Uptime: <Z>%`) and renders a responsive grid paginated at **6 validator cards per page**.

> **[UI Screenshot Placeholder — Figure X.7]**  
> **Screen / State to Capture:** **Validators** tab showing the active/standby header summary and the grid of validator cards displaying monikers, truncated operator addresses, `Online`/`Offline` badges, `Voting Power`, `Stake`, `Uptime`, `Transactions`, and `Alerts`.  
> **Suggested Image Path:** `![Validators Grid View](./screenshots/07_validators_grid.png)`

**Figure X.7: Validators Directory Showing Consensus Power, Stake, and Uptime**

Each validator card displays:
* **Validator Moniker & Address:** Human-readable node name and truncated operator address (hover for full address).
* **Participation Status Badge:** **`Online`** (green) for active consensus validators or **`Offline`** (amber) for standby/inactive nodes.
* **Voting Power:** Percentage share of network voting weight (`%`).
* **Stake:** Bonded QIE amount (`QIE`).
* **Uptime:** Historical participation percentage (`%`; highlighted green at `>= 95%` and yellow below `95%`).
* **Activity Counters:** Total observed `Transactions` and triggered `Alerts` linked to the validator address.

#### X.6.5 QIE News Reference Desk (`QIE news` Tab)
The **QIE news** workspace (`QIE news — Notes on the network, its validators and the anomaly model.`) provides four built-in technical briefings available even before wallet authentication:
1. **QIE node protocol** (*Consensus*) — Explains how Tendermint RPC block hashes link validator telemetry to observed blocks.
2. **Transaction anomaly scoring** (*Security*) — Summarizes how the Isolation Forest evaluates volume, timing, and cross-chain routing.
3. **Validator voting power** (*Governance*) — Explains reading stake distribution and voting weight alongside uptime.
4. **Verified bridge routes** (*Infrastructure*) — Details how smart contract matching separates verified bridge liquidity from ordinary traffic.

Click any article row to open its full text in an accessible modal dialog; dismiss by clicking the **`X`** close button, clicking outside the dialog backdrop, or pressing **`Escape`**.

> **[UI Screenshot Placeholder — Figure X.8]**  
> **Screen / State to Capture:** **QIE news** tab with one of the technical briefing modal dialogs open (e.g., *Transaction anomaly scoring*) over the article list.  
> **Suggested Image Path:** `![QIE News Reference Desk and Modal Reader](./screenshots/08_qie_news_modal.png)`

**Figure X.8: QIE News Technical Reference Desk with Article Modal Open**

#### X.6.6 Security Alerts (`Alerts` Tab)
The **Alerts** workspace (`Security alerts — Review detections, filter alert history and resolve incidents.`) is the primary historical auditing and incident triage view, displaying up to **50 alerts per page**.

> **[UI Screenshot Placeholder — Figure X.9]**  
> **Screen / State to Capture:** **Alerts** tab showing the 5 filter controls (`Severity`, `Status`, `From Date`, `To Date`, `Transaction hash`), `Apply`/`Reset` buttons, `Select All Unresolved` / `Resolve Selected` operator bulk controls, multiple alert cards (including `Critical Alert`, `High Alert`, plain-English descriptions, `Watchlist Match` if present, and `Resolve` buttons), plus a bottom-right live alert toast notification if available.  
> **Suggested Image Path:** `![Security Alerts Audit and Triage Console](./screenshots/09_security_alerts_triage.png)`

**Figure X.9: Security Alerts Filter Toolbar, Incident Cards, and Bulk Resolution Controls**

*Filtering and Searching:*
1. **Severity:** Filter by `All Alert Tiers`, `Critical`, `High`, or `Medium`.
2. **Status:** Filter by `All Statuses`, `Unresolved`, or `Resolved`.
3. **From Date / To Date:** Restrict results to a specific UTC date range using the date pickers.
4. **Transaction hash:** Enter a full or partial `0x...` hash to locate matching alerts (`ilike` substring search).
5. Click **`Apply`** to query the backend database (`/api/v1/alerts`) or **`Reset`** to clear all filter inputs and active checkbox selections.

#### X.6.7 Operator Profile (`Profile` Tab)
The **Profile** tab (`Operator profile — Wallet identity and permissions for this session.`) displays a concise **`Session details`** summary card confirming:
* **Connected Wallet:** Truncated `0x...` address (`Not connected` when signed out).
* **Authentication:** `Authenticated`, `Signed out`, or `Demo session`.
* **Operator permissions:** **`Alert Resolution Enabled`** (green) or **`Read-Only`** (amber).

> **[UI Screenshot Placeholder — Figure X.10]**  
> **Screen / State to Capture:** **Profile** tab showing `Session details` with an authenticated wallet address, `Authenticated` status, and `Alert Resolution Enabled` (or `Read-Only`).  
> **Suggested Image Path:** `![Operator Profile Session Details](./screenshots/10_operator_profile.png)`

**Figure X.10: Operator Profile Session and Permission Status Card**

---

### X.7 Understanding Risk Tiers, Entry Badges, and Anomaly Explanations

ValiGuard AI classifies every evaluated transaction along a canonical 0–100 risk scale (`backend/core/severity.py`) and translates machine learning telemetry into analyst-ready explanations (`reasonFormat.mjs`).

#### X.7.1 Canonical Risk Tiers and Visual Cues
**Table X.4: Risk Score Thresholds, Colors, and Alerting Behavior**

| Risk Score Range | Dashboard Label | Color Cue | Alert Generated? | Operational Meaning |
| :--- | :--- | :--- | :--- | :--- |
| **0 – 39** | **Normal** | Green / Emerald | No | Activity aligns with recent per-asset volume, frequency, and temporal baselines (includes suppressed 0-QIE system calls). Logged for baseline tracking and `Low-risk share` metrics. |
| **40 – 59** | **Medium** | Yellow / Amber | Yes (`Medium Alert`) | Moderate statistical deviation from baseline; warrants periodic review. |
| **60 – 79** | **High** | Orange | Yes (`High Alert`) | Strong deviation (e.g., large multi-fold volume spike or abnormal sender burst); warrants prompt investigation. |
| **80 – 100** | **Critical** | Red | Yes (`Critical Alert`) | Severe anomaly, deterministic extreme-value safeguard (`>= 80`), or **`Watchlist Match`** (`>= 85`); immediate triage recommended. |
| **`null` / Model Offline** | **Unscored** | Slate | No | ML model was unavailable during ingestion; ValiGuard explicitly avoids fabricating a `Normal` score. |

#### X.7.2 Plain-English Anomaly Explanations
Rather than displaying raw mathematical model margins (such as negative Isolation Forest decision scores), the console translates raw backend reasons into structured, human-readable clauses:

**Table X.5: Examples of Translated Anomaly Reason Clauses**

| Trigger Condition | Displayed Console Explanation |
| :--- | :--- |
| Volume spike (`Nx volume spike vs. baseline`) | `N× higher transfer value than the recent network baseline` |
| High-quantile transfer | `Large transfer amount near the top of recent network activity` |
| Missing value (`raw entry`) | `Unverified transfer amount from a raw or pending transaction` |
| Sender burst (`Nx baseline`) | `Sender activity burst at N× its normal rate` |
| Cold-start / rare address | `Sent from a first-time or rarely active wallet address` |
| Late-night / early-morning UTC | `Executed during late-night off-peak hours (UTC)` / `Executed during early-morning off-peak hours (UTC)` |
| Weekend off-peak | `Executed during lower-volume weekend hours` |
| Multivariate Isolation Forest outlier | `Unusual combination of transfer amount, timing, and sender activity compared to normal traffic` |
| Pending-to-confirmed score drop (`< 40`) | `Auto-resolved (below threshold): <summary>` *(with `Original trigger:` preserved below if applicable)* |

---

### X.8 Real-Time Alert Triage and Resolution Workflows

#### X.8.1 Live Toast Notifications
Whenever a new `Medium`, `High`, or `Critical` anomaly is detected over Socket.IO (`new_alert`), a non-blocking **toast notification** slides into the bottom-right corner of the console (up to 3 simultaneous toasts, auto-dismissing after `8` seconds):
* Click **`Inspect`** to jump directly to the **Alerts** workspace and review full transaction metadata.
* Click **`Resolve`** (operators only) to mark the alert resolved immediately from the toast.
* Click **`X`** (`Dismiss notification`) to hide the toast without altering the alert's database status.

#### X.8.2 Resolving a Single Alert
1. Locate an `Active` alert card in the **Overview → Security alerts** panel, the **Alerts** tab, or a live toast notification.
2. Review the plain-English reason, `Score`, `Confidence`, `From` address, transferred amount, and any **`Watchlist Match`** badge.
3. Click **`Resolve`** (`PATCH /api/v1/alerts/<id>/resolve`).
4. The alert badge transitions from **`Active`** to **`Resolved`**, disappears from the **Overview** unresolved preview and sidebar badge count, decrements **Open anomalies**, and broadcasts `alert_resolved` to all connected operator dashboards in real time.

#### X.8.3 Bulk Resolving Multiple Alerts
1. Navigate to the **Alerts** tab and optionally narrow the list using the filter bar (for example, `Severity: Medium`, `Status: Unresolved`).
2. Check individual alert boxes on the left of each unresolved card, or click **`Select All Unresolved (<count>)`** in the filter header to select every unresolved alert on the current page.
3. Click **`Resolve Selected (<count>)`** (`POST /api/v1/alerts/resolve-bulk`). All selected alerts are marked resolved atomically in a single database transaction and synced across connected clients.

---

### X.9 Support Requests and Mobile Responsiveness

#### X.9.1 Contact Support Page (`/contact`)
Clicking **`Contact support`** at the bottom of the left navigation rail opens the dedicated `/contact` page (`Contact support`).

> **[UI Screenshot Placeholder — Figure X.11]**  
> **Screen / State to Capture:** `/contact` page showing the `ValiGuard` header, `← Back to overview` link, `Reply email` field, `Message` field, and the `Copy support request` (or `Open email draft`) button.  
> **Suggested Image Path:** `![Contact Support Page](./screenshots/11_contact_support.png)`

**Figure X.11: ValiGuard Contact Support Composer (`/contact`)**

1. Enter your **`Reply email`** and describe the issue or operational question in **`Message`**.
2. Click the submit button:
   * If `NEXT_PUBLIC_SUPPORT_EMAIL` is configured, **`Open email draft`** opens your default email client pre-addressed with the request body.
   * By default (no email configured), **`Copy support request`** copies the formatted message and reply email to your clipboard and displays `"Copied. Paste the request into your support channel."`
3. Click **`← Back to overview`** (or the `ValiGuard` logo) to return to the console.

#### X.9.2 Mobile and Tablet Responsive Behavior
On tablet and mobile viewports narrower than `768 px`, the left navigation rail collapses automatically to preserve chart and table readability, the KPI strip reflows into a 2-column grid, and a hamburger menu button appears in the top-left corner of the header. Tapping it opens the slide-over navigation drawer with full keyboard support (`Tab` focus trapping and `Escape` to close).

> **[UI Screenshot Placeholder — Figure X.12]**  
> **Screen / State to Capture:** Browser resized to mobile width (e.g., `390 × 844 px`) with the slide-over navigation drawer opened via the top-left menu button.  
> **Suggested Image Path:** `![Mobile Responsive Navigation Drawer](./screenshots/12_mobile_responsive_drawer.png)`

**Figure X.12: Mobile Responsive Viewport (`< 768 px`) with Navigation Drawer Open**

---

### X.10 Troubleshooting and Frequently Asked Questions

**Table X.6: Common Operational Issues and Recommended Resolutions**

| Symptom / Message in UI | Likely Cause | Resolution |
| :--- | :--- | :--- |
| **`The ValiGuard API is offline. Live readings are unavailable.`** | Flask backend on port `5000` is stopped or unreachable via `VALIGUARD_BACKEND_URL`. | Verify `start_project.py` or `backend/app.py` is running, check `http://127.0.0.1:5000/health`, and click **`Retry`** in the banner. |
| **`Port 3001` or `Port 5000` already in use** on launch | Another local server or previous ValiGuard process is still bound to the port. | Stop the conflicting PID shown by `start_project.py` (e.g., `taskkill /PID <pid> /T /F` on Windows) and relaunch. |
| **`No wallet found. Connect with MetaMask.`** | No EIP-1193 wallet extension is installed/enabled in the browser while running in Live Mode. | Install/unlock MetaMask, refresh the page, and retry—or launch with `--demo` (`NEXT_PUBLIC_DEMO_MODE=true`) for simulated preview mode. |
| **`Connection rejected`** under wallet button | User clicked **Cancel/Reject** in the MetaMask connection or signature prompt. | Click **`Connect wallet`** again and approve both account connection and the EIP-191 signature request within `300` seconds. |
| **`Read-Only Session`** badge in Alerts; no **`Resolve`** buttons | Signed-in wallet address is not included in `VALIGUARD_OPERATOR_WALLETS` (when allowlist is populated or `VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST=1` / production). | Connect an authorized operator wallet or add your `0x...` address to `VALIGUARD_OPERATOR_WALLETS` in `.env` and restart the backend. |
| **`The anomaly model is unavailable. Incoming transactions are recorded as unscored.`** | Trained Isolation Forest artifact is missing or failed to load from `backend/ml/models/`. | Train or restore the model artifact (`python backend/ml/train_model.py`) and restart the backend service. |
| **`QIE balance unavailable`** beneath connected wallet | QIE RPC / account query failed or timed out. | Run `.\venv\Scripts\python.exe scripts/check_live_connections.py` and confirm `QIE_EVM_RPC_URL` / `QIE_COSMOS_REST_URL` accessibility. |
| **Console still shows `Demo data` after testing Demo Mode** | `NEXT_PUBLIC_DEMO_MODE=true` remains exported in the shell or embedded in a prior `.next` production build. | Stop the Next.js server, clear `$env:NEXT_PUBLIC_DEMO_MODE` (`Remove-Item Env:NEXT_PUBLIC_DEMO_MODE`), and restart (`npm run dev` or rebuild with `npm run build`). |
| **Charts or tables show `Connect wallet...` after previously signing in** | Browser cleared `localStorage` (`valiguard_jwt`), JWT expired after 24 hours, or wallet account changed in MetaMask. | Click **`Connect wallet`** in the top-right header and sign the fresh nonce challenge. |
