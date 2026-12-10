---
version: 1
slug: "new-frontend-2-src-app-page-js"
primary_target: "new_frontend_2/src/app/page.js"
related_targets: ["new_frontend_2/src/app/contact/page.js","new_frontend_2/src/app/globals.css"]
---

# Surface Brief — ValiGuard Console (`new_frontend_2`)

- **Scope:** Whole application surface (`new_frontend_2` — `src/app/page.js` console workspace and `src/app/contact/page.js` support route)
- **Visitor mode:** `operate` (code-led)
- **Audience & job:** Primary users are QIE network security and validator node operators triaging live cross-chain bridge anomalies, checking consensus node sync/voting power, and inspecting scored transactions; evaluators preview the full workflow under `NEXT_PUBLIC_DEMO_MODE=true`.
- **Action / task:** Connect wallet (MetaMask nonce-signed JWT or demo ephemeral signer), verify node and ML detector availability, inspect active anomalies first and resolve incidents individually or in bulk (when `is_operator`), and audit bridge routes, 7-day traffic, transactions, validators, and QIE notes.
- **Proof / content & constraints:** Exact backend parity with `/api/v1/*`, `/health`, and Socket.IO events on Flask `:5000`; Live API mode by default (locked protected telemetry until sign-in, public node status always visible); truthful `Unavailable` / `Unscored` / `Sync unknown` states; preserves `reasonFormat`, `walletBalance`, and `api` unit contracts; serves on `localhost:3002` without modifying `frontend/`, `new_frontend/`, or `backend/`.
- **Chosen direction & signature move:** **Maritime Clearing Registry** (code-led). Signature move: **Cross-Chain Corridor Dispatch Watchband** — a structured origin-to-QIE bridge corridor strip pairing verified-bridge vs chain-activity classification, settled vs observed QIE liquidity, token volumes, and flagged anomaly counts directly above or beside live triage, plus inline slide-over/expandable incident inspection without modal overuse.
- **Unresolved decisions:** None blocking; user confirmed security/node operator anomaly triage first, exact live-default + demo-env parity, and code-first build path.

## Direction contract

THESIS: Frames ValiGuard AI as a high-trust **Maritime Clearing Registry** where cross-chain bridge corridors and validator consensus operate under continuous dispatch audit, refusing both glowing dark-slate crypto dashboards (`frontend/`) and soft dark-moss minimalist shells (`new_frontend/`).

OWN-WORLD: Deep Admiralty Navy navigation rail (`#0D1B2A` ground, `#15283D` active item tint, `#B8C7D9` secondary ink, `#4EA8DE` active indicator) framing a crisp daylight Salt-Linen workspace (`#F6F7F5` canvas, `#FFFFFF` structured ledger surfaces, `#E8ECE9` secondary inset surface, `#CFD8D3` 1px hairline dividers, `#0E1722` primary ink, `#425263` secondary ink). Primary action uses Harbour Cobalt (`#1D4ED8`, white ink), warnings and auth gates use Signal Brass (`#B45309`), and semantic severity tiers (`#0F766E` Normal, `#B45309` Medium, `#C2410C` High, `#B91C1C` Critical, `#475569` Unscored) appear solely on live status/risk badges and bars. Typography uses fixed rem scale Public Sans for UI/data labels and JetBrains Mono exclusively for hashes, block heights, balances, latencies, and API identifiers, with tabular numerals everywhere.

STORY: Within three seconds of opening `localhost:3002`, an operator sees QIE node block height and sync status in the navy rail, feed/API connectivity and wallet session state in the top utility bar, whether protected telemetry is gated or live, which medium-to-critical anomalies demand triage first, and how bridge corridors and validator voting power are performing without leaving the primary screen.

FIRST VIEWPORT: Left 240px Admiralty Navy rail (`ValiGuard` emblem + wordmark, `QIE Mainnet · qie_1990-1` badge, `Monitoring` nav for Overview, Transactions, Analytics, Validators, QIE News, Alerts with active count pill, and bottom live `QIE Node` height/sync readout + Profile & Contact Support links). Right fluid Salt-Linen column opens with a 56px utility header (`Workspace / Overview` breadcrumb, Live/Demo badge, Socket/API feed status pill, and primary `Connect wallet` button), followed by a compact `Overview` heading and feed banner (when API offline or model unavailable), a crisp 4-column hairline-divided **Registry Status Ledger** (`Active bridges`, `Open anomalies 24h`, `Low-risk share`, `Model accuracy`), and immediately into the **Primary Triage Split** (62% left: **Active Anomaly Triage Queue** with inline plain-English reason, score/confidence, expandable trigger details, and one-click `Resolve` action, stacked over **Recent Scored Transactions**; 38% right: **24h Risk Distribution** stacked severity bar & breakdown over **Validator Voting Power** capacity tracks), followed by the **Network Traffic (7-Day Chart.js)** with segmented metric tabs (`Transactions`, `Network QIE`, `Bridge QIE`, plus sample-history toggle when unauthenticated) and the signature **Cross-Chain Corridor Dispatch** watchband where operators can inspect origin-to-QIE settled vs observed liquidity and flagged routes at a glance or jump straight to filtered route/alert views.

FORM: Maritime Clearing Registry — candidate 4 of 7 in the ordered grounded list (`seed:da369c6d09801009`).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
