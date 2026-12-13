# ValiGuard AI: Anomaly Detection & Real-Time Security Monitoring for Blockchain

**Department of Software Engineering, The University of Lahore, Final Year Project Documentation.**

**Project ID:** FYP-F25-14 
**Session:** Spring 2023-2027 
Version 1.0

Department of Software Engineering
The University of Lahore
Lahore, Pakistan

---

## Abstract

ValiGuard AI helps QIE validators assess a transfer before settlement when a provider exposes pending activity. The worker monitors Tendermint and EVM mempools independently of block processing. It reconciles pending observations with execution results and separates native QIE transfers from token movements in the same transaction. A trained Isolation Forest evaluates the amount, sender activity and time of each movement against its asset history. The scoring service adjusts risk for traffic and wallet evidence on a 0–100 scale. A score of 40 or higher can trigger an alert.

The Next.js dashboard combines node health, feed availability, validator voting power, bridge traffic and alert history. Signed-in reviewers can inspect a movement’s recorded status changes, the historical reference used at scoring time and the reason an alert opened. The console distinguishes manual reports from model alerts and displays the current model assessment separately. Python tooling prepares a self-hosted QIE node or checks an existing endpoint.

---

## Area of Project

The project combines blockchain monitoring, machine learning, cybersecurity and web application development.

## Technologies Used

The API uses Python, Flask, Pydantic, Flask-SocketIO, PyJWT, and eth-account. SQLAlchemy manages sessions for PostgreSQL or SQLite, and Alembic versions the schema. NumPy and scikit-learn support feature extraction and Isolation Forest inference. The training pipeline uses the Python CSV module for dataset export and joblib for model artifacts.

The `new_frontend` console uses Next.js 16, React 19, Tailwind CSS 4, ethers v6, Socket.IO Client 4, Chart.js 4 with react-chartjs-2, and Lucide icons. Python and Bash support QIE Network V3 node setup. Tendermint RPC supplies chain data, EVM JSON-RPC provides compatible execution and transaction interfaces, and explorer and Cosmos REST sources supplement coverage. Next.js rewrites and Nginx support same-origin access to the API and live feed.

---

## Chapter 1: Introduction to the Problem

### 1.1 Introduction

Cross-chain bridges move assets and messages between networks. A valid signature establishes who authorized a transaction. It gives a validator little context about whether the amount, sender activity, or route is unusual. The proposal cites the Ronin and Wormhole incidents as motivation for giving validators that context before final settlement when pending data is available.

ValiGuard AI observes the QIE side of a transfer. One blockchain transaction can carry native QIE and several ERC-20 payouts. The monitor preserves each movement’s amount and asset, then reconciles repeat observations from the mempool, block, receipt and explorer. This lets a reviewer inspect a single payout while the traffic chart counts its parent transaction once.

### 1.2 Purpose

The project gives a validator an early warning and an explanation they can inspect. For example, an operator reviewing a large bridge transfer can compare its amount with earlier transfers of the same asset, read the reason it crossed an alert threshold, and see whether the transfer later succeeded. Node orchestration and health monitoring give the operator the infrastructure context for interpreting gaps in that feed.

### 1.3 Objective

1. Target coverage of all QIE mainnet bridge activity. Monitor both pending and included transactions and expose gaps in provider support so reviewers can assess coverage.
2. Estimate risk on a 0–100 scale from volume, frequency, and temporal deviations. The proposal sets an inference target below 100 ms per transaction.
3. Present node health, sync status, voting power, live risk events, and bridge traffic in one validator dashboard.
4. Automate QIE V3 node setup and synchronization checks through Python, with deployment paths for supported hosts.

### 1.4 Existing Solutions

The proposal identifies three comparison points. Forta uses monitoring bots for contracts and transactions. Hypernative monitors on-chain and off-chain activity for early warnings. Tenderly provides transaction simulation, debugging, and monitoring for developers.

ValiGuard AI addresses the QIE validator's workflow by combining node setup, network health, transaction-level anomaly reasoning, and alert review in the same project.

### 1.5 Proposed Solution

1. **Network observation.** Independent readers sample the enabled Tendermint and EVM mempools while a chain loop handles blocks, receipts, registry synchronization and recovery. The public QIE gateway also uses explorer snapshots. Matching by movement identity prevents an overlapping source from counting the same payout twice.
2. **Risk assessment.** The scorer uses six inputs and a separate rolling history for each asset. It records the amount comparison, sender activity, time, traffic adjustment and watchlist evidence available at inference.
3. **Operations and persistence.** Python manages node deployment or remote sync checks. Flask serves status and history. SQLAlchemy commits each scoring result and any associated alert before the application publishes it.
4. **Operator review.** The console combines committed Socket.IO updates with REST history. Reviewers can pause the visible transaction list, inspect a movement’s stored evidence and open the alerts linked to that movement. Operators can resolve individual reports or a selection of open alerts.

---

## Chapter 2: Software Requirement Specification

### 2.1 Introduction

This Software Requirement Specification (SRS) document provides a detailed description of the functional, non-functional, and interface requirements for the ValiGuard AI system. It serves as the foundational blueprint for the design, development, and testing phases of the project. By formally defining the expected system behavior and constraints, this document ensures a unified understanding among the development team, academic supervisors, and evaluating committees regarding the scope and capabilities of the proposed solution.

#### 2.1.1 Purpose

The primary purpose of this SRS is to delineate the precise technical and operational requirements necessary to transition blockchain validators from passive infrastructure providers to active security guardians. It aims to formalize the software requirements needed to address the identified research gap: the lack of real-time, semantically aware anomaly detection at the validator layer.

This document is intended for the following audiences:
*   **The Development Team:** To provide clear, actionable guidelines for system architecture, database design, API integration, and machine learning pipeline development.
*   **Academic Supervisors and Evaluators:** To serve as a measurable benchmark against which the final implemented system can be validated and verified.
*   **Future Researchers:** To establish a clear methodological framework that can be extended or replicated in future studies concerning blockchain security and cross-chain threat intelligence.

Ultimately, this specification ensures that the implemented system faithfully executes the objectives defined in Chapter 1, specifically focusing on ingesting real-time blockchain data, computing unsupervised risk scores, and delivering actionable intelligence through a unified dashboard.

#### 2.1.2 Scope

**In-Scope Functionalities:**

1. Configure a QIE V3 node, start it where requested, and check sync against the deployed instance. A remote target verifies an existing endpoint.
2. Monitor the available QIE mainnet mempools and blocks, decode supported Cosmos, IBC and EVM movements, and reconcile execution results with pending records. Keep native value and individual ERC-20 transfer logs distinct.
3. Assess each ingested movement using a trained detector, asset-specific baselines, and a 0–100 score. Retain newly unscored observations for recovery when inference is unavailable.
4. Generate Medium, High or Critical alerts, accept authenticated manual reports and preserve each alert’s trigger independently of subsequent model assessments. Support exact and filtered history queries and operator resolution.
5. Combine source health, live movements, observed execution states, inference timing, risk distribution and bridge traffic in a responsive console. Report settled native QIE bridge volume, observed native network volume and token quantities separately.
6. Persist bridge and validator records, transactions, detections, and alerts in a relational database.

**Out-of-Scope Functionalities:**

Autonomous transaction blocking or reversal, formal smart-contract verification, deploying non-QIE consensus clients, and native mobile applications fall outside this phase. Node synchronization and funded validator registration are separate operations.

#### 2.1.3 Definitions, Acronyms, and Abbreviations

**Table 2.1: Acronyms and Abbreviations**

| Acronym/Abbreviation | Definition |
| :--- | :--- |
| **AI** | Artificial Intelligence. |
| **API** | Application Programming Interface. |
| **aqie** | Native QIE base denomination. 10¹⁸ aqie equal 1 QIE. Token amounts use the token’s own decimal precision. |
| **CLI** | Command Line Interface. |
| **CORS** | Cross-Origin Resource Sharing. |
| **DeFi** | Decentralized Finance. |
| **ERC-20** | Ethereum token interface whose standard `Transfer` logs identify individual token movements. |
| **EVM** | Ethereum Virtual Machine. |
| **IBC** | Inter-Blockchain Communication protocol. The worker decodes supported packet and transfer messages. |
| **JSON** | JavaScript Object Notation. |
| **JWT** | JSON Web Token. |
| **ML** | Machine Learning. |
| **ORM** | Object-Relational Mapping. |
| **RPC** | Remote Procedure Call. The worker polls Tendermint and EVM interfaces for observations and execution evidence. |
| **SPA** | Single-page application. The validator console changes views and consumes JSON and Socket.IO data in the browser. |
| **TVL** | Total value locked. The console measures settled bridge transfers over a period. TVL measures assets locked at a point in time. |
| **TPS** | Transactions Per Second. |
| **WSL** | Windows Subsystem for Linux. |

**Table 2.2: Domain and Technical Definitions**

| Term | Definition |
| :--- | :--- |
| **Anomaly Detection** | Comparing an observation with historical behavior and contextual signals to surface transfers for review. |
| **Baseline** | Earlier observations for the same asset. The displayed amount reference uses the median of 1–9 prior positive values and the configured percentile from 10 onward. With no earlier positive values, the dashboard reports that absence. |
| **Blockchain Bridge** | A protocol connecting two economically and technologically separate blockchains to enable the transfer of assets and data across distinct networks. |
| **Consensus** | The mechanism by which a decentralized network agrees on the current state of the blockchain. The validator node participates in this process. |
| **False Positive** | An error in data evaluation where the ML model incorrectly flags a normal, legitimate transaction as anomalous. |
| **Inference** | The process of using a trained machine learning model to make a prediction (calculate a risk score) on new, unseen transaction data. |
| **Isolation Forest** | An unsupervised machine learning algorithm used for anomaly detection. It isolates anomalies by randomly selecting a feature and selecting a split value between the maximum and minimum values of that feature. |
| **Mempool** | A provider’s view of transactions awaiting inclusion. A successful read with zero pending entries is different from an unavailable feed. |
| **Movement** | An individual transfer or decoded message stored in `transactions`. A single parent transaction can produce multiple movement rows with different IDs. |
| **Node Orchestration** | The automated management of the lifecycle of a blockchain node, including installation, configuration, initialization, and synchronization. |
| **qied** | The QIE Network V3 node daemon and command-line client. |
| **Risk Score** | An integer from 0 to 100 at inference, expressing relative risk. A missing score denotes unavailable inference. |
| **Semantic Visibility** | The capacity of a system to understand the context, intent, and risk profile of a transaction, beyond its mathematical cryptographic validity. |
| **Syntactic Validation** | The mathematical verification of cryptographic signatures on a blockchain, ensuring the transaction format is correct without assessing the intent of the transaction. |
| **Tendermint** | The Byzantine Fault Tolerant (BFT) consensus engine used by the QIE Network, which the system interacts with via RPC. |
| **Unsupervised Learning** | Learning a reference distribution from feature vectors without requiring an attack label for each training transaction. |
| **Validator** | An entity in a Proof-of-Stake blockchain network responsible for creating new blocks and voting on the validity of transactions. |

### 2.2 Overall Description

This section provides a high-level perspective of the ValiGuard AI system, outlining the operational context, core functional categories, user demographics, system constraints, and the strategic apportioning of requirements across development phases.

#### 2.2.1 Product Perspective

The platform runs off-chain. Flask serves public health, authenticated history and analytics, and a JWT-protected Socket.IO room. The optional worker and API ingestion routes share the scoring and persistence functions. A configured webhook can receive committed alert notifications. The Next.js application displays live data and queries stored evidence on demand.

The setup CLI runs independently of the dashboard. PostgreSQL is the proposal's primary database. The application uses file-backed SQLite by default when a database URL is absent.

#### 2.2.2 Product Functions

The system configures nodes, checks sync, monitors provider availability and reconciles movements. A successful assessment creates or updates a detection. Crossing the Medium threshold can open an automatic alert. Manual reports have their own IDs and review state. The console combines the live feed, movement details, risk and latency charts, validator statistics and searchable history. **Profile** shows session permissions, **QIE news** presents built-in articles, and **Contact support** opens `/contact`.

#### 2.2.3 User Characteristics

A validator operator configures node access and reviews live telemetry. An authenticated analyst can search alert history and inspect the recorded evidence. Alert resolution additionally requires operator authorization. Public node status can be viewed before wallet sign-in.

#### 2.2.4 Constraints

1. The native setup check requires at least two CPU cores, 4 GiB total RAM, and 100 GiB free disk. Deployment also depends on a compatible binary and usable genesis configuration. WSL startup expects an initialized Linux installation.
2. Each endpoint exposes a different set of RPC methods. A mined-only response to a pending-block request cannot establish mempool visibility. Without a saved checkpoint the worker starts at the current chain height, so initial startup does not reconstruct all historical blocks.
3. Early review depends on a pending observation. Opaque messages may lack decoded parties, units or amounts. A missing execution result can leave a movement pending. A missing token decimal count leaves its quantity unknown until better evidence arrives.
4. Risk assessment is advisory. Operators review alerts off-chain. Syncing a node alone does not establish its stake or voting power.

#### 2.2.5 Assumptions and Dependencies

- Live monitoring depends on reachable QIE endpoints and the methods they expose. Explorer and registry data may supplement the RPC feeds.
- When background services start, the application can seed per-asset histories from up to 1,000 recent database rows in chronological order before launching the worker. Runtime extractors use bounded histories and compare the current amount only with earlier positive values available for that asset. Live scoring requires a loaded detector.
- The browser uses a compatible wallet for real sign-in. The build can explicitly enable a local demo signer. Server authorization determines a wallet's resolution privileges.
- Durable audit records require a writable database. When enabled, `VALIGUARD_CHECKPOINT_PATH` holds separate Tendermint and EVM heights keyed by database. The worker resumes from the height after the last completed block and can replay an interrupted block.

#### 2.2.6 Apportioning of Requirements

**Phase 1 (Foundational Architecture & Orchestration).** The schema, migrations, Flask API, deployment CLI, and wallet-enabled Next.js console are present. Node deployment and validator registration have distinct prerequisites and outcomes.

**Phase 2 (AI Intelligence Core & Real-Time Telemetry Integration).** The implementation includes trained Isolation Forest inference, concurrent pending feeds, receipt and explorer reconciliation, authenticated Socket.IO updates and alert investigation. The live launcher enables ingestion by default. Explicit demo mode uses a separate database, disables live ingestion and checkpointing, and presents sample activity. The optional HTTP simulator runs only with `--demo --simulate`.

The proposal’s coverage, congestion and latency objectives remain acceptance criteria. Model version `20261202_124314` was trained on 24,000 chronologically earlier examples. Evaluation on 6,000 held-out normal examples and 1,500 QIE-calibrated synthetic anomalies yielded 99.05% accuracy, 95.48% precision, 100% recall and 71 false positives. The recorded 13.165 ms mean measures `predict` and `decision_function` on individual feature vectors during evaluation. NFR-01 describes the separate live measurements. Production end-to-end timing and sustained load still require deployment measurements.

### 2.3 Specific Requirements

This section details the precise functional and non-functional requirements of the ValiGuard AI system. Each requirement is uniquely identified to ensure traceability throughout the software development lifecycle and testing phases.

#### 2.3.1 Functional Requirements

**Node Orchestration and Management**
*   **FR-01:** Provide Python orchestration through `QIESetupManager.run_full_setup`. Native setup checks resources, obtains and installs `qied`, and validates the binary and configuration.
*   **FR-02:** Apply the moniker, chain ID, node home, peer/seed settings, ports, and genesis for the selected deployment. Docker setup generates container configuration. WSL can start an initialized node. Remote verification queries an existing endpoint.
*   **FR-03:** Return node reachability, height and sync evidence from `GET /api/v1/qie/node/status`. Report unknown sync when the provider cannot establish it. Include `model_loaded` and the worker’s `feed_health` for `tendermint_mempool`, `evm_mempool` and `evm_receipts` when available.

**Transaction Ingestion and Processing**
*   **FR-04:** Sample Tendermint `unconfirmed_txs` and EVM `eth_getBlockByNumber` with the `pending` tag independently. Filter out mined records and fall back to the pending section of `txpool_content` when needed. Use numbered blocks, execution results, EVM receipts and available explorer data to reconcile observations.
*   **FR-05:** Normalize `tx_hash`, source and destination chains, parties, value and asset identity per movement. Decode supported Cosmos and IBC messages and expand successful EVM receipts into distinct ERC-20 transfers. Keep a nonzero native payment alongside its token payouts. Preserve unknown quantities.
*   **FR-06:** Match overlapping feeds to the same movement. Accept execution changes and richer asset data, skip repeat observations and prevent late pending data from overwriting a settled outcome. Commit the movement, detection and any alert together before publishing. Preserve row IDs and dependent records if a token movement needs a new hash suffix.

**Anomaly Detection and Alerting**
*   **FR-07:** Evaluate movements through `AnomalyModel` and the selected detector. The default `IsolationForestDetector` uses the trained scikit-learn forest. Partition extractors by lowercased asset address or by native symbol. Exclude the current movement and future observations from the amount and sender comparisons.
*   **FR-08:** Derive a 0–100 score from normalized amount, sender frequency deviation, cyclic UTC hour and weekday inputs, traffic sensitivity and watchlist evidence. If inference fails, keep an earlier valid score or store a new movement as unscored. Revisit unscored movements when the detector is ready.
*   **FR-09:** Open an automatic alert on the first qualifying score of 40 or more. Update the linked open alert on rescore and auto-resolve it below 40 while retaining the last alerting tier. A resolved automatic alert stays closed. Authenticated manual reports through `POST /api/v1/bridge/alert` retain independent reasons and resolution states.
*   **FR-10:** Use Low for scores below 40, Medium from 40 to below 60, High from 60 to below 80, and Critical from 80 through 100. All scored tiers receive a detection. Medium, High, and Critical qualify for alerts.
*   **FR-11:** Retain current risk, confidence, reason, model version and feature evidence. Record the first qualifying trigger’s score, severity and reason, the automatic alert ID, and available volume and status evidence in `features_used`. Preserve the trigger when the assessment changes.

**Dashboard Visualization and Interaction**
*   **FR-12:** Serve the live console’s 15-row pages through `GET /api/v1/bridge/history` with `sort=recent`. Merge committed events by movement identity. Pause only the visible list, count new arrivals and resume with current data. Show observed status changes and unscored records. Fetch a selected movement’s saved evidence using `transaction_id`.
*   **FR-13:** Show node reachability, sync, height, both mempool feeds, EVM receipt health, socket transport and model availability. Display voting power from chain data when available and otherwise from the stake-share fallback, returning the source flag in the validator API while omitting the internal source label from the console. Preserve unknown uptime.
*   **FR-14:** Show seven daily traffic buckets, severity counts, route analytics and measured inference times. Count parent transactions separately from movement rows. Distinguish confirmed native bridge volume from observed network volume. Show asset units and expose registered EVM contract addresses for copying.
*   **FR-15:** Query `GET /api/v1/alerts` by exact alert or movement ID, severity, resolution, creation dates or partial hash, returning each alert’s origin (`automatic`, `manual` or `unknown`), trigger and latest model assessment. Distinguish automatic triggers from manual or unidentified reports in the console and show the latest model assessment when it differs. Restrict single and bulk resolution to authorized operators.

#### 2.3.2 Non-functional Requirements

**Performance**
*   **NFR-01:** The proposal targets under 100 ms per inference and under 100 ms for live-feed delivery. The Analytics panel summarizes the most recent 100 valid `inference_latency_ms` samples from scored `new_transaction` events in the session. It shows latest, mean, 95th percentile, maximum and the count at or above 100 ms. Demo data supplies no live samples. For `new_transaction` and `new_alert` delivered over WebSocket, the console uses browser time minus `emitted_at_ms` when nonnegative. That comparison depends on clock alignment and excludes earlier polling and database work.
*   **NFR-02:** Use two seconds as the local design target for initial dashboard load. The console requests public status independently and loads protected history and analytics concurrently after authentication. Deployment timing is required to assess the target.
*   **NFR-03:** Treat 100 requests per second as a local throughput test target. The Nginx rate limit controls admission. Application capacity and response times under sustained concurrency require a load test.

**Scalability**
*   **NFR-04:** Keep eligible mempool readers independent of the block and registry loop. The default polling interval is 2.5 seconds with failure backoff capped at 10 seconds. Process up to 100 heights per chain per catch-up pass. Fetch receipts with up to eight workers and serialize the movement check, write and publication within the ingestion worker. PostgreSQL uses a pool of 20 connections with up to 40 overflow connections. File-backed SQLite uses WAL.

**Usability**
*   **NFR-05:** At widths of at least 768 px, the button beside the ValiGuard logo collapses the sidebar to a 64 px rail with accessible navigation icons, an expand control and a sun or moon theme switch. The console restores `valiguard_theme` and `valiguard_desktop_sidebar` from local storage when available. Smaller screens use a temporary drawer that closes on selection, backdrop click or Escape.
*   **NFR-06:** Pair severity colors with text and icons. Label Low as Normal where appropriate. Distinguish unscored observations, unknown sync, an empty monitored mempool, degraded receipts and unavailable sources. Indicate whether updates arrive over WebSocket, Socket.IO polling or periodic API reads.

**Compatibility**
*   **NFR-07:** Support QIE Network V3, Tendermint RPC, standard EVM JSON-RPC and EIP-191 wallet signing. Select the configured RPC protocol independently of the port. Preserve unknown sync or source state when a method supplies insufficient evidence.
*   **NFR-08:** Expose JSON REST routes under `/api/v1` and health at `/health`. Use `/socket.io/` for `new_transaction`, `new_anomaly`, `new_alert`, `alert_resolved` and `node_status`. A configured alert webhook receives asynchronous HTTP notifications.

**Modularity and Maintainability**
*   **NFR-09:** Select a registered `BaseAnomalyDetector` through `VALIGUARD_ML_DETECTOR`. The default `isolation_forest` implementation caches fitted tree depths for compatible single-row predictions and falls back to scikit-learn’s `decision_function`. `GraphDetectorAdapter` is registered as `gnn` for future detector integration.
*   **NFR-10:** Version schema changes through SQLAlchemy and Alembic. Migrations cover shared severity, nullable raw fields, and transaction asset identity. The asset backfill labels only known native legacy rows.

**Security**
*   **NFR-11:** Verify the EIP-191 challenge before issuing a 24-hour HS256 JWT. Require it on protected REST routes and Socket.IO connection. Disconnect expired sessions before broadcasts. Check `VALIGUARD_OPERATOR_WALLETS` on resolution. An empty allowlist denies operator access in production or when `VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST` enables strict mode and permits authenticated wallets in ordinary local development.
*   **NFR-12:** Apply a per-process sliding 60-second window keyed by the remote address on decorated API routes. `VALIGUARD_RATE_LIMIT` defaults to 1,000 requests per minute. Excess requests return HTTP 429. The production Nginx configuration independently limits `/api` to 100 requests per second per address with a burst of 20.

---

## Chapter 3: Use Case Analysis

### 3.1 Introduction

This chapter defines the behavioral requirements of the ValiGuard AI system through use case modeling. Use cases describe the primary interactions between the actors and the system, establishing the functional boundaries of the software. They serve as a foundation for deriving test cases and validating that the final implementation meets the operational needs of the validator ecosystem.

### 3.2 Actors

- **Validator operator.** Deploys or verifies a node, monitors public health, signs in with a wallet, and uses operator privileges to resolve alerts.
- **Security auditor or researcher.** Reviews authenticated transaction history, risk scores, asset units, and the evidence behind flagged activity.
- **QIE network and data providers.** Supply pending transactions, blocks, execution results, validator data, and node status through the supported interfaces. A wallet provider signs authentication challenges on the operator's behalf.

### 3.3 Detailed Use Case Scenarios

**Table 3.1: Use Case Scenario: Authenticate & Connect Validator Wallet**

| Use Case ID | UC-01 |
| :--- | :--- |
| **Use Case Name** | **Authenticate & Connect Validator Wallet** |
| **Description** | Authenticate a wallet to read protected telemetry and join the dashboard feed. |
| **Primary Actor** | Validator operator or auditor |
| **Secondary Actor** | Browser signer, Flask auth routes, and `NonceStore` |
| **Pre-Condition** | The API is reachable. A compatible signer is available. The explicitly enabled demo signer uses the same backend challenge. |
| **Post-Condition** | The browser stores the 24-hour bearer JWT in local storage. `GET /api/v1/auth/me` reports the wallet, expiry and operator status. Socket.IO accepts a valid `auth.token` into the `dashboard` room. |
| **Basic Flow** | 1. Request a wallet address and send `POST /api/v1/auth/request-nonce` with `address`. Sign the issued message with ethers `signMessage`.<br>2. Send `address`, `nonce` and `signature` to `POST /api/v1/auth/verify`. The server consumes the five-minute challenge before verifying its stored EIP-191 message. Malformed input returns 400. A rejected or expired challenge or an invalid signature returns 401.<br>3. Use the JWT for protected requests. With wallet context available, concurrent 401 responses share one reauthentication attempt and each request can retry once. |

```mermaid
flowchart LR
    User["Wallet holder"] --> Login(["Connect wallet"])
    Login --> Issue(["POST /api/v1/auth/request-nonce"])
    Issue --> Sign(["Sign issued message"])
    Sign --> Verify(["POST /api/v1/auth/verify"])
    Verify -->|valid| Session(["GET /api/v1/auth/me and join dashboard room"])
    Verify -->|rejected| Retry(["Request a fresh challenge"])
    Retry --> Issue
```

**Table 3.2: Use Case Scenario: Automate Validator Node Setup**

| Use Case ID | UC-02 |
| :--- | :--- |
| **Use Case Name** | **Automate Validator Node Setup** |
| **Description** | Prepare a QIE node or verify synchronization of an existing endpoint. |
| **Primary Actor** | Validator operator |
| **Secondary Actor** | `QIESetupManager`, `QIENodeManager`, and the selected host or endpoint |
| **Pre-Condition** | Choose a target, moniker, chain ID, and endpoints. Native setup requires host resources, a working binary source, and usable genesis data. |
| **Post-Condition** | The setup report records the target, local deployment indicator, and sync result when checked. Validator registration requires separate staking and chain confirmation. |
| **Basic Flow** | 1. Run `python backend/qie_setup_manager.py setup` and select `--target auto`, `local`, `docker`, `wsl` or `remote`. Use `--dry-run` to preview the resolved target. Native setup validates resources, installs `qied`, configures the node and initializes genesis. Docker generates deployment files. WSL expects initialized node files.<br>2. For self-hosted targets, start the node unless `--no-start` is set and verify loopback sync when waiting is enabled. A remote target checks the configured endpoint. `--no-wait-sync` skips the bounded wait. The default setup wait allows 12 attempts at five-second intervals. |

```mermaid
flowchart LR
    User["Validator operator"] --> Setup(["Choose target and setup options"])
    Setup -->|dry run| Preview(["Preview selected target and stop"])
    Setup --> Local(["Prepare native, Docker, or WSL node"])
    Setup --> Remote(["Verify remote endpoint"])
    Local -->|start and wait enabled| Loop(["Check deployed node over loopback"])
    Local -->|preparation or start only| Report
    Loop --> Report(["Review setup and sync result"])
    Remote --> Report
```

**Table 3.3: Use Case Scenario: Ingest & Analyze Cross-Chain Transactions**

| Use Case ID | UC-03 |
| :--- | :--- |
| **Use Case Name** | **Ingest & Analyze Cross-Chain Transactions** |
| **Description** | Collect and score QIE movements as pending and execution data become available. |
| **Primary Actor** | Background ingestion worker |
| **Secondary Actor** | QIE RPC and explorer providers, detector, and relational database |
| **Pre-Condition** | The live worker is enabled and has a writable database. Each source contributes only the data it exposes. |
| **Post-Condition** | Each distinct movement has a stable row ID and its observed execution status. A successful assessment supplies a detection. Missing model or asset data can be filled later. Reconciliation retains links to existing detections and alerts. |
| **Basic Flow** | 1. Sample pending feeds while separately processing numbered blocks and explorer snapshots. Reject mined records presented as pending. Match Tendermint outcomes or EVM receipts to their transactions.<br>2. Separate the native payment, valid ERC-20 transfer logs and supported IBC movements. Match existing rows by movement key. Skip duplicates, accept richer metadata and prevent stale pending observations from replacing settled states.<br>3. Score against the asset’s history. Commit the movement and available evidence before publishing. Preserve a previous valid assessment on inference failure and revisit newly unscored rows after recovery. |

```mermaid
flowchart LR
    Chain["QIE providers"] --> Poll(["Sample enabled mempools independently"])
    Chain --> Blocks(["Read blocks, results, receipts and explorer pages"])
    Poll --> Decode(["Filter pending entries and decode movements"])
    Blocks --> Decode
    Decode --> Match(["Match movement IDs and reconcile new evidence"])
    Match --> Score(["Evaluate against the asset baseline"])
    Score --> Save(["Commit movement and available risk evidence"])
    Save --> Feed(["Publish committed update"])
    Save -->|unscored| Recover(["Retry when the detector is available"])
    Recover --> Score
```

**Table 3.4: Use Case Scenario: Generate & Visualize Security Alerts**

| Use Case ID | UC-04 |
| :--- | :--- |
| **Use Case Name** | **Generate & Visualize Security Alerts** |
| **Description** | Notify connected validators of actionable risk and keep the review record current. |
| **Primary Actor** | Validator operator |
| **Secondary Actor** | Scoring function, SQLAlchemy, `SocketManager`, and dashboard |
| **Pre-Condition** | A movement is ready for scoring or an authenticated client submits a manual report. Live recipients have joined the authenticated `dashboard` room. |
| **Post-Condition** | Each alert has its own ID, trigger and resolution state. The reviewer can compare that trigger with the current model reason. Execution state and operator resolution remain independent. |
| **Basic Flow** | 1. Open or update the linked automatic alert at 40 or above. Below 40, close an open automatic alert and retain its last alerting tier. Keep resolved alerts closed on rescore.<br>2. An authenticated client may separately submit `transaction_hash`, `severity` and `reason` to `POST /api/v1/bridge/alert`. A manual report uses Medium, High or Critical and retains its own message.<br>3. After commit, publish movement and applicable alert events. The dashboard updates by alert ID. An operator can use `PATCH /api/v1/alerts/{alert_id}/resolve` or send `alert_ids` to `POST` or `PATCH /api/v1/alerts/resolve-bulk`. Bulk resolution closes the matching open records in one transaction and returns `resolved_count` and `resolved_ids`. |

```mermaid
flowchart LR
    Scorer["Scoring service"] --> Review(["Apply 40 / 60 / 80 tier boundaries"])
    Review --> Change(["Create, update or close the linked automatic alert"])
    Client["Authenticated API client"] --> Manual(["POST /api/v1/bridge/alert"])
    Change --> Push(["Publish committed alert state"])
    Manual -->|independent report| Push
    Push --> Inspect(["Inspect alert origin, trigger and current assessment"])
    User["Validator operator"] --> Inspect
    User --> Close(["Resolve one alert or a selection by ID"])
    Close --> Notify(["Emit alert_resolved after commit"])
```

**Table 3.5: Use Case Scenario: Review Historical Alerts**

| Use Case ID | UC-05 |
| :--- | :--- |
| **Use Case Name** | **Review Historical Alerts** |
| **Description** | Search the durable audit history and inspect the evidence for an alert. |
| **Primary Actor** | Authenticated operator or auditor |
| **Secondary Actor** | Flask alert query and database |
| **Pre-Condition** | A valid bearer token is available. The selected filter combination may match zero records. |
| **Post-Condition** | The dashboard shows the matching page and total. Each alert identifies its movement and retains the trigger independently of the current model reason. An unavailable query is distinguishable from an empty result. |
| **Basic Flow** | 1. Request `GET /api/v1/alerts` with optional `severity`, `resolved`, `from`, `to` and case-insensitive partial `tx_hash`. Inspect a single report with `alert_id` or all reports on one movement with `transaction_id`. Both IDs must be positive integers below 2⁶³.<br>2. Apply ISO 8601 dates to alert creation time. Normalize explicit offsets to UTC and include the full day for a date-only `to`. Order by descending `created_at` and then descending `id`. The default and console page size is 50. The API accepts `limit` from 1 to 100 and nonnegative `offset`. Invalid filters return 400.<br>3. Read `alert_origin` (`automatic`, `manual` or `unknown`) and compare `trigger_reason` with `model_reason`. The compatibility fields `reason` and `initial_reason` both carry the trigger in alert responses. The console preserves the submitted text for manual and unidentified reports and shows a distinct current assessment when available. |

```mermaid
flowchart LR
    Auditor["Signed-in reviewer"] --> Select(["Filter by severity, resolution, date or partial hash"])
    Auditor --> Exact(["Inspect by alert_id or transaction_id"])
    Select --> Query(["GET /api/v1/alerts"])
    Exact --> Query
    Query --> Rows(["Read alerts with transactions and latest detection"])
    Rows --> Page(["View matching page and total"])
    Page --> Reason(["Compare trigger_reason with model_reason"])
    Query -->|invalid filters| Error(["HTTP 400"])
```

---

## Chapter 4: Design

### 4.1 Architecture Diagram

The six proposal layers separate external observations, node and ingestion operations, scoring, application services, storage and presentation. The worker collects pending entries independently of block processing. The worker and Flask use a common scoring function and SQLAlchemy sessions. The console combines live events with exact REST lookups for the selected movement or alert. The application can also send committed alerts to a configured webhook.

```mermaid
flowchart TB
    subgraph Source["External source"]
        TM["QIE Tendermint RPC"]
        EV["QIE EVM JSON-RPC"]
        EX["Explorer and Cosmos REST"]
    end
    subgraph Ingest["Ingestion and orchestration"]
        Setup["QIESetupManager"]
        Node["QIENodeManager"]
        Worker["IngestionWorker"]
        Pending["Tendermint and EVM mempool readers"]
        Chain["Block, receipt, explorer and recovery loop"]
    end
    subgraph AI["AI intelligence core"]
        Model["AnomalyModel"]
        Features["FeatureExtractor and WalletWatchlist"]
        Detector["IsolationForestDetector"]
    end
    subgraph App["Application and API"]
        REST["Flask REST and wallet authentication"]
        Score["score_and_persist_transaction"]
        Socket["SocketManager"]
    end
    subgraph Data["Data persistence"]
        DB[("SQLAlchemy / PostgreSQL or SQLite")]
    end
    subgraph UI["Presentation"]
        Web["Next.js validator console"]
        Detail["TransactionDrawer and alert review"]
        Web --> Detail
    end
    Setup -->|sync checks| Node
    Node --> TM
    Node --> EV
    Node --> EX
    Worker --> Pending
    Worker --> Chain
    Pending -->|pending observations| Node
    Chain -->|blocks and reconciliation| Node
    Worker --> Score
    REST -->|API ingestion| Score
    Score --> Model
    Model --> Features
    Model --> Detector
    Score --> DB
    REST -->|history and aggregates| DB
    Worker -->|after commit| Socket
    REST -->|committed events| Socket
    Web -->|status, history and analytics| REST
    Detail -->|transaction_id or alert_id| REST
    REST -->|optional alert POST| Hook["Configured webhook receiver"]
    Socket -->|dashboard room| Web
```

### 4.2 ERD with Data Dictionary

The ERD covers the five application tables at Alembic revision `c3d4e5f6a7b8`. Alembic stores its revision identifier in `alembic_version.version_num`. A movement has at most one matched bridge. Each movement can have several detections and alerts under the foreign-key constraints. The scorer updates a detection in place and identifies its automatic alert through `features_used.automatic_alert_id`. This JSON value is an application-level link. Each manual report has a separate alert row. The database enforces uniqueness on movement hashes, bridge addresses and validator addresses.

```mermaid
erDiagram
    bridges |o--o{ transactions : identifies
    transactions ||--o{ anomaly_detections : has
    transactions ||--o{ alerts : has
    bridges {
        int id PK
        varchar(255) address UK
        varchar(50) chain_name
        BridgeStatus status
        datetime created_at
        datetime last_verified_at
    }
    transactions {
        int id PK
        varchar(255) tx_hash UK
        int bridge_id FK
        varchar(50) source_chain
        varchar(50) destination_chain
        float value
        varchar(50) asset_symbol
        varchar(255) asset_address
        varchar(255) sender
        varchar(255) receiver
        datetime timestamp
        TransactionStatus status
        float anomaly_score
        boolean is_flagged
        datetime created_at
        datetime updated_at
    }
    anomaly_detections {
        int id PK
        int transaction_id FK
        float anomaly_score
        float confidence
        json features_used
        varchar(50) model_version
        datetime detected_at
        SeverityLevel severity
        varchar(500) reason
        datetime created_at
        datetime updated_at
    }
    alerts {
        int id PK
        int transaction_id FK
        AlertType alert_type
        SeverityLevel severity
        varchar(500) message
        boolean is_resolved
        datetime created_at
        datetime resolved_at
        datetime updated_at
    }
    validators {
        int id PK
        varchar(255) address UK
        varchar(255) name
        float stake_amount
        float uptime_percentage
        boolean is_active
        datetime joined_at
        datetime created_at
        datetime updated_at
    }
```

**Data Dictionary**

SQLAlchemy supplies ORM defaults and update timestamps. Enum columns persist uppercase member names and serialize lowercase values. PostgreSQL uses native enum types and SQLite uses strings. The API derives `raw_entry` from a missing sender and transaction `severity` from the latest score. It derives `alert_origin`, `trigger_reason` and `model_reason` from the alert and associated detection. Voting power comes from chain data or a stake-share calculation.

The enum type names are `bridgestatus`, `transactionstatus`, `severitylevel` and `alerttype`. Revision `73004a4a6ea8` created the five tables. Revision `a1f2c3d4e5b6` converted legacy alert levels INFO, WARNING and ERROR to LOW, MEDIUM and HIGH and retained CRITICAL. Revision `b2c3d4e5f6a7` made parties, amount, chain labels and bridge ID nullable. Revision `c3d4e5f6a7b8` permits unknown uptime and adds the asset fields. It backfills QIE only for rows with `source_chain = 'QIE Native Transfer'` and a known sender. Composite indexes cover `bridges(chain_name, created_at)` and `transactions(bridge_id, created_at)`.

**Table 4.1: Data Dictionary: Bridges**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Bridge record identifier. |
| `address` | String(255) | NOT NULL, unique, indexed | Registered contract or route identifier. Analytics includes only 40-hex-digit, `0x`-prefixed addresses in `contract_addresses` for copying. |
| `chain_name` | String(50) | NOT NULL, composite-indexed with `created_at` | Chain or route label associated with the monitored bridge. |
| `status` | BridgeStatus | NOT NULL, default `ACTIVE` | Operational registry state. Allowed values: ACTIVE, PAUSED, INACTIVE. |
| `created_at` | DateTime | NOT NULL, indexed, default UTC now | UTC insertion time. |
| `last_verified_at` | DateTime | NULL, default UTC now, UTC now on update | Last verification or ORM update time. |

**Table 4.2: Data Dictionary: transactions**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Movement record identifier. |
| `tx_hash` | String(255) | NOT NULL, unique, indexed | Movement key. The EVM parent is normalized to lowercase. Additional token and IBC movements may use `#logN`, `#ttN` or `#msgN` suffixes. |
| `bridge_id` | Integer | NULL, FK → `bridges.id`, indexed | Matched bridge record when known. |
| `source_chain` | String(50) | NULL | Observed source network or normalized route label. |
| `destination_chain` | String(50) | NULL | Observed destination network or route label. |
| `value` | Float | NULL | Amount in the movement’s own units. Unknown amounts can be NULL. |
| `asset_symbol` | String(50) | NULL, default `"QIE"` | Native symbol, token symbol, or Cosmos denomination. Explicit NULL and unknown legacy units are preserved. |
| `asset_address` | String(255) | NULL | Token contract address or a `cosmos:<denom>` identity for a non-native Cosmos denomination. |
| `sender` | String(255) | NULL | Originating account when decoded. |
| `receiver` | String(255) | NULL | Recipient when decoded. |
| `timestamp` | DateTime | NOT NULL, indexed, default UTC now | Network or observation time. Settlement may refresh it. Saved cyclic features preserve the time used for the assessment. |
| `status` | TransactionStatus | NOT NULL, default `PENDING` | Observed execution state, independent of risk and review. Allowed values: PENDING, CONFIRMED, FAILED. |
| `anomaly_score` | Float | NULL | Latest valid risk score. NULL represents an unscored observation. |
| `is_flagged` | Boolean | NULL, indexed, default `False` | Indicates a current actionable score. Independent of alert resolution. |
| `created_at` | DateTime | NOT NULL, indexed, default UTC now | UTC insertion time. |
| `updated_at` | DateTime | NULL, default UTC now, UTC now on update | Last ORM update time. |

**Table 4.3: Data Dictionary: anomaly_detections**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Detection record identifier. |
| `transaction_id` | Integer | NOT NULL, FK → `transactions.id`, indexed | Parent movement. |
| `anomaly_score` | Float | NOT NULL | Current model risk score on the 0–100 scale. |
| `confidence` | Float | NOT NULL | Confidence reported by the scorer (0–100). |
| `features_used` | JSON | NULL | Six feature values, availability flags, `volume_comparison`, traffic and watchlist evidence, trigger metadata, `automatic_alert_id` and rescore count. May also hold `token_log_index` and observed `status_history`. |
| `model_version` | String(50) | NOT NULL | Detector version used for the result. |
| `detected_at` | DateTime | NOT NULL, indexed, default UTC now | Time when the detection was first recorded. |
| `severity` | SeverityLevel | NOT NULL, indexed, default `LOW` | Tier derived from the current score. Allowed values: LOW, MEDIUM, HIGH, CRITICAL. |
| `reason` | String(500) | NULL | Human-readable explanation for the current assessment. |
| `created_at` | DateTime | NOT NULL, default UTC now | UTC insertion time. |
| `updated_at` | DateTime | NULL, default UTC now, UTC now on update | Last ORM update time. |

**Table 4.4: Data Dictionary: alerts**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Alert record identifier. |
| `transaction_id` | Integer | NOT NULL, FK → `transactions.id`, indexed | Movement to which the event belongs. |
| `alert_type` | AlertType | NOT NULL, indexed | Category of alert. Allowed values: ANOMALY, TIMEOUT, ERROR. |
| `severity` | SeverityLevel | NOT NULL, indexed, default `MEDIUM` | Actionable tier for new anomaly alerts. The schema also accommodates Low. Allowed values: LOW, MEDIUM, HIGH, CRITICAL. |
| `message` | String(500) | NOT NULL | Submitted manual reason or generated automatic message. The detection preserves the first model trigger across rescoring. |
| `is_resolved` | Boolean | NOT NULL, indexed, default `False` | Closure of this specific alert by an operator or, for a linked automatic alert, a score below 40. |
| `created_at` | DateTime | NOT NULL, indexed, default UTC now | Time the alert opened, used by history filters. |
| `resolved_at` | DateTime | NULL | UTC time the alert was closed. |
| `updated_at` | DateTime | NULL, default UTC now, UTC now on update | Last ORM update time. |

**Table 4.5: Data Dictionary: validators**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Validator record identifier. |
| `address` | String(255) | NOT NULL, unique, indexed | Unique validator address. |
| `name` | String(255) | NOT NULL | Validator display name. |
| `stake_amount` | Float | NOT NULL, default `0.0` | Recorded stake quantity used for the stake-share fallback when chain voting power is unavailable. |
| `uptime_percentage` | Float | NULL | Measured uptime when known. NULL represents missing telemetry. |
| `is_active` | Boolean | NOT NULL, indexed, default `True` | Registry activity indicator. |
| `joined_at` | DateTime | NOT NULL, indexed, default UTC now | Time the validator record was marked as joined. |
| `created_at` | DateTime | NOT NULL, default UTC now | UTC insertion time. |
| `updated_at` | DateTime | NULL, default UTC now, UTC now on update | Last ORM update time. |

### 4.3 Data Flow Diagram

Data Flow Diagrams (DFDs) illustrate how data moves through the ValiGuard AI system, detailing the processes that transform the data and the stores that hold it. The system is decomposed into two levels of abstraction.

#### 4.3.1 The Level 0 (Context Diagram)

The operator chooses a deployment target and signs a wallet challenge. QIE providers return observations, execution evidence and node health. Reviewers can request the original evidence for a movement or a specific report. Authorized resolution changes only the selected review records.

```mermaid
flowchart LR
    Operator["Validator operator or auditor"]
    System(["0. ValiGuard AI"])
    Node["QIE node and network data providers"]
    Wallet["Browser wallet"]
    Operator -->|setup options, evidence queries and review actions| System
    System -->|source health, movement history and alert reasons| Operator
    System -->|optional alert notification| Receiver["Webhook receiver"]
    System -->|RPC and data requests| Node
    Node -->|pending movements, blocks, outcomes, status| System
    System -->|challenge message| Wallet
    Wallet -->|signed challenge| System
```

#### 4.3.2 The Level 1

The chain loop obtains execution evidence through Tendermint `block_results`, matched Ethermint events and `eth_getTransactionReceipt`. It can also use Tendermint `tx_search` to reconcile pending EVM hashes. For Ethermint, the worker can retrieve a matching transaction with `eth_getTransactionByHash`. The public gateway supplements these reads with fetched explorer pages. The worker processes the entire fetched snapshot, oldest first, and filters overlapping movements before scoring. Where the worker has a receipt client, two incomplete attempts defer the EVM block. On the third, unresolved movements are persisted as pending. Reconciliation checks up to 25 recent pending EVM candidates in a pass. With a loaded detector, recovery checks up to 50 unscored rows at roughly 30-second intervals.

```mermaid
flowchart TB
    User["Operator"] --> P1(["1.0 Configure or verify node"])
    P1 -->|deployment or sync probe| Q["QIE network interfaces"]
    Q -->|Tendermint and EVM pending feeds| Pending(["Sample independent mempools"])
    Q -->|blocks, logs, results and explorer pages| P2(["2.0 Decode and reconcile movements"])
    Pending --> P2
    P2 -->|new or enriched movement| P3(["3.0 Score against asset history"])
    Weights[("Trained detector artifact")] --> P3
    P2 -->|registry observations| DB[("Application database")]
    P3 -->|movement, detection and conditional alert| DB
    P3 -->|after commit| P4(["4.0 Serve dashboard and publish events"])
    DB -->|movement evidence, reports and aggregates| P4
    P4 -->|telemetry and explanations| User
    User -->|manual report or operator resolution| P4
    P4 -->|report or resolution details| DB
    P4 -->|optional alert POST| Hook["Webhook receiver"]
```

### 4.4 Class Diagram

The diagram lists selected methods by owner. `score_and_persist_transaction` and `automatic_alert_for` are module functions in `backend/core/scoring.py`. The first takes keyword-only movement fields, an anomaly model and a caller-owned session. The second locates the automatic alert associated with a detection. `IngestionWorker.run` starts the independent pending readers, while `poll_once` samples all enabled inputs synchronously for direct callers. The database multiplicities follow Section 4.2.

```mermaid
classDiagram
    class QIESetupManager {
        +resolve_target(target="auto") str
        +validate_system_requirements() tuple
        +start_node(target="auto") bool
        +check_local_sync(wait=False, max_attempts=12, interval=5) dict
        +check_remote_sync(wait=False, max_attempts=12, interval=5, rpc_url=None, evm_rpc_url=None) dict
        +run_full_setup(auto_start=True, wait_for_sync=True, genesis_url=None, target="auto", dry_run=False, max_sync_attempts=12, sync_interval=5) bool
    }
    class QIENodeManager {
        +rpc_call(method, params=None, timeout=3) dict
        +evm_rpc_call(method, params=None, timeout=3) Any
        +get_evm_pending_transactions_status(timeout=3) dict
        +get_evm_transaction_receipt(tx_hash, timeout=3)
        +get_explorer_recent_transactions(limit=30, timeout=4) list
        +check_node_health() dict
        +wait_for_sync(max_attempts=60, interval=5) dict
    }
    class IngestionWorker {
        +start(daemon=True)
        +stop(timeout=5.0)
        +run()
        +poll_once() list
        +reconcile_pending_evm_receipts(limit=25) list
        +process_raw_transaction(raw_tx)
        +recover_unscored_transactions(limit=100) int
    }
    class DatabaseManager {
        +get_session()
    }
    class AnomalyModel {
        +score(transaction) dict
        +hydrate_from_transactions(transactions) int
        +rename_history_entry(asset_address, old_hash, new_hash)
        +is_loaded() bool
    }
    class FeatureExtractor {
        +extract_features(transaction, historical_transactions=None) ndarray
        +compare_volume(value, history) tuple
        +rename_history_entry(old_hash, new_hash)
        +get_feature_names() list
    }
    class BaseAnomalyDetector {
        +load() bool
        +is_loaded() bool
        +predict_raw(features, context=None) dict
        +get_metadata() dict
    }
    class WalletWatchlist {
        +match_transaction(transaction)
    }
    class SocketManager {
        +emit_transaction(transaction)
        +emit_node_status(status)
        +emit_alert(alert)
        +emit_alert_resolved(alert)
    }
    class Bridge {
        +to_dict(include_transactions=False) dict
    }
    class Transaction {
        +to_dict(include_anomalies=False, include_alerts=False) dict
    }
    class AnomalyDetection {
        +to_dict() dict
    }
    class Alert {
        +to_dict() dict
    }
    class Validator {
        +to_dict() dict
    }
    QIESetupManager ..> QIENodeManager : sync checks
    IngestionWorker --> QIENodeManager : polls
    IngestionWorker --> DatabaseManager : opens session
    IngestionWorker --> AnomalyModel : supplies to scorer
    IngestionWorker ..> SocketManager : post-commit callback
    AnomalyModel --> FeatureExtractor : per asset
    AnomalyModel --> WalletWatchlist : matches parties
    AnomalyModel --> BaseAnomalyDetector : selects detector
    BaseAnomalyDetector <|-- IsolationForestDetector
    BaseAnomalyDetector <|-- GraphDetectorAdapter
    Bridge "0..1" -- "0..*" Transaction : identifies
    Transaction "1" -- "0..*" AnomalyDetection : anomalies
    Transaction "1" -- "0..*" Alert : alerts
```

### 4.5 Activity Diagram

The activities follow four operator questions. How is the node prepared? How is an incoming movement scored? When does an alert reach the dashboard? How does the browser gain access to protected data?

#### 4.5.1 Activity Diagram: Automated Validator Node Orchestration

`resolve_target` honors an explicit deployment choice. In automatic mode, Linux selects local deployment. On other platforms, a configured external endpoint selects remote verification. Otherwise the resolver tries Docker, then WSL on Windows, and finally remote verification. Local checks use loopback RPC even when the monitoring endpoint is external. A remote check with waiting disabled performs a single health probe.

```mermaid
flowchart TD
    A["Resolve auto, local, docker, wsl or remote"] --> B{"Dry run?"}
    B -->|yes| P["Record preview result"]
    B -->|no| C{"Target"}
    C -->|remote| R["Probe remote health or wait for verified sync"]
    C -->|local| L["Validate host, install qied, configure node and genesis"]
    C -->|docker| D["Generate Dockerfile and Compose configuration"]
    C -->|wsl| W["Check WSL availability"]
    L --> V["Validate binary and configuration"]
    V --> S{"Start requested?"}
    D --> S
    W --> S
    S -->|yes| T["Start target. WSL start checks initialized files"]
    S -->|no| E["Report preparation result"]
    T --> H{"Wait for sync?"}
    H -->|yes| F["check_local_sync over loopback with bounded attempts"]
    H -->|no| E
    F --> E
    R --> E
```

#### 4.5.2 Activity Diagram: Real-Time Transaction Anomaly Detection

For opaque Tendermint entries the worker derives a deterministic SHA-256 identity from the raw transaction bytes. The EVM reader uses `eth_getBlockByNumber` with `pending` and full transaction objects. A proposed height alone is compatible with pending status. A real block hash or a block number with a transaction index signals inclusion. If no valid pending entries remain, the reader checks `txpool_content`. An explicitly empty supported response and an unavailable feed have different health states.

On successful EVM execution the worker validates ERC-20 `Transfer` logs, ignores removed, malformed or mismatched entries and deduplicates indexed logs. It uses `eth_call` for token decimals and symbols. The native payment keeps the bare hash when positive. Otherwise the first token transfer can use it. Other token keys append `#logN` using the decimal log index, or `#ttN` using the transfer ordinal when the index is missing. Additional IBC messages use `#msgN`. If native value arrives after a token already owns the bare hash, the worker can rekey the token and insert the native movement together. The token row ID and alert links survive, and the model renames its history entry after commit.

```mermaid
flowchart TD
    A["Read enabled mempools, blocks and explorer snapshots"] --> B["Filter mined entries and match execution evidence"]
    B --> Logs["Expand successful ERC-20 logs and decoded IBC messages"]
    Logs --> C["Normalize movement keys, routes, parties, amounts and assets"]
    C --> D{"New movement, status change or richer asset data?"}
    D -->|no| Skip["Skip duplicate observation"]
    D -->|yes| Match["Match row and preserve related records if rekeyed"]
    Match --> F["Select asset history and extract six features"]
    F --> G{"Detector returns a score?"}
    G -->|yes| H["Apply traffic sensitivity, amount and watchlist rules"]
    H --> I["Persist movement, detection, baseline evidence and linked alert"]
    G -->|no| J["Preserve prior score or store new row as unscored"]
    I --> K["Commit, align any renamed history key and publish"]
    J --> K
    K -->|unscored| R["Retry when detector is ready"]
    R --> F
```

#### 4.5.3 Activity Diagram: Alert Generation and Dashboard Visualization

Automatic alerts begin at Medium (40), High (60) or Critical (80). The scorer locates an automatic alert by its stored ID. For older detections without the ID, it requires one unambiguous match to the saved trigger evidence. Ambiguous legacy records are protected against replacement or duplication. A separate manual report can coexist with the automatic alert. Resolving either records an operator decision and leaves the measured score and execution state intact.

```mermaid
flowchart TD
    A["Current assessment"] --> B{"Linked automatic alert?"}
    B -->|resolved| Keep["Keep review closed"]
    B -->|open| C{"Score at least 40?"}
    B -->|none| D{"Score at least 40?"}
    B -->|ambiguous earlier trigger| Preserve["Preserve existing reports without duplicating"]
    C -->|yes| Up["Update tier and preserve trigger"]
    C -->|no| Auto["Set resolved time and retain last alert tier"]
    D -->|yes| New["Create open anomaly alert"]
    D -->|no| Low["Keep detection only"]
    Up --> Commit["Commit scoring session"]
    Preserve --> Commit
    Auto --> Commit
    New --> Commit
    Low --> Commit
    Keep --> Commit
    Commit --> Push["Publish transaction and applicable alert events"]
    Manual["Authenticated POST /api/v1/bridge/alert"] --> Report["Commit independent manual report"]
    Report -->|new_alert| UI["Refresh list and display alert by ID"]
    Push --> UI
    UI -->|open alert selected| Op["Operator resolves one or many alert IDs"]
    Op --> Done["Commit resolution and emit alert_resolved"]
```

#### 4.5.4 Activity Diagram: Web3 Wallet Authentication

The nonce store binds the issued message to the wallet address. Verification consumes the challenge before checking the EIP-191 signature. A failed signature therefore requires a fresh challenge. The wallet proves identity, while server-side operator authorization controls resolution. A protected request with an invalid token returns 401. A signed-in wallet without operator rights receives 403 on resolution.

```mermaid
flowchart TD
    A["Connect wallet and obtain address"] --> B["POST /api/v1/auth/request-nonce"]
    B --> C{"Wallet signs returned message?"}
    C -->|declined| Out["Remain signed out"]
    C -->|yes| D["POST /api/v1/auth/verify"]
    D --> E{"Nonce current and signer matches?"}
    E -->|no| Fail["Reject request and obtain a fresh challenge"]
    E -->|yes| Token["Store HS256 JWT in browser"]
    Token --> ID["GET /api/v1/auth/me"]
    Token --> WS["Send auth.token to Socket.IO"]
    WS -->|accepted| Room["Join dashboard room"]
    WS -->|rejected| Retry["Check session and retry after successful authentication"]
    ID --> View["Use protected REST views and operator controls when allowed"]
```

### 4.6 Sequence Diagrams

Sequence diagrams model the time-ordered interaction between system components, illustrating how objects collaborate to fulfill specific use cases.

#### 4.6.1 Sequence Diagram: Real-Time Anomaly Detection and Alerting

A pending movement may be scored before settlement. The worker performs network lookups before serializing its identity check, write and post-commit callback. An exception that rolls back the write prevents publication. A later status change can produce another `new_transaction` with `is_update` and `status_history` for the same row.

Authenticated `POST /api/v1/bridge/anomaly-score` and `POST /api/v1/bridge/validate-cross-chain` share the scoring path. A duplicate submitted hash returns 409. For a scored validation, `valid` is true below 40 and false at or above 40. For unavailable inference, validation persists the observation and returns 503 with `MODEL_UNAVAILABLE`. The scoring route can return 200 with `model_available=false` and a null score.

```mermaid
sequenceDiagram
    participant W as IngestionWorker
    participant N as QIENodeManager
    participant S as Shared scorer
    participant M as AnomalyModel
    participant D as SQLAlchemy session
    participant E as SocketManager
    participant U as Signed-in console
    par Enabled pending readers
        W->>N: unconfirmed_txs or pending EVM block with txpool fallback
    and Chain loop
        W->>N: Blocks, execution results, receipts and explorer snapshots
    end
    N-->>W: Observations and available execution evidence
    W->>W: Decode movements, normalize units and match identities
    opt New movement or material update
        W->>S: score_and_persist_transaction with movement fields
        S->>M: score(transaction)
        M-->>S: Score and evidence or unavailable inference
        S->>D: Write movement and applicable detection and automatic alert
        W->>D: Exit session and commit
        W->>E: Post-commit callback invokes emit_transaction
        E-->>U: new_transaction with status_history and is_update
        opt Valid Medium, High or Critical score
            E-->>U: new_anomaly
        end
        alt Linked open alert at an actionable tier
            E-->>U: new_alert with trigger_reason and model_reason
        else Linked alert is resolved
            E-->>U: alert_resolved with alert_id
        end
    end
```

#### 4.6.2 Sequence Diagram: Automated Node Setup and Synchronization

The selected target determines both the deployment action and the endpoint used for verification. A self-hosted run checks the local node even when an external gateway has been configured for monitoring. A dry run returns before deployment.

```mermaid
sequenceDiagram
    actor O as Validator operator
    participant S as QIESetupManager
    participant H as Deployment host
    participant N as QIENodeManager
    participant Q as Selected QIE endpoint
    O->>S: run_full_setup with selected CLI options
    S->>S: resolve_target(target)
    alt Dry run
        S-->>O: Preview result
    else Remote target
        S->>S: check_remote_sync with configured URLs
        S->>N: check_node_health or wait_for_sync
        N->>Q: Probe configured Tendermint or EVM endpoint
        N-->>S: Height and sync result
        S-->>O: Remote verification report
    else Self-hosted target
        S->>H: Prepare native node, Docker files, or WSL runtime
        opt Start requested
            S->>H: start_node for selected target
            opt Wait requested
                S->>S: check_local_sync selects loopback URLs
                S->>N: wait_for_sync with configured attempt limit
                N->>Q: Probe local status until synced or attempt limit
                N-->>S: Height and sync result
            end
        end
        S-->>O: Deployment result
    end
```

#### 4.6.3 Sequence Diagram: Web3 Wallet Authentication

An injected signer or explicitly enabled demo wallet signs the issued message. Protected calls use the stored bearer token. On an authentication rejection or server disconnect the live client checks `GET /api/v1/auth/me` and reconnects if the session is valid. Concurrent HTTP requests can share a single signature prompt when wallet context is available.

```mermaid
sequenceDiagram
    participant U as Next.js console
    participant W as Wallet signer
    participant A as Flask auth routes
    participant N as NonceStore
    participant S as SocketManager
    U->>A: POST /api/v1/auth/request-nonce with address
    A->>N: issue(address)
    A-->>U: nonce, message, expires_in
    U->>W: signMessage(message)
    W-->>U: EIP-191 signature
    U->>A: POST /api/v1/auth/verify with address, nonce, signature
    A->>N: consume(address, nonce)
    N-->>A: Stored message or missing challenge
    alt Valid challenge and matching recovered address
        A-->>U: token, token_type, expires_in, address, is_operator
        U->>A: GET /api/v1/auth/me with bearer JWT
        A-->>U: address, expires_at, is_operator
        U->>S: Connect with auth.token
        S->>S: Decode JWT and join dashboard room
        opt Session expires before a later emission
            S-->>U: Disconnect expired session
            U->>A: GET /api/v1/auth/me and refresh if needed
        end
    else Expired nonce or invalid signature
        A-->>U: HTTP 401
    end
```

### 4.7 Collaboration Diagrams

Collaboration diagrams (also known as Communication diagrams in UML 2.x) emphasize the structural organization of objects that send and receive messages, rather than the chronological order of the messages. They are ideal for visualizing the architectural dependencies and data pathways within ValiGuard AI.

#### 4.7.1 Collaboration Diagram: System Component Interaction

The setup CLI and live worker use `QIENodeManager` for different operations. The worker passes committed movements to the application callback. The console refreshes the current transaction page on connection, merges subsequent events by movement ID and refreshes open-alert counts and filtered history. When several reports refer to one movement, the console uses alert IDs to update and dismiss them independently.

```mermaid
flowchart LR
    Setup["QIESetupManager"] -->|1. check target sync| Node["QIENodeManager"]
    Worker["IngestionWorker"] -->|2. sample mempools and fetch execution evidence| Node
    Worker -->|3. match and normalize movements| Score["score_and_persist_transaction"]
    Score -->|4. evaluate| ML["AnomalyModel"]
    Score -->|5. write within caller session| DB[("Application tables")]
    Worker -->|6. after commit| Callback["_emit_transaction_events"]
    Callback -->|emit_transaction| Events["SocketManager"]
    Callback -->|open qualifying alert| Hook["Optional webhook"]
    Events -->|7. dashboard room| UI["Validator console"]
    UI -->|8. movement detail or precise alert query| API["Flask REST"]
    API -->|9. read evidence, report or resolve| DB
    API -->|10. committed manual report or resolution| Events
    API -->|committed manual alert| Hook
```

#### 4.7.2 Collaboration Diagram: AI Intelligence Core Object Collaboration

The scorer passes amount, parties, time, hash and asset identity to `AnomalyModel.score`. The model selects an extractor by asset and snapshots prior positive values before extraction updates history. Its six inputs are `value_normalized`, `frequency_deviation`, `hour_sin`, `hour_cos`, `day_sin` and `day_cos`. Sender frequency compares the latest five minutes with the sender’s earlier cadence in a rolling 24-hour window. Both sender and amount comparisons exclude future entries and the movement being rescored.

The model input and the amount shown for review use different calculations during startup. With fewer than ten earlier positive values, the normalized amount uses `min(log1p(value) / 20, 1)` for a positive transfer. With at least ten, it uses the amount divided by the configured percentile, capped at 2. The inspection view reads `volume_comparison` from the detection. That record uses the median for 1–9 observations and the configured percentile (default 95th) from ten onward. It includes the reference, ratio, sample count and method when available. An empty baseline records a zero sample count. Missing and nonpositive amounts have no positive-volume comparison.

The scoring wrapper scales the default detector’s base risk by a traffic factor bounded between 0.90 and 1.15. An inlier is capped at 39 before additional evidence is applied. Explicit nonpositive amounts without a watchlist match are capped at 25. A movement of at least 100 asset units receives a floor of 80 when its normalized value reaches 2 or when it is at least ten times the largest prior value, provided that the history contains at least five positive transfers and its maximum is at least one unit. A watchlist match sets a minimum of 85. The final integer score is bounded to 0–100. Unknown amounts remain eligible for the available model and wallet checks.

```mermaid
flowchart TD
    S["score_and_persist_transaction"] -->|1. score movement| M["AnomalyModel"]
    M -->|2. match sender and receiver| W["WalletWatchlist"]
    M -->|3. compare_volume and extract_features| F["FeatureExtractor for this asset"]
    F -->|six inputs and reference evidence| M
    M -->|4. predict_raw with features and context| D["IsolationForestDetector"]
    D -->|5. prediction and decision score| M
    M -->|6. risk, reason, version, timing and volume comparison| S
    S -->|7. update movement and available evidence| DB[("SQLAlchemy session")]
    S -->|8. identify automatic alert and preserve trigger| Alert["Alert linked by automatic_alert_id"]
    Alert --> DB
```

### 4.8 State Transition Diagrams

State Transition Diagrams model the dynamic behavior of entities within the system, illustrating the distinct states an object can occupy and the triggers that cause transitions between those states.

#### 4.8.1 The Transaction Lifecycle

Execution and review evolve independently. A movement can first appear as confirmed or failed. Repeated observations of the same status add no transition. The worker rejects stale pending observations after settlement and preserves a recorded failure against later inclusion-only data. If an EVM receipt is delayed, the worker can reconcile additional token movements before settling the pending parent. A sibling movement receives only its own observed states.

`status_history` uses the recorded changes from `features_used` when available and otherwise falls back to the current state in transaction history. A movement can be unscored in any execution state. A failed rescore preserves valid prior evidence. If a manual report introduces an unknown hash, the API creates a provisional transaction for the foreign key. The scorer excludes that provisional state from the observed lifecycle when the first real evidence arrives.

```mermaid
stateDiagram-v2
    state "Execution status" as Exec {
        [*] --> PENDING : Pending observation or awaiting outcome
        [*] --> CONFIRMED : First observation confirmed
        [*] --> FAILED : First observation shows failure
        PENDING --> PENDING : Await receipt or matching result
        PENDING --> CONFIRMED : Success or supported confirmation evidence
        PENDING --> FAILED : Receipt or execution result shows failure
        CONFIRMED --> FAILED : Later execution evidence shows failure
        FAILED --> FAILED : Ignore later inclusion without new outcome
    }
    state "Automatic alert and review" as Review {
        [*] --> NoAlert
        NoAlert --> NoAlert : Unscored or score below 40
        NoAlert --> Open : First qualifying score of at least 40
        Open --> Open : Rescore remains actionable
        Open --> Resolved : Operator closes alert or score falls below 40
        Resolved --> Resolved : Later automatic rescore
    }
    state "Independent manual report" as Manual {
        [*] --> Reported : Authenticated report committed
        Reported --> Reported : Automatic rescore preserves report
        Reported --> Reviewed : Operator resolves report
    }
```

#### 4.8.2 The Validator Node Lifecycle

For self-hosted targets, preparation, startup and synchronization are separate milestones. Tendermint reports height and `catching_up`. The EVM fallback reads `eth_blockNumber` and `eth_syncing`. Height alone leaves sync unknown. Remote verification begins at the endpoint check. A dry run ends after target selection, and a start without a requested wait can finish before sync is established. Registration and active validator-set membership require chain evidence.

```mermaid
stateDiagram-v2
    [*] --> Preview : Dry run requested
    Preview --> [*] : Return plan
    [*] --> Preparing : Self-hosted setup
    Preparing --> Ready : Target prerequisites and configuration ready
    Preparing --> SetupFailed : Validation or setup fails
    Ready --> Checking : Start succeeds and wait requested
    Ready --> Started : Start succeeds without waiting
    Ready --> SetupFailed : Start fails
    Started --> [*] : Report startup only
    [*] --> Checking : Verify existing remote endpoint
    Checking --> Syncing : Node reports catching up
    Checking --> Synced : Node health confirms sync
    Checking --> Unknown : Sync evidence unavailable
    Syncing --> Checking : Retry while waiting
    Syncing --> Incomplete : Wait exhausted or single probe ends
    Unknown --> Checking : Retry while waiting
    Unknown --> Incomplete : Wait exhausted or single probe ends
    Synced --> Checking : Refresh health
    Checking --> Incomplete : Bounded wait ends without verified sync
    Ready --> [*] : Start disabled
    SetupFailed --> [*]
    Incomplete --> [*]
```

### 4.9 Component Diagram

Flask hosts the API, SQLAlchemy sessions, optional ingestion worker, detector and Socket.IO service. In live mode the browser refreshes public status and eligible protected data every five seconds. Backend node telemetry is cached for 30 seconds. When background services are active, `node_status` is broadcast every ten seconds. The public `GET /health` and `GET /api/v1/qie/node/status` expose service and model availability. The latter includes feed health. `GET /api/v1/qie/evm/status` checks EVM status and `GET /api/v1/qie/account/{address}` supplies QIE balance data. Validator information and signed transaction submission use protected `GET /api/v1/qie/validator/info` and `POST /api/v1/qie/transaction/broadcast`.

`GET /api/v1/bridge/history` accepts `severity`, `flagged`, `tx_hash`, `source_chain`, `from`, `to`, `transaction_id`, `sort`, `limit` and `offset`. Dates apply to the movement timestamp. Default ordering uses descending timestamp, then ID. The live list uses `sort=recent`, which takes the first available value of `updated_at`, `created_at` and `timestamp`, then breaks ties by descending ID. The API defaults to 15 rows, allows 1–100, and requires a nonnegative offset. Pausing freezes the visible snapshot while incoming data continues to update the live list. Resuming refreshes the first page.

`TransactionDrawer` requests `GET /api/v1/bridge/history?transaction_id={id}&limit=1` to read `features_used` and `model_version` without rerunning inference. It displays the saved amount reference, five-minute sender activity, UTC model time, watchlist result and traffic factor where available. Copy controls use the parent blockchain hash. **Inspect alerts** queries by movement ID, which distinguishes separate payouts from the same transaction.

The authenticated analytics routes serve different counts. `GET /api/v1/analytics/daily-stats` returns seven daily buckets. The low-risk percentage excludes unscored rows, and tier counts use detection time. Each traffic bucket reports distinct parent hashes in `tx_count`, movement rows in `total_transactions`, observed native QIE in `total_volume` and confirmed native bridge QIE in `bridge_volume`. Bridge attribution uses a linked bridge, a registered or configured contract party, or a normalized IBC route. `GET /api/v1/analytics/open-anomalies` counts distinct currently flagged movements with unresolved Medium, High or Critical anomaly alerts created in the last 24 hours. `GET /api/v1/analytics/validator-stats` supplies validator and route data. `GET /api/v1/analytics/model-accuracy` reads saved evaluation metrics.

```mermaid
flowchart TB
    Browser["Next.js / React console"] -->|EIP-191 signature| Auth["Flask auth routes and NonceStore"]
    Browser -->|status and protected queries| API["Flask REST routes"]
    Browser --> Detail["TransactionDrawer"]
    Detail -->|exact movement and alert queries| API
    Browser --> Feed["Transaction list and paused snapshot"]
    Browser --> Timing["InferencePanel"]
    Browser -->|JWT handshake| Events["SocketManager"]
    CLI["Node setup CLI"] --> Node["QIENodeManager"]
    Worker["IngestionWorker"] --> Node
    Worker --> Scorer["Shared scorer"]
    API --> Scorer
    Scorer --> Model["AnomalyModel, detector registry and feature extractor"]
    Model --> Weights[("Versioned detector artifact")]
    Scorer --> ORM["SQLAlchemy session"]
    API --> ORM
    ORM --> DB[("PostgreSQL or SQLite")]
    Worker -->|committed movement| Events
    API -->|committed alert changes| Events
    Events -->|node_status, new_anomaly, new_alert and alert_resolved| Browser
    Events -->|new_transaction| Feed
    Events -->|timed new_transaction samples| Timing
    API -->|optional asynchronous notification| Hook["Alert webhook"]
```

### 4.10 Deployment Diagram

`start_project.py` launches Flask on port 5000, waits for `/health`, then starts `new_frontend` on port 3001 and opens the dashboard unless `--no-browser` is supplied. The browser uses same-origin paths. Next.js rewrites `/api/*`, `/health` and `/socket.io/` using `VALIGUARD_BACKEND_URL`, then `NEXT_PUBLIC_API_URL`, with `http://127.0.0.1:5000` as the fallback. The Flask routes `/`, `/dashboard` and `/dashboard.html` return service metadata including the dashboard URL. The Nginx development configuration listens on port 80. The production configuration redirects port 80 to TLS on 443 and routes UI, API and Socket.IO traffic to their services.

The QIE deployment target can be local Linux, Docker, WSL or a remote endpoint. Local defaults include P2P 26656, Tendermint RPC 26657, EVM RPC 8545, Cosmos REST 1317 and gRPC 9090. `QIE_RPC_URL` and `QIE_EVM_RPC_URL` configure the monitoring interfaces. `QIE_RPC_PROTOCOL` supports `auto`, `tendermint` and `evm`. `MEMPOOL_ENABLED` controls pending readers and `QIE_EVM_RPC_ENABLED` controls EVM polling. The proposal specifies PostgreSQL for the primary deployment. `DATABASE_URL` selects the database, with file-backed SQLite as the local fallback. The launcher requires a distinct demo database. An optional alert webhook uses `VALIGUARD_ALERT_WEBHOOK_URL` or `WEBHOOK_URL` and sends JSON asynchronously with a five-second timeout.

```mermaid
flowchart LR
    subgraph Client["Operator device"]
        B["Browser running console"]
        W["Browser wallet"]
    end
    subgraph Host["Application host"]
        Edge["Optional Nginx on 80 or 443"]
        Next["Next.js server on 3001"]
        Flask["Flask and Socket.IO on 5000"]
        Worker["In-process chain loop and enabled mempool readers"]
        Model["Trained detector and per-asset histories"]
        Checkpoint[("Optional block checkpoints")]
        CLI["Python setup CLI"]
    end
    Q["Self-hosted qied or remote QIE RPC"]
    Extra["Explorer and Cosmos REST providers"]
    DB[("PostgreSQL service or local SQLite file")]
    W -->|sign challenge| B
    B -->|direct development access| Next
    B -->|proxied access| Edge
    Edge -->|UI| Next
    Edge -->|API and Socket.IO| Flask
    Next -->|same-origin rewrites| Flask
    Flask --> Worker
    Flask --> DB
    Flask -->|optional alert POST| Hook["Webhook receiver"]
    Worker --> Model
    Worker --> Checkpoint
    Worker --> DB
    Worker -->|Tendermint 26657 or EVM 8545 by default| Q
    Worker -->|supplemental telemetry| Extra
    Flask -->|node status| Q
    CLI -->|deploy locally or verify selected endpoint| Q
```
