# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary users are **QIE network security and validator node operators** who monitor validator participation, cross-chain bridge activity, and AI-flagged transaction anomalies in real time. Secondary users include security analysts auditing alert history and project evaluators running standalone previews in demo mode (`NEXT_PUBLIC_DEMO_MODE=true`).

## Product Purpose

ValiGuard AI is a real-time validator, cross-chain bridge, and security anomaly monitoring console for the QIE Network (`qie_1990-1`, EVM chain ID `1990`). It pairs deterministic Tendermint/EVM node and bridge telemetry with Isolation Forest anomaly scoring so operators can detect, investigate, and resolve suspicious activity quickly and accurately.

## Positioning

Unlike generic block explorers or standalone node monitors, ValiGuard AI unites validator consensus health, verified bridge-route liquidity tracking, and per-asset ML anomaly detection (`critical`, `high`, `medium`, `low`, plus explicit `unscored` fallback when the model is offline) behind MetaMask nonce-signed JWT operator sessions and live Socket.IO event streams.

## Operating Context

- Connects to the Flask REST + Socket.IO backend (`http://127.0.0.1:5000`) via Next.js rewrites (`/api/:path*`, `/health`, `/socket.io/`).
- **Live API mode by default**: public QIE node status (`/api/v1/qie/node/status`) loads before authentication, while protected telemetry (transactions, daily stats, bridge routes, validator stats, alerts) remains gated until a MetaMask wallet (or ephemeral demo wallet in `NEXT_PUBLIC_DEMO_MODE=true`) signs the nonce challenge for a Bearer JWT.
- Operator authorization (`/api/v1/auth/me` `is_operator`) governs single (`PATCH /api/v1/alerts/<id>/resolve`) and bulk (`POST /api/v1/alerts/resolve-bulk`) alert resolution; non-operators see a read-only session.
- Real-time updates arrive over Socket.IO (`new_transaction`, `new_anomaly`, `new_alert`, `alert_resolved`, `node_status`) with transparent 401 re-authentication and inference/delivery latency tracking.

## Capabilities and Constraints

- **Technology stack**: Next.js 16.0.7, React 19.2.0, Tailwind CSS 4, Chart.js (`react-chartjs-2`), `lucide-react`, `framer-motion`, `ethers` v6, `socket.io-client`.
- **Isolation & port constraint**: Lives strictly in `new_frontend_2/` and runs on `http://localhost:3002` (`next dev -p 3002` / `next start -p 3002`) without modifying `frontend/`, `new_frontend/`, `backend/`, `scripts/`, or `start_project.py`.
- **Console surfaces**:
  - **Overview (`dashboard`)**: Primary triage screen combining key KPIs, 7-day traffic history (`Transactions`, `Network QIE`, `Bridge QIE`, plus sample preview when unauthenticated), 24h risk distribution, live security alerts triage with inline resolve, validator voting power preview, and recent transactions table.
  - **Transactions (`transactions`)**: Paginated (`15/page`) scored transaction feed with tx hash, derived tx type, relative age, sender, formatted asset amount, entry/confirmation flags (`RAW`, `PENDING`, `FAILED`, `CONFIRMED`), and risk severity badge.
  - **Analytics (`analytics`)**: 24h mean anomaly score, ML pipeline + WebSocket push latency, peak observed TPS today, 7-day daily transactions bar chart, settled verified bridge liquidity chart, and paginated (`5/page`) bridge routes breakdown.
  - **Validators (`validators`)**: Paginated (`6/page`) validator node grid showing online/standby status, voting power share, QIE stake, uptime percentage, transaction count, and alerts.
  - **QIE News (`news`)**: Protocol and anomaly-model reference articles with accessible modal reader.
  - **Security Alerts (`alerts`)**: Paginated (`50/page`) alert history with severity, resolution status, date range, and tx hash filters; multi-select bulk resolve; plain-English anomaly explanations (`formatHumanReason`) alongside original triggers; watchlist match badges; and live alert toast notifications.
  - **Operator Profile (`profile`)** and **Contact Support (`/contact`)**: Session wallet/JWT/operator status and support request composer/clipboard helper.
- **Truthfulness & reliability rules**: Never fabricate balances, unscored risk grades, or offline node metrics; display explicit `Unavailable`, `Unscored`, `Sync unknown`, or `—` states. Preserve unit-tested API/formatting/balance contracts (`reasonFormat`, `walletBalance`, `api`).

## Brand Commitments

- Brand name: **ValiGuard** / **ValiGuard AI** (QIE Network `qie_1990-1`).
- Redesign boundary: Preserve all product truth, API/Socket.IO contracts, and core workflows while replacing the visual systems of both `frontend/` and `new_frontend/` with a cohesive new identity in `new_frontend_2/`.

## Evidence on Hand

- Flask backend API and Socket.IO endpoints (`backend/app.py`), QIE live integration specification (`docs/LIVE_CONNECTIONS.md`), system documentation (`docs/SYSTEM_STATUS.md`), legacy UI (`frontend/`), current UI (`new_frontend/`), and existing unit test suites (`new_frontend/test/*.test.mjs`). No external marketing copy, customer quotes, or stock photography.

## Product Principles

- **Triage-first operational clarity**: Surface active anomalies, severity context, and resolution actions immediately while keeping validator health and recent transactions within reach.
- **Telemetry honesty over cosmetic completeness**: Missing ML scores, offline APIs, unauthenticated states, and unknown asset metadata remain explicit and never collapse into fake zeros.
- **Protocol-native precision**: Format hashes, QIE amounts, timestamps, voting power, and latency with scannable tabular hierarchy.
- **Live and demo parity**: Support exact live backend parity (`NEXT_PUBLIC_DEMO_MODE` off by default) and seamless `NEXT_PUBLIC_DEMO_MODE=true` preview mode on the same components.

