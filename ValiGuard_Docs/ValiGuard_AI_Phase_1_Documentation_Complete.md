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

ValiGuard AI gives QIE validators two views of a transfer: its execution state on the network and its risk relative to earlier activity. The worker reads pending and included transactions through the available Tendermint and EVM interfaces. It decodes movements, preserves unknown amounts and asset identities, and compares each observation with a rolling history for its asset. A trained Isolation Forest uses amount, sender frequency, and time of occurrence to produce a 0–100 risk score. A score of 40 or higher can open an alert while the transaction is still pending.

The Next.js dashboard brings node height and synchronization, validator voting power, bridge traffic, and the alert history into one view. It receives committed updates over Socket.IO. An operator can inspect the original trigger alongside the latest explanation after settlement or rescoring. Python tooling also prepares and starts a QIE node or checks a remote endpoint. Pre-settlement visibility depends on the provider exposing the pending transaction.

---

## Area of Project

The project falls under the areas of Artificial Intelligence, Blockchain Technology, Web Application, Cybersecurity.

## Technologies Used

The API uses Python, Flask, Pydantic, Flask-SocketIO, PyJWT, and eth-account. SQLAlchemy manages sessions for PostgreSQL or SQLite, and Alembic versions the schema. NumPy and scikit-learn support feature extraction and Isolation Forest inference. The training pipeline uses the Python CSV module for dataset export and joblib for model artifacts.

The console uses Next.js 16, React 19, Tailwind CSS 4, ethers v6, Socket.IO Client 4, and Chart.js 4 with react-chartjs-2. Python and Bash support QIE Network V3 node setup. Tendermint RPC, EVM JSON-RPC, and supplementary explorer and Cosmos REST data supply telemetry. Nginx configuration is provided for reverse proxying.

---

## Chapter 1: Introduction to the Problem

### 1.1 Introduction

Cross-chain bridges move assets and messages between networks. A valid signature establishes who authorized a transaction. It gives a validator little context about whether the amount, sender activity, or route is unusual. The proposal cites the Ronin and Wormhole incidents as motivation for giving validators that context before final settlement when pending data is available.

ValiGuard AI observes the QIE side of this process. A single transaction can contain several asset movements. The monitor keeps their quantities and units distinct and tracks the execution outcome as more evidence arrives.

### 1.2 Purpose

The project gives a validator an early warning and an explanation they can inspect. For example, an operator reviewing a large bridge transfer can compare its amount with earlier transfers of the same asset, read the reason it crossed an alert threshold, and see whether the transfer later succeeded. Node orchestration and health monitoring give the operator the infrastructure context for interpreting gaps in that feed.

### 1.3 Objective

1. Monitor QIE mainnet bridge activity through pending and block data, subject to the interfaces exposed by the provider.
2. Estimate risk on a 0–100 scale from volume, frequency, and temporal deviations. The proposal sets an inference target below 100 ms per transaction.
3. Present node health, sync status, voting power, live risk events, and bridge traffic in one validator dashboard.
4. Automate QIE V3 node setup and synchronization checks through Python, with deployment paths for supported hosts.

### 1.4 Existing Solutions

The proposal identifies three comparison points. Forta uses monitoring bots for contracts and transactions. Hypernative monitors on-chain and off-chain activity for early warnings. Tenderly provides transaction simulation, debugging, and monitoring for developers.

ValiGuard AI addresses the QIE validator's workflow by combining node setup, network health, transaction-level anomaly reasoning, and alert review in the same project.

### 1.5 Proposed Solution

1. **Network observation.** The worker polls the QIE node through supported Tendermint and EVM methods. On the public QIE gateway it also reads recent explorer transactions. It distinguishes native transfers, token movements, contract interactions, and identified bridge routes.
2. **Risk assessment.** The scorer evaluates six model inputs against per-asset history, adjusts the risk for traffic conditions, and includes high-volume and flagged-wallet evidence in its explanation.
3. **Operations and persistence.** Python manages node deployment or remote sync checks. Flask serves status and history. SQLAlchemy commits each scoring result and any associated alert before the application publishes it.
4. **Operator review.** The dashboard shows current activity through Socket.IO and queries persisted history through REST. A validator can trace an alert to its movement, original trigger, current score, and resolution.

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
2. Observe QIE mainnet mempool and block activity, decode supported EVM, Cosmos, and IBC movements, and track their asset, route, and execution status. Pending coverage depends on provider support.
3. Assess each ingested movement using a trained detector, asset-specific baselines, and a 0–100 score. Retain newly unscored observations for recovery when inference is unavailable.
4. Create Medium, High, or Critical alerts, retain the first trigger reason, and expose the review and resolution history.
5. Combine node telemetry, live transactions, risk distribution, and bridge traffic in a responsive console. Separate settled native QIE bridge volume from total observed native volume and token quantities.
6. Persist bridge and validator records, transactions, detections, and alerts in a relational database.

**Out-of-Scope Functionalities:**

Autonomous transaction blocking or reversal, formal smart-contract verification, deploying non-QIE consensus clients, and native mobile applications fall outside this phase. Node synchronization and funded validator registration are separate operations.

#### 2.1.3 Definitions, Acronyms, and Abbreviations

**Table 2.1: Acronyms and Abbreviations**

| Acronym/Abbreviation | Definition |
| :--- | :--- |
| **AI** | Artificial Intelligence. |
| **API** | Application Programming Interface. |
| **Aqie** | Native QIE base denomination. 10¹⁸ aqie equal 1 QIE. Stored movement amounts carry their own asset identity. |
| **CLI** | Command Line Interface. |
| **CORS** | Cross-Origin Resource Sharing. |
| **DeFi** | Decentralized Finance. |
| **EVM** | Ethereum Virtual Machine. |
| **JSON** | JavaScript Object Notation. |
| **JWT** | JSON Web Token. |
| **ML** | Machine Learning. |
| **ORM** | Object-Relational Mapping. |
| **RPC** | Remote Procedure Call. The worker polls Tendermint and EVM interfaces for observations and execution evidence. |
| **SPA** | Single-page application. The validator console changes views and consumes JSON and Socket.IO data in the browser. |
| **TVL** | Total value locked. The console’s settled bridge volume measures transfers over a period, a different quantity from the assets locked at a point in time. |
| **TPS** | Transactions Per Second. |
| **WSL** | Windows Subsystem for Linux. |

**Table 2.2: Domain and Technical Definitions**

| Term | Definition |
| :--- | :--- |
| **Anomaly Detection** | Comparing an observation with historical behavior and contextual signals to surface transfers for review. |
| **Baseline** | The established historical pattern of normal transaction behavior (volume, frequency, temporal patterns) against which the AI Intelligence Core measures current transactions to compute deviation. |
| **Blockchain Bridge** | A protocol connecting two economically and technologically separate blockchains to enable the transfer of assets and data across distinct networks. |
| **Consensus** | The mechanism by which a decentralized network agrees on the current state of the blockchain. The validator node participates in this process. |
| **False Positive** | An error in data evaluation where the ML model incorrectly flags a normal, legitimate transaction as anomalous. |
| **Inference** | The process of using a trained machine learning model to make a prediction (calculate a risk score) on new, unseen transaction data. |
| **Isolation Forest** | An unsupervised machine learning algorithm used for anomaly detection. It isolates anomalies by randomly selecting a feature and selecting a split value between the maximum and minimum values of that feature. |
| **Mempool** | The waiting area for pending transactions before they are validated and added to a block. ValiGuard AI monitors this for preemptive threat detection. |
| **Node Orchestration** | The automated management of the lifecycle of a blockchain node, including installation, configuration, initialization, and synchronization. |
| **Qied** | The specific command-line binary (daemon) for the QIE Network V3 blockchain client. |
| **Risk Score** | An integer from 0 to 100 at inference, expressing relative risk. A missing score denotes unavailable inference. |
| **Semantic Visibility** | The capacity of a system to understand the context, intent, and risk profile of a transaction, beyond its mathematical cryptographic validity. |
| **Syntactic Validation** | The mathematical verification of cryptographic signatures on a blockchain, ensuring the transaction format is correct without assessing the intent of the transaction. |
| **Tendermint** | The Byzantine Fault Tolerant (BFT) consensus engine used by the QIE Network, which the system interacts with via RPC. |
| **Unsupervised Learning** | Learning a reference distribution from feature vectors without requiring an attack label for each training transaction. |
| **Validator** | An entity in a Proof-of-Stake blockchain network responsible for creating new blocks and voting on the validity of transactions. |

### 2.2 Overall Description

This section provides a high-level perspective of the ValiGuard AI system, outlining the operational context, core functional categories, user demographics, system constraints, and the strategic apportioning of requirements across development phases.

#### 2.2.1 Product Perspective

The platform runs off-chain. A Flask process hosts the API, authenticated Socket.IO room, and optional background ingestion worker. The worker uses a node manager to read network data and writes through the same scoring and persistence functions used by API ingestion. The Next.js console combines public node status with authenticated analytics and alert history.

The setup CLI runs independently of the dashboard. PostgreSQL is the proposal's primary database. The application uses file-backed SQLite by default when a database URL is absent.

#### 2.2.2 Product Functions

The system configures and checks validator nodes, polls supported data sources, normalizes movements, and scores them against per-asset baselines. It records a detection for each successfully scored movement and opens an alert at Medium or above. The console displays recent transfers, network and bridge traffic, risk distribution, validator statistics, and a searchable alert history.

#### 2.2.3 User Characteristics

A validator operator configures node access and reviews live telemetry. An authenticated analyst can search alert history and inspect the recorded evidence. Alert resolution additionally requires operator authorization. Public node status can be viewed before wallet sign-in.

#### 2.2.4 Constraints

1. The native setup check requires at least two CPU cores, 4 GiB total RAM, and 100 GiB free disk. Deployment also depends on a compatible binary and usable genesis configuration. WSL startup expects an initialized Linux installation.
2. RPC access determines coverage. A reachable endpoint can lack a mempool or sync method. An empty supported mempool and an unavailable feed have different meanings.
3. Before-settlement review requires a pending observation. An opaque payload may leave the parties, amount, asset, or route unknown. A missing EVM execution receipt can leave an included movement pending.
4. Risk assessment is advisory. Operators review alerts off-chain. Syncing a node alone does not establish its stake or voting power.

#### 2.2.5 Assumptions and Dependencies

- Live monitoring depends on reachable QIE endpoints and the methods they expose. Explorer and registry data may supplement the RPC feeds.
- Scoring depends on a loadable trained detector. At worker startup, the app can hydrate rolling histories from up to 1,000 recent stored transactions in chronological order. With little history the extractor uses its cold-start rules.
- The browser uses a compatible wallet for real sign-in. The build can explicitly enable a local demo signer. Server authorization determines a wallet's resolution privileges.
- A writable database is required for durable audit records. Saved checkpoints allow supported feeds to resume after a restart when a checkpoint path is in use.

#### 2.2.6 Apportioning of Requirements

**Phase 1 (Foundational Architecture & Orchestration).** The schema, migrations, Flask API, deployment CLI, and wallet-enabled Next.js console are present. Node deployment and validator registration have distinct prerequisites and outcomes.

**Phase 2 (AI Intelligence Core & Real-Time Telemetry Integration).** The current code already implements the trained Isolation Forest, real mempool and block ingestion, receipt reconciliation, JWT authentication, Socket.IO events, asset-aware analytics, and alert review. The launcher selects live ingestion by default. Its explicit demo mode uses a separate database and disables the live worker.

The proposal's network coverage, congestion tolerance, and latency objectives remain acceptance criteria. The recorded inference benchmark is described in NFR-01. Production end-to-end timing and sustained load require deployment measurements. A graph-detector adapter defines an extension point for a future trained implementation.

### 2.3 Specific Requirements

This section details the precise functional and non-functional requirements of the ValiGuard AI system. Each requirement is uniquely identified to ensure traceability throughout the software development lifecycle and testing phases.

#### 2.3.1 Functional Requirements

**Node Orchestration and Management**
*   **FR-01:** Provide Python orchestration through `QIESetupManager.run_full_setup`. Native setup checks resources, obtains and installs `qied`, and validates the binary and configuration.
*   **FR-02:** Apply the moniker, chain ID, node home, peer/seed settings, ports, and genesis for the selected deployment. Docker setup generates container configuration. WSL can start an initialized node. Remote verification queries an existing endpoint.
*   **FR-03:** Report height and catching-up state through `GET /api/v1/qie/node/status`. Use Tendermint `status` or supported EVM telemetry. Expose an unknown sync state when the provider cannot establish it.

**Transaction Ingestion and Processing**
*   **FR-04:** Continuously observe pending and included QIE movements. Read Tendermint `unconfirmed_txs` and `block`, and EVM pending blocks or `txpool_content` plus numbered blocks. Reconcile execution through receipts or matching Tendermint results. Supplement the public gateway with explorer data.
*   **FR-05:** Normalize movement identity (`tx_hash`), `source_chain`, `destination_chain`, `sender`, `receiver`, `value`, `asset_symbol`, and `asset_address`. Preserve missing information and distinguish native, ERC-20, IBC, and generic contract activity.
*   **FR-06:** Persist observations in SQLAlchemy sessions using PostgreSQL or SQLite. On repeated observations, update the existing movement by hash when status or asset evidence changes. Keep durable detection and alert records for audit.

**Anomaly Detection and Alerting**
*   **FR-07:** Evaluate normalized observations through `AnomalyModel` and the selected detector. The default `IsolationForestDetector` uses a trained scikit-learn model. Baselines are partitioned by asset and use prior observations.
*   **FR-08:** Produce a 0–100 risk score from normalized value, sender frequency deviation, and cyclic UTC hour and weekday features, with traffic sensitivity and watchlist evidence. Store a new transaction as unscored if inference fails. Revisit unscored rows when the model is available.
*   **FR-09:** Create an anomaly alert when a scored movement first qualifies at 40 or above. Update an existing open alert on rescore. If the score falls below 40, resolve it and retain its last alerting tier. Keep a resolved alert closed on later automatic rescoring.
*   **FR-10:** Use Low for scores below 40, Medium from 40 to below 60, High from 60 to below 80, and Critical from 80 through 100. All scored tiers receive a detection. Medium, High, and Critical qualify for alerts.
*   **FR-11:** Store the current reason, confidence, feature evidence, and model version with the detection. Preserve the first alert-triggering reason and score across subsequent evaluations so an auditor can reconstruct why the alert opened.

**Dashboard Visualization and Interaction**
*   **FR-12:** Show authenticated users a color-coded, paginated transaction feed. Read stored transactions through `/api/v1/bridge/history` and refresh the feed on committed Socket.IO events. Represent unavailable scores explicitly.
*   **FR-13:** Show node reachability, sync state, height, and validator activity. Validator statistics give voting-power percentages from chain data where available and identify the database stake-share fallback. Unknown uptime remains nullable.
*   **FR-14:** Present seven daily traffic buckets, risk-tier counts, and route analytics. Distinguish parent transactions from movement rows and confirmed native QIE bridge volume from observed native network volume. Display other assets with their own units.
*   **FR-15:** Allow authenticated users to query `/api/v1/alerts` by severity, resolution, creation-date range, and partial hash, with pagination. Return the original and current reasons. Allow authorized operators to resolve one or multiple alerts.

#### 2.3.2 Non-functional Requirements

**Performance**
*   **NFR-01:** Target less than 100 ms for inference on a single transaction. The saved evaluation for model `20261202_124314` reports 13.165 ms mean inference with a chronological split and QIE-calibrated synthetic anomalies. This measures model evaluation. The proposal also targets sub-100 ms live-feed delivery. The console measures elapsed time from the event’s `emitted_at_ms` separately from `inference_latency_ms`. Polling, commit time, and browser rendering also contribute to the time from network observation to display.
*   **NFR-02:** Target an initial dashboard load within two seconds under normal conditions. The console fetches public status separately and requests protected datasets in parallel. This target needs a timed browser run in the deployment environment.
*   **NFR-03:** Target at least 100 requests per second under concurrent load without response-time degradation. The configured Nginx request limit is an admission setting. Sustained application throughput requires a load measurement.

**Scalability**
*   **NFR-04:** Handle congestion with a background polling thread, bounded block catch-up, bounded parallel fetches, checkpointing where enabled, and retries. PostgreSQL uses a pool of 20 connections with up to 40 overflow connections. File-backed SQLite configures WAL.

**Usability**
*   **NFR-05:** Provide responsive navigation, charts, and history tables or cards at desktop and smaller screen widths.
*   **NFR-06:** Pair risk colors with text labels and icons. The console uses emerald for normal, yellow for Medium, orange for High, and red for Critical. Show explicit model and node availability indicators.

**Compatibility**
*   **NFR-07:** Support QIE Network V3, Tendermint RPC, standard EVM JSON-RPC, and EIP-191 wallet signing. Select interfaces according to the configured endpoint's capabilities.
*   **NFR-08:** Expose JSON REST requests and responses under `/api/v1`. Use Socket.IO on `/socket.io/` for dashboard events. Both are reachable through the configured proxy.

**Modularity and Maintainability**
*   **NFR-09:** Keep inference swappable through `BaseAnomalyDetector` and the detector registry selected by `VALIGUARD_ML_DETECTOR`. Isolation Forest is the operational default. The graph adapter is an extension point.
*   **NFR-10:** Version schema changes through SQLAlchemy and Alembic. Migrations cover shared severity, nullable raw fields, and transaction asset identity. The asset backfill labels only known native legacy rows.

**Security**
*   **NFR-11:** Protect private REST routes with an HS256 bearer JWT issued after EIP-191 verification. Check the JWT on Socket.IO connect and operator authorization on alert resolution. Public node status and health are available without wallet sign-in.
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
| **Post-Condition** | The browser stores a 24-hour bearer token. `/api/v1/auth/me` identifies the wallet and reports operator privileges. |
| **Basic Flow** | 1. Request accounts and `POST /api/v1/auth/request-nonce` with `address`. Sign the returned message using ethers `signMessage`.<br>2. `POST /api/v1/auth/verify` sends `address`, `nonce`, and `signature`. The server consumes the five-minute challenge and checks the recovered signer against its stored message. An expired challenge or invalid signature returns 401. A valid JWT authenticates protected REST calls and the Socket.IO handshake. |

```mermaid
flowchart LR
    User["Wallet holder"] --> Login(["Connect wallet"])
    Login --> Issue(["Request one-time message"])
    Issue --> Sign(["Sign issued message"])
    Sign --> Verify(["Verify nonce and signer"])
    Verify --> Session(["Read identity and join live feed"])
    Verify --> Retry(["Request a fresh challenge on rejection"])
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
| **Basic Flow** | 1. Invoke `python backend/qie_setup_manager.py setup` with the selected options. `--dry-run` previews the selected target. `--no-start` and `--no-wait-sync` control local execution.<br>2. Native setup checks resources, installs and configures `qied`, initializes genesis, and validates the setup. Docker generates deployment files. WSL expects initialized files. When enabled, start the self-hosted node and check loopback sync. A remote target probes its configured endpoint. Report unknown sync or timeout when the check cannot establish completion. |

```mermaid
flowchart LR
    User["Validator operator"] --> Setup(["Choose target and setup options"])
    Setup --> Preview(["Preview plan"])
    Setup --> Local(["Prepare native, Docker, or WSL node"])
    Setup --> Remote(["Verify remote endpoint"])
    Local --> Loop(["Check deployed node over loopback"])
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
| **Post-Condition** | The movement is stored with its observed execution status and score when available. Subsequent settlement and asset enrichment update the same movement identity. |
| **Basic Flow** | 1. Poll supported pending and block interfaces, fetching execution evidence and decoding supported movements. Look up token metadata where needed. Skip duplicate observations without new evidence.<br>2. Normalize each movement, preserve unavailable fields, and call the shared scorer. Store the transaction, detection on successful inference, and any qualifying alert in the same session. Commit before publishing. If the model is unavailable, retain new observations as unscored for recovery. |

```mermaid
flowchart LR
    Chain["QIE providers"] --> Poll(["Read pending and included transactions"])
    Poll --> Decode(["Decode movements and execution evidence"])
    Decode --> Score(["Evaluate against the asset baseline"])
    Score --> Save(["Commit movement and available risk evidence"])
    Save --> Feed(["Publish committed update"])
    Save --> Recover(["Revisit unscored movements"])
```

**Table 3.4: Use Case Scenario: Generate & Visualize Security Alerts**

| Use Case ID | UC-04 |
| :--- | :--- |
| **Use Case Name** | **Generate & Visualize Security Alerts** |
| **Description** | Notify connected validators of actionable risk and keep the review record current. |
| **Primary Actor** | Validator operator |
| **Secondary Actor** | Scoring function, SQLAlchemy, `SocketManager`, and dashboard |
| **Pre-Condition** | A scored observation has committed. The live client holds a valid JWT. |
| **Post-Condition** | An actionable alert carries its severity and original trigger. The operator can review or resolve it. The transaction retains its separate chain execution state. |
| **Basic Flow** | 1. On a score of at least 40, create or update the open anomaly alert. On a later score below 40, mark it resolved and preserve its last actionable tier. A resolved record stays closed during rescoring.<br>2. Emit `new_transaction` for the committed observation, `new_anomaly` for a valid Medium+ score, and `new_alert` for an open alert. Emit `alert_resolved` for a resolved record. The console refreshes the feed and filtered history. An authorized operator can also resolve one alert with `PATCH /api/v1/alerts/{alert_id}/resolve` or several with `POST` or `PATCH /api/v1/alerts/resolve-bulk`. |

```mermaid
flowchart LR
    Scorer["Scoring service"] --> Review(["Apply 40 / 60 / 80 tier boundaries"])
    Review --> Change(["Create, update or resolve alert"])
    Change --> Push(["Publish committed alert state"])
    Push --> Inspect(["Inspect original and current reasons"])
    User["Validator operator"] --> Inspect
    User --> Close(["Resolve selected open alerts"])
```

**Table 3.5: Use Case Scenario: Review Historical Alerts**

| Use Case ID | UC-05 |
| :--- | :--- |
| **Use Case Name** | **Review Historical Alerts** |
| **Description** | Search the durable audit history and inspect the evidence for an alert. |
| **Primary Actor** | Authenticated operator or auditor |
| **Secondary Actor** | Flask alert query and database |
| **Pre-Condition** | A valid bearer token is available. The selected filter combination may match zero records. |
| **Post-Condition** | The console displays the matching page, total count, transaction context, and available reasons and features. |
| **Basic Flow** | 1. Choose severity, resolution, partial transaction hash, and/or creation dates. The console sends `GET /api/v1/alerts` with `severity`, `resolved`, `tx_hash`, `from`, `to`, `limit`, and `offset` as applicable.<br>2. Validate filters and query by alert creation time (a date-only `to` includes the entire day). Return newest first, breaking ties by descending alert ID. The API defaults to 50 results, accepts 1–100, and requires a nonnegative offset. The console requests pages of 50. Invalid filters return 400. |

```mermaid
flowchart LR
    Auditor["Signed-in reviewer"] --> Select(["Set history filters"])
    Select --> Query(["GET /api/v1/alerts"])
    Query --> Rows(["Read alerts with transactions and latest detection"])
    Rows --> Page(["View matching page and total"])
    Page --> Reason(["Inspect trigger reason and current evidence"])
```

---

## Chapter 4: Design

### 4.1 Architecture Diagram

The six layers in the proposal have distinct responsibilities. QIE supplies the observations. Orchestration provisions a node or checks a remote endpoint, while the ingestion worker reads and normalizes movements. The AI core computes a score and reason. Flask and the worker share a SQLAlchemy persistence path. The presentation layer reconstructs the initial view from REST and receives committed changes via Socket.IO.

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
    end
    Setup -->|sync checks| Node
    Node --> TM
    Node --> EV
    Node --> EX
    Worker -->|poll| Node
    Worker --> Score
    REST -->|API ingestion| Score
    Score --> Model
    Model --> Features
    Model --> Detector
    Score --> DB
    REST -->|history and aggregates| DB
    Worker -->|after commit| Socket
    REST -->|committed events| Socket
    Web -->|HTTP| REST
    Socket -->|dashboard room| Web
```

### 4.2 ERD with Data Dictionary

The five application tables below are shown at Alembic revision `c3d4e5f6a7b8`. The ERD shows application entities. Alembic maintains its revision identifier separately in `alembic_version.version_num`. A transaction can have zero or one matched bridge. The child foreign keys allow multiple detections and alerts per transaction. The automatic scorer updates a detection in place and reuses the first alert it finds. Those behaviors are application rules. The database enforces uniqueness on the movement hash, bridge address, and validator address.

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

Every column is listed with its nullability. Defaults and update times are assigned by SQLAlchemy on ORM writes. Enum columns persist uppercase member names and serialize lowercase values in the API. SQLAlchemy uses native enum types on PostgreSQL and its string representation on SQLite. `raw_entry` and transaction `severity` are derived response fields. Voting-power percentage is computed from chain data or stake share.

The enum type names are `bridgestatus`, `transactionstatus`, `severitylevel`, and `alerttype`. The initial migration created the five tables. Revision `a1f2c3d4e5b6` mapped legacy alert severity to the shared four-tier enum. Revision `b2c3d4e5f6a7` allowed missing parties, amount, chain labels, and bridge ID for raw movements. Revision `c3d4e5f6a7b8` permits unknown uptime and adds nullable asset fields. Its backfill marks only known native QIE transfers. Composite indexes include `bridges(chain_name, created_at)` and `transactions(bridge_id, created_at)`.

**Table 4.1: Data Dictionary: Bridges**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Bridge record identifier. |
| `address` | String(255) | NOT NULL, unique, indexed | Unique registered contract or bridge identifier. |
| `chain_name` | String(50) | NOT NULL, composite-indexed with `created_at` | Chain or route label associated with the monitored bridge. |
| `status` | BridgeStatus | NOT NULL, default `ACTIVE` | Operational registry state. Allowed values: ACTIVE, PAUSED, INACTIVE. |
| `created_at` | DateTime | NOT NULL, indexed, default UTC now | UTC insertion time. |
| `last_verified_at` | DateTime | NULL, default UTC now, UTC now on update | Last verification or ORM update time. |

**Table 4.2: Data Dictionary: transactions**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Movement record identifier. |
| `tx_hash` | String(255) | NOT NULL, unique, indexed | Unique movement identity. Derived movement IDs may append a suffix to the parent hash. |
| `bridge_id` | Integer | NULL, FK → `bridges.id`, indexed | Matched bridge record when known. |
| `source_chain` | String(50) | NULL | Observed source network or normalized route label. |
| `destination_chain` | String(50) | NULL | Observed destination network or route label. |
| `value` | Float | NULL | Amount in the movement’s own units. Unknown amounts can be NULL. |
| `asset_symbol` | String(50) | NULL, default `"QIE"` | Native symbol, token symbol, or Cosmos denomination. Explicit NULL and unknown legacy units are preserved. |
| `asset_address` | String(255) | NULL | Token contract address or a `cosmos:<denom>` identity for a non-native Cosmos denomination. |
| `sender` | String(255) | NULL | Originating account when decoded. |
| `receiver` | String(255) | NULL | Recipient when decoded. |
| `timestamp` | DateTime | NOT NULL, indexed, default UTC now | Network or observation time used for temporal inference. |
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
| `features_used` | JSON | NULL | Feature values, availability flags, and initial/trigger evidence retained on rescore. |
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
| `message` | String(500) | NOT NULL | Alert message, including original trigger context when available. |
| `is_resolved` | Boolean | NOT NULL, indexed, default `False` | Whether operator action or rescoring closed this alert. |
| `created_at` | DateTime | NOT NULL, indexed, default UTC now | Time the alert opened, used by history filters. |
| `resolved_at` | DateTime | NULL | UTC time the alert was closed. |
| `updated_at` | DateTime | NULL, default UTC now, UTC now on update | Last ORM update time. |

**Table 4.5: Data Dictionary: validators**

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | NOT NULL, PK, indexed | Validator record identifier. |
| `address` | String(255) | NOT NULL, unique, indexed | Unique validator address. |
| `name` | String(255) | NOT NULL | Validator display name. |
| `stake_amount` | Float | NOT NULL, default `0.0` | Recorded stake quantity. |
| `uptime_percentage` | Float | NULL | Measured uptime when known. NULL represents missing telemetry. |
| `is_active` | Boolean | NOT NULL, indexed, default `True` | Registry activity indicator. |
| `joined_at` | DateTime | NOT NULL, indexed, default UTC now | Time the validator record was marked as joined. |
| `created_at` | DateTime | NOT NULL, default UTC now | UTC insertion time. |
| `updated_at` | DateTime | NULL, default UTC now, UTC now on update | Last ORM update time. |

### 4.3 Data Flow Diagram

Data Flow Diagrams (DFDs) illustrate how data moves through the ValiGuard AI system, detailing the processes that transform the data and the stores that hold it. The system is decomposed into two levels of abstraction.

#### 4.3.1 The Level 0 (Context Diagram)

The operator supplies deployment choices and a signed wallet challenge. The QIE interfaces supply observations and execution evidence. The dashboard returns node health and audit records to the operator. Any alert resolution changes the local audit record.

```mermaid
flowchart LR
    Operator["Validator operator or auditor"]
    System(["0. ValiGuard AI"])
    Node["QIE node and network data providers"]
    Wallet["Browser wallet"]
    Operator -->|setup options, queries, review actions| System
    System -->|health, risk feed, alerts and reasons| Operator
    System -->|RPC and data requests| Node
    Node -->|pending movements, blocks, outcomes, status| System
    System -->|challenge message| Wallet
    Wallet -->|signed challenge| System
```

#### 4.3.2 The Level 1

The CLI and live worker run independently. The scorer writes related records within the caller's session. In live mode, Tendermint `block_results` supplies ABCI outcomes or indexed Ethermint execution events where needed. The worker can reconcile delayed EVM outcomes via `eth_getTransactionReceipt` or Tendermint `tx_search`. REST queries read committed state, and Socket.IO announces committed changes.

```mermaid
flowchart TB
    User["Operator"] --> P1(["1.0 Configure or verify node"])
    P1 -->|deployment or sync probe| Q["QIE network interfaces"]
    Q -->|observations and execution results| P2(["2.0 Poll, decode and reconcile"])
    P2 -->|normalized movement| P3(["3.0 Score against asset history"])
    Weights[("Trained detector artifact")] --> P3
    P2 -->|registry observations| DB[("Application database")]
    P3 -->|movement, detection and conditional alert| DB
    P3 -->|committed update| P4(["4.0 Serve dashboard and publish events"])
    DB -->|history and aggregates| P4
    P4 -->|telemetry and explanations| User
    User -->|signed-in operator resolution| P4
    P4 -->|resolution time and flag| DB
```

### 4.4 Class Diagram

The diagram gives selected callable signatures and their owners. The worker passes normalized fields to the module function `score_and_persist_transaction`. The function owns the scoring record updates, and the caller owns the session boundary. The diagram's entity multiplicities follow the schema in Section 4.2.

```mermaid
classDiagram
    class QIESetupManager {
        +resolve_target(target="auto") str
        +validate_system_requirements() tuple
        +start_node(target="auto") bool
        +check_local_sync(wait=False, max_attempts=12, interval=5) dict
    }
    class QIENodeManager {
        +rpc_call(method, params=None, timeout=3) dict
        +evm_rpc_call(method, params=None, timeout=3) Any
        +check_node_health() dict
        +wait_for_sync(max_attempts=60, interval=5) dict
    }
    class IngestionWorker {
        +start(daemon=True)
        +stop(timeout=5.0)
        +poll_once() list
        +process_raw_transaction(raw_tx)
        +recover_unscored_transactions(limit=100) int
    }
    class DatabaseManager {
        +get_session()
    }
    class AnomalyModel {
        +score(transaction) dict
        +hydrate_from_transactions(transactions) int
        +is_loaded() bool
    }
    class FeatureExtractor {
        +extract_features(transaction, historical_transactions=None) ndarray
        +get_feature_names() list
    }
    class BaseAnomalyDetector {
        +load() bool
        +is_loaded() bool
        +predict_raw(features, context=None) dict
    }
    class WalletWatchlist {
        +match_transaction(transaction)
    }
    class SocketManager {
        +emit_transaction(transaction)
        +emit_node_status(status)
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
    Bridge "0..1" -- "0..*" Transaction : identifies
    Transaction "1" -- "0..*" AnomalyDetection : anomalies
    Transaction "1" -- "0..*" Alert : alerts
```

### 4.5 Activity Diagram

The activities follow four operator questions. How is the node prepared? How is an incoming movement scored? When does an alert reach the dashboard? How does the browser gain access to protected data?

#### 4.5.1 Activity Diagram: Automated Validator Node Orchestration

The CLI resolves its target before touching node state. With self-hosted deployment, synchronization is checked against the deployed node's loopback endpoints. A remote target checks the configured service.

```mermaid
flowchart TD
    A["Read CLI options and resolve target"] --> B{"Dry run?"}
    B -->|yes| P["Record preview result"]
    B -->|no| C{"Target"}
    C -->|remote| R["Check configured remote sync"]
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
    H -->|yes| F["Poll local RPC until synced or limit reached"]
    H -->|no| E
    F --> E
    R --> E
```

#### 4.5.2 Activity Diagram: Real-Time Transaction Anomaly Detection

A worker poll can receive several observations of the same movement. Pending and settled records share an identity. Distinct movement suffixes preserve separate movements in one parent transaction. On rescoring, the extractor excludes the current hash from its own prior-value and sender-frequency comparisons.

```mermaid
flowchart TD
    A["Read supported mempool, block or explorer data"] --> B["Decode movements and obtain execution evidence"]
    B --> C["Normalize route, parties, amount and asset"]
    C --> D{"New identity, status change or enrichment?"}
    D -->|no| Skip["Skip duplicate observation"]
    D -->|yes| F["Select asset history and extract six features"]
    F --> G{"Detector returns a score?"}
    G -->|yes| H["Apply traffic sensitivity, amount and watchlist rules"]
    H --> I["Upsert movement and detection, evaluate alert"]
    G -->|no| J["Preserve prior score or store new row as unscored"]
    I --> K["Commit before emitting"]
    J --> K
    J --> R["Retry unscored rows when detector is ready"]
```

#### 4.5.3 Activity Diagram: Alert Generation and Dashboard Visualization

At 40, 60, and 80 the scorer enters the Medium, High, and Critical tiers. A rescore may change the tier or close an alert. A manual resolution records a review decision, leaving the transaction's measured score and execution status intact.

```mermaid
flowchart TD
    A["Current score and alert record"] --> B{"Existing alert?"}
    B -->|resolved| Keep["Keep review closed"]
    B -->|open| C{"Score at least 40?"}
    B -->|none| D{"Score at least 40?"}
    C -->|yes| Up["Update tier and preserve trigger"]
    C -->|no| Auto["Set resolved time and retain last alert tier"]
    D -->|yes| New["Create open anomaly alert"]
    D -->|no| Low["Keep detection only"]
    Up --> Commit["Commit scoring session"]
    Auto --> Commit
    New --> Commit
    Low --> Commit
    Keep --> Commit
    Commit --> Push["Publish transaction and applicable alert events"]
    Push --> UI["Console refreshes feed and history"]
    UI --> Op["Authorized operator resolves open alert"]
    Op --> Done["Commit resolution and emit alert_resolved"]
```

#### 4.5.4 Activity Diagram: Web3 Wallet Authentication

The server stores the precise message issued for the address, including the nonce. The browser signs that message. The server consumes the challenge before signature verification, which makes the challenge single-use even on a failed signature check.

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
    Token --> WS["Connect Socket.IO with token"]
    ID --> View["Use protected REST views and operator controls when allowed"]
```

### 4.6 Sequence Diagrams

Sequence diagrams model the time-ordered interaction between system components, illustrating how objects collaborate to fulfill specific use cases.

#### 4.6.1 Sequence Diagram: Real-Time Anomaly Detection and Alerting

Inference runs synchronously inside the worker's scoring call. The worker runs in a background thread, and the API can also submit observations. Only a successful session commit triggers publication. The resulting alert can appear before settlement if the provider returned a pending movement. Authenticated `POST /api/v1/bridge/anomaly-score` and `POST /api/v1/bridge/validate-cross-chain` use the same scoring path and reject an already-ingested hash with 409. If inference is unavailable, validation persists the observation and returns 503 with `MODEL_UNAVAILABLE`.

```mermaid
sequenceDiagram
    participant W as IngestionWorker
    participant N as QIENodeManager
    participant S as Shared scorer
    participant M as AnomalyModel
    participant D as SQLAlchemy session
    participant E as SocketManager
    participant U as Signed-in console
    W->>N: Poll supported pending and block sources
    N-->>W: Observations and available execution evidence
    W->>W: Decode, normalize and check for new evidence
    W->>S: score_and_persist_transaction with movement fields
    S->>M: score(transaction)
    M-->>S: Score and reason, or model unavailable
    S->>D: Upsert movement and applicable detection and alert
    W->>D: Exit session and commit
    W->>E: Post-commit callback calls emit_transaction
    E-->>U: new_transaction
    opt Valid actionable score
        E-->>U: new_anomaly
    end
    alt Open actionable alert
        E-->>U: new_alert
    else Resolved alert returned
        E-->>U: alert_resolved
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
    O->>S: setup with target and CLI options
    S->>S: resolve_target
    alt Dry run
        S-->>O: Preview result
    else Remote target
        S->>N: check_remote_sync uses configured endpoint
        N->>Q: Read health or wait_for_sync
        N-->>S: Height and sync result
        S-->>O: Remote verification report
    else Self-hosted target
        S->>H: Prepare native node, Docker files, or WSL runtime
        opt Start requested
            S->>H: start_node for selected target
            opt Wait requested
                S->>N: check_local_sync builds loopback manager
                N->>Q: Probe local status until synced or attempt limit
                N-->>S: Height and sync result
            end
        end
        S-->>O: Deployment result
    end
```

#### 4.6.3 Sequence Diagram: Web3 Wallet Authentication

An injected wallet signs the server-issued EIP-191 message. Verification uses the server's copy of that message. On a protected HTTP 401, the client can share a single reauthentication attempt across concurrent requests and retry once when wallet context is available.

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
        S-->>U: Join dashboard room
    else Expired nonce or invalid signature
        A-->>U: HTTP 401
    end
```

### 4.7 Collaboration Diagrams

Collaboration diagrams (also known as Communication diagrams in UML 2.x) emphasize the structural organization of objects that send and receive messages, rather than the chronological order of the messages. They are ideal for visualizing the architectural dependencies and data pathways within ValiGuard AI.

#### 4.7.1 Collaboration Diagram: System Component Interaction

The CLI uses the node manager for sync verification. Live ingestion uses the same network interface abstraction and a separate database session per operation. The dashboard obtains initial history from Flask, then refreshes it from events and periodic reads.

```mermaid
flowchart LR
    Setup["QIESetupManager"] -->|1. check target sync| Node["QIENodeManager"]
    Worker["IngestionWorker"] -->|2. fetch observations| Node
    Worker -->|3. normalize and submit| Score["Shared scoring function"]
    Score -->|4. evaluate| ML["AnomalyModel"]
    Score -->|5. write within caller session| DB[("Application tables")]
    Worker -->|6. committed callback| Events["SocketManager"]
    Events -->|7. dashboard room| UI["Validator console"]
    UI -->|8. history and analytics requests| API["Flask REST"]
    API -->|9. query or resolve| DB
    API -->|10. committed resolution| Events
```

#### 4.7.2 Collaboration Diagram: AI Intelligence Core Object Collaboration

The scorer supplies a transaction-like object with amount, parties, time, hash, and asset identity. The model selects a feature extractor by asset address or native symbol. Its six inputs are `value_normalized`, `frequency_deviation`, `hour_sin`, `hour_cos`, `day_sin`, and `day_cos`. The frequency feature compares a sender's recent five-minute activity with its earlier cadence. Prior history excludes future observations and the movement being rescored.

The model scales base risk by a bounded traffic factor of 0.90–1.15 and checks available volume and wallet evidence. A qualifying high-magnitude outlier has a minimum score of 80 and a watchlist match a minimum of 85. An unknown value remains distinguishable from an explicit zero throughout scoring and persistence.

```mermaid
flowchart TD
    S["score_and_persist_transaction"] -->|1. score movement| M["AnomalyModel"]
    M -->|2. match sender and receiver| W["WalletWatchlist"]
    M -->|3. read prior history and extract six features| F["FeatureExtractor for this asset"]
    M -->|4. predict_raw with features and context| D["IsolationForestDetector"]
    D -->|5. prediction and decision score| M
    M -->|6. bounded score, confidence, reason and version| S
    S -->|7. update movement and detection on success| DB[("SQLAlchemy session")]
    S -->|8. apply threshold and preserve original trigger| Alert["Alert"]
    Alert --> DB
```

### 4.8 State Transition Diagrams

State Transition Diagrams model the dynamic behavior of entities within the system, illustrating the distinct states an object can occupy and the triggers that cause transitions between those states.

#### 4.8.1 The Transaction Lifecycle

Execution status and local alert review can change independently. The worker can first observe a settled transaction. Missing execution evidence for an EVM or decoded IBC movement leaves it pending until reconciliation. An observed failure survives later inclusion-only data. A new transaction with unavailable inference can stay unscored in any execution state. Manual closure affects the alert. A later score below 40 also clears the transaction flag.

```mermaid
stateDiagram-v2
    state "Execution status" as Exec {
        [*] --> PENDING : Pending observation or awaiting outcome
        [*] --> CONFIRMED : First observation confirmed
        [*] --> FAILED : First observation shows failure
        PENDING --> PENDING : Receipt or required result still unavailable
        PENDING --> CONFIRMED : Success or supported confirmation evidence
        PENDING --> FAILED : Receipt or execution result shows failure
        CONFIRMED --> FAILED : Later execution evidence shows failure
    }
    state "Automatic alert and review" as Review {
        [*] --> NoAlert
        NoAlert --> NoAlert : Unscored or score below 40
        NoAlert --> Open : Score reaches 40
        Open --> Open : Rescore remains actionable
        Open --> Resolved : Operator resolves or score falls below 40
        Resolved --> Resolved : Later automatic rescore
    }
```

#### 4.8.2 The Validator Node Lifecycle

For self-hosted targets, startup and synchronization are different milestones. Tendermint reports height and `catching_up`. The EVM path reads `eth_blockNumber` and `eth_syncing`. Height alone leaves synchronization unknown. A remote verification starts directly at the endpoint check. On-chain registration and active validator-set membership require separate evidence.

```mermaid
stateDiagram-v2
    [*] --> Preparing : Self-hosted setup
    Preparing --> Ready : Target prerequisites and configuration ready
    Preparing --> SetupFailed : Validation or setup fails
    Ready --> Checking : Start node and request sync check
    [*] --> Checking : Verify existing remote endpoint
    Checking --> Syncing : Node reports catching up
    Checking --> Synced : Node health confirms sync
    Checking --> Unknown : Sync evidence unavailable
    Syncing --> Checking : Next health probe
    Unknown --> Checking : Retry health probe
    Synced --> Checking : Refresh health
    Checking --> Incomplete : Bounded wait ends without verified sync
    Ready --> [*] : Start disabled
    SetupFailed --> [*]
    Incomplete --> [*]
```

### 4.9 Component Diagram

The web process combines Flask routes, the background worker, the detector, SQLAlchemy, and Socket.IO. The CLI can run separately. The browser obtains identity through wallet authentication, reads history and analytics through the API, and uses Socket.IO with WebSocket or polling transport for updates. In live mode it also refreshes status and protected data every five seconds. `GET /api/v1/analytics/daily-stats` supplies traffic and tier counts, `/api/v1/analytics/validator-stats` supplies validator statistics, `/api/v1/analytics/open-anomalies` counts distinct currently flagged transactions with unresolved actionable anomaly alerts created in the last 24 hours, and `/api/v1/analytics/model-accuracy` reads saved evaluation metrics.

```mermaid
flowchart TB
    Browser["Next.js / React console"] -->|EIP-191 signature| Auth["Flask auth routes and NonceStore"]
    Browser -->|JWT and JSON| API["Status, bridge, alerts and analytics routes"]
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
    Events -->|events| Browser
```

### 4.10 Deployment Diagram

In development, `start_project.py` launches Flask on port 5000 and the active Next.js server on 3001. The browser uses same-origin paths. Next.js rewrites `/api/*`, `/health`, and `/socket.io/` to the backend. The Nginx development configuration listens on port 80. The production configuration redirects port 80 to TLS on 443 and routes the UI, API, and Socket.IO to their respective services.

The QIE runtime can be local Linux, Docker, WSL, or an existing remote service. The local node defaults include P2P 26656, Tendermint RPC 26657, EVM RPC 8545, Cosmos REST 1317, and gRPC 9090. RPC URLs are configurable. PostgreSQL is selected through `DATABASE_URL`. The SQLite fallback uses a local file.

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
        Worker["In-process ingestion and inference"]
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
    Worker --> DB
    Worker -->|Tendermint 26657 or EVM 8545 by default| Q
    Worker -->|supplemental telemetry| Extra
    Flask -->|node status| Q
    CLI -->|deploy locally or check remote sync| Q
```


## Chapter 5: Testing

### 5.1 Test Case Specifications

The test run on 11 December 2026 exercised the current implementation locally. **90 selected backend cases and all 6 console unit tests passed.** The console also built from its lockfile and passed browser checks at desktop and mobile viewport sizes. The backend run used isolated databases and disabled the live ingestion worker. The saved model evaluation in Section 5.4 is a separate experiment with its own dataset and date.

**Table 5.1. Test cases, inputs and observable outcomes**

| ID | Requirement or use case | Input and setup | Expected observation | Evidence |
|---|---|---|---|---|
| TC-01 | UC-01, NFR-11 | Request a nonce for a test wallet, sign the exact message, verify, then attempt reuse. | The first exchange returns a bearer token. Reusing the consumed nonce fails. | Wallet authentication suite |
| TC-02 | UC-02, FR-01–03 | Give a self-hosted target a reachable public gateway while its local RPC is unavailable. | Verification checks the local node. A public response cannot establish local sync. | Self-hosted setup and node-status tests |
| TC-03 | UC-03, FR-04–06 | Observe a pending movement, then supply its confirmed form with the same identity. | One movement is retained. Receipt or block-result evidence determines the execution state. | Mempool and rescoring tests |
| TC-04 | UC-03/04, FR-07–11 | Return controlled scores on either side of the first alert threshold through the scoring route and the worker. | Both paths persist the same tier, transaction flag and qualifying alert count. | Threshold suite and Table 5.3 |
| TC-05 | UC-04, NFR-08 | Score a new movement, then separately inject a database commit failure. | The successful write produces the expected feed events. A failed commit publishes none of those events. | Socket.IO integration suite |
| TC-06 | UC-05, FR-15 | Seed alert history, authenticate, combine filters and request a second page. | Rows satisfy the filters. Paging is stable when the underlying data is fixed. | Alert-history and dashboard suites |
| TC-07 | UC-04/05, NFR-11 | Resolve fixtures with authorized and unauthorized identities. | Only an authorized operator can resolve single or bulk selections. | Operator allowlist regression |
| TC-08 | Responsive console | Collapse the desktop sidebar, navigate by icon, switch theme and reload. Repeat theme and navigation actions in a mobile drawer. | Both desktop preferences survive reload. Mobile navigation dismisses the drawer and retains the selected theme. | Production-build browser checks in Section 5.6 |

### 5.2 Black Box Test Cases

The observable outputs are the HTTP result, the persisted row retrieved afterward, or the event received by a connected client. A successful HTTP response alone cannot establish that the corresponding wallet, transaction and alert refer to the same operation. The cases therefore pair an action with an independent observation where possible. This follows the test-oracle distinction discussed in [8].

#### 5.2.1 Equivalence Partitions (EP)

**Table 5.2. Representative input partitions**

| Interface | Representative classes | Expected distinction |
|---|---|---|
| Wallet verification | Valid signed challenge, absent fields, expired or consumed challenge, mismatched signature | A valid signature for the issued challenge establishes the session. Missing required fields produce HTTP 400. Invalid or expired authentication produces HTTP 401. |
| Node status | Reachable and caught up, reachable and catching up, endpoint lacks sync evidence, endpoint unavailable | Report reachability, height and sync evidence independently. An unknown sync state cannot establish readiness. |
| Ingestion | Empty supported mempool, decodable movement, opaque observation, repeated observation | An empty response creates zero rows. Preserve recoverable identities and unknown fields. Repeated observations reconcile by identity. |
| Scoring | First successful inference, first inference unavailable, unavailable rescore after a success | Store a detection for a successful score. Keep a newly unscored value null. Preserve an earlier valid result when a later evaluation fails. |
| Alert history | Canonical severity, unsupported severity, valid boolean resolution filter, invalid resolution value | Valid filters narrow the result set. Unsupported severity or a resolution value outside `true` and `false` produces HTTP 400. |

#### 5.2.2 Boundary Value Analysis

**Table 5.3. Values at risk-tier and paging boundaries**

| Input | Values exercised | Observed outcomes, in input order |
|---|---|---|
| Canonical score on the 0–100 scale | 0, 39.9, 40, 59.9, 60, 79.9, 80, 100 | Low, Low, Medium, Medium, High, High, Critical, Critical |
| Authenticated `GET /api/v1/alerts` with `limit` | 0, 1, 100, 101 | HTTP 400, 200, 200, 400 |
| Same endpoint with `offset` | −1, 0 | HTTP 400, 200 |

The paging probe used a disposable session and an empty database. It verifies accepted parameter bounds independently of the seeded-history tests for row ordering and page completeness. The default page size is 50. A date-only `to` filter includes the full day. Include an alert late on the final day and one just after midnight in a date-range regression fixture.

#### 5.2.3 Decision Table Testing

**Table 5.4. Scoring and alert decisions for one movement**

| Prior alert | Current inference | Transaction and detection | Alert outcome |
|---|---|---|---|
| None | First score unavailable | Store the observation with a null score and no detection | No alert |
| None | Successful, below 40 | Persist the Low detection and clear the risk flag | No alert |
| None | Successful, at least 40 | Persist detection and set the risk flag | Create one alert at the triggering tier |
| Open | Successful, at least 40 | Update the current risk assessment | Update the open alert and preserve its original trigger evidence |
| Open | Successful, below 40 | Update score and detection with the new assessment | Auto-resolve while retaining the last alerting tier and original trigger |
| Resolved | A later qualifying automatic score | The movement can again have a qualifying score | The existing alert stays resolved |
| Earlier valid assessment | Rescore unavailable | Keep the last valid score and evidence | Inference failure alone supplies no new resolution decision |

Transaction risk and incident resolution answer different operator questions. To see why an incident opened, inspect the recorded trigger as well as its latest assessment.

#### 5.2.4 State transition Testing

**Table 5.5. State transitions and their evidence**

| Entity and starting state | Event | Expected state or invariant |
|---|---|---|
| Movement pending | Successful execution evidence arrives | Same movement becomes confirmed |
| Movement pending | Execution failure is established | Same movement becomes failed |
| EVM movement included, receipt unavailable | Receipt check gives no decisive result | A movement may stay pending until reconciliation |
| Movement unscored | Detector service recovers and re-evaluation succeeds | A score and detection appear against the original movement |
| Alert open | Authorized operator resolves it | Resolution is persisted and `alert_resolved` follows the commit |
| Alert resolved | Confirmation or repeated scoring arrives | No duplicate or reopened alert |
| Node reachable, sync unknown | Endpoint supplies catching-up status | UI can distinguish syncing from synced |

Replay a movement with its original identity and compare row counts before and after. This relationship between test executions checks idempotence even when the precise model score varies with history [9].

#### 5.2.5 Use Case Testing

1. **UC-01, authenticate a wallet.** Request a nonce, sign the message, verify the signature, then call `GET /api/v1/auth/me`. Compare the normalized address and operator flag with the test identity.
2. **UC-02, set up a node.** Preview a selected target with `--dry-run`. For a deployed self-hosted node, require local height and sync evidence. Remote endpoint verification and chain-confirmed validator registration are separate observations.
3. **UC-03, ingest and analyze.** Submit pending and included observations of the same movement to the worker fixture. Check identity, execution status, asset units and detection count after reconciliation.
4. **UC-04, visualize an alert.** Connect an authenticated Socket.IO test client. A new qualifying movement emits `new_transaction`, `new_anomaly` and `new_alert` after persistence. A Low observation emits the transaction update without a new alert.
5. **UC-05, review history.** Combine severity, resolution state, date range and a partial transaction hash. Resolve an open fixture as an operator, refresh the same query, and verify that the row is discoverable under the resolved filter.

### 5.3 White Box Test Cases

Source-level tests exercise the shared severity policy through the API and worker, the detector registry through a substitute implementation, and the transaction boundary through an injected commit failure. The substitute detector makes threshold outcomes reproducible. The latency case loads the shipped Isolation Forest separately.

#### 5.3.1 Cyclometric complexity

Cyclomatic complexity measures the independent paths through a routine's control-flow graph [7]. In `backend/core/severity.py`, `severity_from_score` tests three descending thresholds. Each predicate either returns its tier immediately or falls through to the next decision. Three decisions plus one entry path give **M = 4**. Scores of 85, 65, 45 and 20 exercise the four return paths. Table 5.3 also exercises equality, where changing a comparison from inclusive to exclusive would change the tier.

### 5.4 Performance testing

**Table 5.6. Saved model evidence and measured scope**

| Measure | Result | Population or timing boundary |
|---|---:|---|
| Training set | 24,000 | Chronologically earlier samples used for training |
| Evaluation set | 6,000 normal + 1,500 anomalies | Held-out normal observations plus QIE-calibrated synthetic anomalies |
| Confusion counts | TP 1,500, TN 5,929, FP 71, FN 0 | Positive class is an anomaly in this evaluation |
| Accuracy / precision / recall / F1-score | 99.05% / 95.48% / 100.00% / 97.69% | Stored metrics for model version `20261202_124314` |
| False-positive rate | 1.18% | 71 of 6,000 normal examples classified as anomalous |
| False-negative rate | 0.00% | 0 of 1,500 synthetic anomalies classified as normal |
| Mean inference time | 13.165 ms | Training script times prediction and decision function on up to 100 individual held-out feature vectors |

For model `20261202_124314`, `evaluate_model` in `backend/ml/train_model.py` compares the Isolation Forest predictions with the evaluation labels before ValiGuard applies the risk adjustments in Chapter 6. The positive class is an anomaly, which the forest predicts as $-1$. It predicts $+1$ for a normal observation.

**Table 5.6a. Isolation Forest confusion matrix for the 7,500 evaluation examples**

| Actual class | Predicted anomaly (−1) | Predicted normal (+1) | Total |
|---|---:|---:|---:|
| QIE-calibrated synthetic anomaly | 1,500 (TP) | 0 (FN) | 1,500 |
| Held-out normal observation | 71 (FP) | 5,929 (TN) | 6,000 |
| **Total** | **1,571** | **5,929** | **7,500** |

The diagonal cells account for all 7,429 correct classifications. The other two cells show the two ways the model can make an error.

- **True positives (TP)** are the 1,500 synthetic anomalies the model correctly flagged.
- **True negatives (TN)** are the 5,929 normal observations the model correctly classified as normal.
- **False positives (FP)** are the 71 normal observations the model incorrectly flagged as anomalies.
- **False negatives (FN)** are anomalies the model classified as normal. It missed none of the 1,500 synthetic anomalies in this evaluation.

Equations (5.1)–(5.6) use the counts recorded in `backend/ml/models/metrics_20261202_124314.json` and round only the final percentages to two decimal places.

Accuracy measures the proportion of correct classifications across all 7,500 examples.

$$
\begin{aligned}
\mathrm{Accuracy}
&= \frac{\mathrm{TP}+\mathrm{TN}}
         {\mathrm{TP}+\mathrm{TN}+\mathrm{FP}+\mathrm{FN}}\\
&= \frac{1{,}500+5{,}929}{1{,}500+5{,}929+71+0}
 = \frac{7{,}429}{7{,}500}
 \approx 99.05\%.
\end{aligned}
\tag{5.1}
$$

Precision ($P$) measures how many of the 1,571 examples the model flagged were labelled as anomalies.

$$
P = \frac{\mathrm{TP}}{\mathrm{TP}+\mathrm{FP}}
  = \frac{1{,}500}{1{,}500+71}
  = \frac{1{,}500}{1{,}571}
  \approx 95.48\%.
\tag{5.2}
$$

Recall ($R$) measures the proportion of the 1,500 QIE-calibrated synthetic anomalies that the model detected.

$$
R = \frac{\mathrm{TP}}{\mathrm{TP}+\mathrm{FN}}
  = \frac{1{,}500}{1{,}500+0}
  = 100.00\%.
\tag{5.3}
$$

The F1-score is the harmonic mean of precision and recall. Using the exact fractions preserves the precision of the calculation in `evaluate_model`.

$$
\begin{aligned}
F_1 &= \frac{2PR}{P+R}
     = \frac{2\,\mathrm{TP}}{2\,\mathrm{TP}+\mathrm{FP}+\mathrm{FN}}\\
    &= \frac{2\times1{,}500}{2\times1{,}500+71+0}
     = \frac{3{,}000}{3{,}071}
     \approx 97.69\%.
\end{aligned}
\tag{5.4}
$$

The false positive rate (FPR) measures the share of normal examples that the model flagged. Its denominator includes all 6,000 normal examples.

$$
\mathrm{FPR} = \frac{\mathrm{FP}}{\mathrm{FP}+\mathrm{TN}}
             = \frac{71}{71+5{,}929}
             = \frac{71}{6{,}000}
             \approx 1.18\%.
\tag{5.5}
$$

The false negative rate (FNR) measures the share of labelled anomalies the model missed. It is the complement of recall.

$$
\mathrm{FNR} = \frac{\mathrm{FN}}{\mathrm{FN}+\mathrm{TP}}
             = \frac{0}{0+1{,}500}
             = 1-R
             = 0.00\%.
\tag{5.6}
$$

All 71 errors in this evaluation were false positives. The 100% recall and 0% false negative rate describe the synthetic anomalies in this test set. Estimating the missed detection rate for live QIE traffic requires independently labelled incidents.

The selected backend suite also timed one transaction through the production model wrapper and passed both its elapsed-time and reported-inference assertions of less than 100 ms. The proposal also sets a sub-100 ms real-time feed objective. Measuring that path requires a timestamp at commit and a corresponding browser receipt or render timestamp for the same movement. Record the measurement boundary, clock synchronization, sample size and p50/p95/p99. A one-transaction assertion and a saved inference mean do not establish feed latency under load.

### 5.5 Stress Testing

A bounded, in-process check called the real sliding-window limiter 128 times using eight threads and one disposable client key. With the limit set to 32, exactly **32 calls were admitted and 96 rejected**. This exercises the lock and shared counter in one process. It supplies no measurement of network throughput, database capacity or multi-worker coordination.

For the congestion objective, replay a representative mix of unique and repeated movement observations into an isolated deployment. Increase the offered rate in steps, hold each rate long enough to observe backlog, then remove the load and measure recovery. Record offered and committed movements per second, queue age, duplicate alert count, feed delay percentiles, database errors and time to drain. Preserve the workload and deployment configuration with the result. Sustained production-like capacity remains an open measurement.

### 5.6 System Testing

The backend scenarios span the Flask test client, SQLAlchemy persistence, scoring service and Socket.IO test client. Assertions cover rollback without broadcast, node-status fallback, empty mempools, recovery from unscored observations, and repeat confirmation without duplicate incidents. These fixtures exercise application boundaries with controlled RPC responses. Live QIE provider availability, local node provisioning and production proxy behavior require separate deployment evidence.

In Chromium, the built demo console passed two workflows. At **1280 × 800**, collapsing the sidebar produced a 64-pixel rail. The Transactions icon opened the correct view, the theme icon changed the theme, and both preferences survived a reload. The expand button restored the full sidebar. At **390 × 844** with touch emulation, the menu opened the drawer, the theme switch worked, selecting Alerts closed the drawer, and the theme survived reload. Escape dismissed a reopened drawer. This was mobile viewport emulation.

### 5.7 Regression Testing

#### 5.7.1 Selecting Regression Tests

Select cases by the observable contracts a change can affect [10]. Run cases with broad downstream consequences early [11]. A scoring-policy change reaches the HTTP and ingestion paths, alert history and live updates. A layout change reaches keyboard navigation, small-screen dismissal and persisted browser preferences.

**Table 5.7. Change-to-test mapping**

| Changed area | Run first | Add when the change crosses a boundary |
|---|---|---|
| Nonce, token or operator role | Auth suite, single and bulk operator checks | Socket authentication and console expired-session retry |
| Threshold, feature extraction or detector | Thresholds, failed-rescore recovery, model latency test | Original trigger evidence, commit failure and dashboard counts |
| RPC normalization or worker | Mempool and node-status suites | Matched execution results, replay and asset-unit regressions |
| Alert filtering or schema | Seeded history, invalid input, pagination, migration round trip | Existing data backfill, sort ties and resolution races |
| Sidebar, theme or session UI | Production console build and desktop/mobile workflows | Reload, icon-only navigation, cross-page theme and wallet retry tests |

#### 5.7.2 Regression Testing Steps

1. Record the revision, model version, runtime and database engine. Use disposable data and disable live ingestion for repeatable fixtures.
2. Run the tests for the changed area first, then its callers and consumers from Table 5.7.
3. For score or ingestion changes, compare transaction, detection and alert counts before and after replay. Check event payloads only after successful persistence.
4. For UI changes, build from the lockfile and exercise both viewport workflows in Section 5.6. Check the accessible name of each icon-only control.
5. Record observed counts, failures and unresolved deployment checks separately. Rerun the same failing case after a fix before comparing the broader result.

## Chapter 6: Tools and Techniques

**Table 6.1. Tools used at each processing boundary**

| Boundary | Implementation | Technique and operational consequence |
|---|---|---|
| Node setup and chain observation | Python setup CLI, QIE node manager, Tendermint RPC and EVM JSON-RPC | Probe the interface required for the observation. A responding public endpoint, a synced local node and a registered validator provide different evidence [1–3]. |
| Ingestion and identity | Background worker, normalized movements, receipt reconciliation | Preserve asset identity and execution status across pending and included observations. Repeated delivery must converge on the same movement. |
| Storage and schema | SQLAlchemy sessions, Alembic, PostgreSQL and SQLite | Commit a transaction and its dependent evidence before publishing a feed update. SQLite supports a local run. PostgreSQL is the primary deployment database in the proposal. |
| Feature extraction | Normalized value, sender frequency deviation, cyclic UTC hour and weekday | Produce six ordered inputs. Preserve the identity and history behind an amount before judging whether it is unusual. |
| Risk scoring | scikit-learn Isolation Forest, joblib artifact, detector registry | Isolation-based scoring identifies observations that separate readily from training data [4, 5]. The application turns the assessment into an operator-facing risk score, tier and reason. |
| API, identity and feed | Flask, Pydantic, EIP-191 message verification, HS256 JWT, Flask-SocketIO | Validate input at the API boundary, derive identity from the verified wallet and authorize operator actions on the server. Socket.IO carries committed updates. |
| Console | Next.js 16, React 19, ethers v6, Chart.js, Socket.IO Client | REST history supplies a recoverable record. Live events refresh the view. Accessible names identify navigation and theme controls when the sidebar shows icons. |
| Verification | pytest, Flask and Socket.IO test clients, Node test runner, Chromium | Controlled scores and RPC responses make boundary decisions repeatable. A separate shipped-model check and browser workflows cover behavior beyond the fixtures. |

The six model inputs are `value_normalized`, `frequency_deviation`, `hour_sin`, `hour_cos`, `day_sin` and `day_cos`. The sine/cosine pairs represent the periodic structure of time. A feature vector, the model version and the triggering reason answer different audit questions. Retaining the latter two helps operators interpret a change after confirmation or model replacement.

For a movement at UTC time $t$, `AnomalyModel` selects a `FeatureExtractor` by lowercased asset address or, for a native asset, by symbol. The activity buffer and the positive-amount buffer each hold up to 1,000 entries by default. The 24-hour limit applies to activity counts. The amount baseline draws on all eligible values in its buffer. The extractor computes the features before updating the history. When comparing amounts and sender activity, it excludes later observations and any entry with the current movement's hash.

Let $v$ be the observed amount in asset units. The history $V$ contains $n$ eligible positive amounts, including repeated values. The saved model uses their 95th percentile $q$ as the reference amount. With fewer than ten values, `_extract_value_feature` uses a logarithm to limit the influence of large transfers. Once the baseline is available, a transfer at twice the reference amount brings `value_normalized` ($x_v$) to its ceiling.

$$
x_v =
\begin{cases}
0 & \text{if the amount is unknown or } v \le 0,\\
\min\!\left(1,\dfrac{\ln(1+v)}{20}\right) & v>0,\ n<10,\\
\min\!\left(2,\dfrac{v}{q}\right) & v>0,\ n\ge 10,\ q>0,\\
0 & v>0,\ n\ge 10,\ q\le 0.
\end{cases}
\tag{6.1}
$$

The operator's explanation can still show the size of a spike beyond this ceiling. For a positive amount, `compute_value_spike_ratio` divides $v$ by the median of $V$ when $1\le n<10$ and by $q$ when $n\ge10$, rounding the ratio to two decimals. It returns 1 when a positive transfer lacks a usable baseline and 0 for an unknown or nonpositive amount. The reason generator uses the larger of this ratio and $x_v$ when describing a spike.

The sender feature compares the last five minutes with the sender's earlier activity. Let $H$ be the number of entries in the asset's activity buffer before filtering. Let $E$ contain the eligible entries with known senders from $t-24\text{ h}$ through $t$, inclusive. For the current sender, let $b$ count the entries in $E$ from $t-5\text{ min}$ through $t$, inclusive, and let $a$ count the earlier ones. Let $L$ be the minutes from the earliest entry in $E$ across all senders to the start of that five-minute interval. The expected count $e$ per five minutes has a minimum of one.

$$
e =
\begin{cases}
\max\!\left(1,\dfrac{5a}{L}\right) & a>0,\ L\ge5,\\
1 & \text{otherwise}.
\end{cases}
\tag{6.2}
$$

Define $\operatorname{clip}(z,l,u)=\min(u,\max(l,z))$ for lower and upper bounds $l$ and $u$. The current movement adds one to the recent count. If the sender is missing or `unknown`, the buffer has fewer than five entries ($H<5$), or $E$ is empty, the extractor returns $x_f=0$. Otherwise it computes `frequency_deviation` ($x_f$) from the sender counts.

$$
x_f =
\begin{cases}
-1 & a+b=0,\\
\operatorname{clip}\!\left(\dfrac{b+1}{e}-1,-1,10\right) & a+b>0.
\end{cases}
\tag{6.3}
$$

Thus $x_f=1$ means twice the expected activity. The value $-1$ identifies a sender absent from an otherwise usable window.

The four time features place 23:59 close to midnight and Sunday close to Monday. Let $h$ and $m$ be the UTC hour and minute, and let $w$ run from 0 for Monday to 6 for Sunday. `_extract_temporal_features` omits seconds. Equation (6.4) gives the angles and the input vector $\mathbf{x}$ in model order.

$$
\begin{gathered}
\theta_h = 2\pi\,\frac{h+m/60}{24}, \qquad
\theta_w = 2\pi\,\frac{w}{7},\\
\mathbf{x} = \bigl(x_v,x_f,\sin\theta_h,\cos\theta_h,
                    \sin\theta_w,\cos\theta_w\bigr).
\end{gathered}
\tag{6.4}
$$

Isolation Forest measures how many splits it takes to isolate $\mathbf{x}$ [5]. In tree $j$, let $d_j$ be the number of edges from the root to the reached leaf and $k_j$ the number of training samples in that leaf. If several samples share the leaf, the forest estimates the remaining splits with $c(k_j)$. For a sample count $k$ and Euler's constant $\gamma\approx0.577216$, the implementation uses the path-length correction in Equation (6.5). [scikit-learn 1.3.2 source](https://github.com/scikit-learn/scikit-learn/blob/1.3.2/sklearn/ensemble/_iforest.py#L481-L564)

$$
c(k)=
\begin{cases}
0 & k\le1,\\
1 & k=2,\\
2\bigl(\ln(k-1)+\gamma\bigr)-\dfrac{2(k-1)}{k} & k>2.
\end{cases}
\tag{6.5}
$$

Let $T$ be the number of trees and $\psi$ the number of training samples drawn per tree. The fitted model `20261202_124314` uses $T=200$ and $\psi=512$. Averaging the corrected path lengths gives $\bar h$. Shorter paths produce a larger isolation score $s$.

$$
\begin{gathered}
h_j(\mathbf{x})=d_j+c(k_j),\qquad
\bar h(\mathbf{x})=\frac{1}{T}\sum_{j=1}^{T}h_j(\mathbf{x}),\\[4pt]
s(\mathbf{x})=2^{-\bar h(\mathbf{x})/c(\psi)}.
\end{gathered}
\tag{6.6}
$$

Scikit-learn returns $-s$ from `score_samples`. Its `decision_function` subtracts the fitted offset $o$ to obtain the signed decision score $D$. With `contamination` set to 0.005, the offset is the quantile at probability 0.005 of the training scores, giving $o\approx-0.646172$. `IsolationForestDetector.predict_raw` assigns the raw label $y$ at the zero boundary. [Isolation Forest decision function](https://scikit-learn.org/1.3/modules/generated/sklearn.ensemble.IsolationForest.html#sklearn.ensemble.IsolationForest.decision_function)

$$
D=-s(\mathbf{x})-o,\qquad
y=
\begin{cases}
-1 & D<0 \quad\text{(outlier)},\\
+1 & D\ge0 \quad\text{(inlier)}.
\end{cases}
\tag{6.7}
$$

For the default detector, `AnomalyModel._convert_to_risk_score` maps $D$ to an integer base risk $B$. Write $\rho(z)$ for Python's nearest-integer rounding, with exact ties going to the even integer, and $\rho_3(z)$ for rounding to three decimal places. A decision of zero gives 35. A decision just below zero gives 40 before traffic adjustment.

$$
B =
\begin{cases}
\rho\!\left(35\left[1-\min\!\left(1,\dfrac{D}{0.25}\right)\right]\right) & D\ge0,\\
\rho\!\left(40+60\min\!\left(1,\dfrac{|D|}{0.35}\right)\right) & D<0.
\end{cases}
\tag{6.8}
$$

Traffic sensitivity measures activity across all senders for the same asset. Before the history update, `compute_traffic_rate_ratio` counts $N$ buffered entries in the last 24 hours and $K$ in the last five minutes, including both endpoints. These counts include unknown senders and any earlier copy of the current hash. Let $\Delta$ be the minutes since the earliest of the $N$ entries. When $H\ge10$ and $N\ge5$, the scorer bounds the span $S$ between one hour and one day and estimates the expected count $u$ per five-minute interval.

$$
S=\operatorname{clip}(\Delta,60,1440),\qquad
u=\max\!\left(1,\frac{N}{S/5}\right).
\tag{6.9}
$$

The ratio $r$ includes one additional movement for the current observation. Sparse history gives a neutral ratio. The multiplier $\alpha$ reduces sensitivity during quiet periods and raises it when the recent rate reaches 1.5 times the baseline.

$$
\begin{gathered}
r=
\begin{cases}
1 & H<10 \text{ or } N<5,\\
\rho_3\!\left(\dfrac{K+1}{u}\right) & \text{otherwise},
\end{cases}\\[6pt]
\alpha=
\begin{cases}
\rho_3(0.90+0.20r) & 0\le r<0.5,\\
1 & 0.5\le r<1.5,\\
\rho_3\!\left(\min(1.15,1+0.05(r-1))\right) & r\ge1.5.
\end{cases}
\end{gathered}
\tag{6.10}
$$

The scorer rounds the product $B\alpha$ and limits it to 0–100 to obtain $R_0$. It then caps an inlier at 39 to obtain $R_1$ before applying the amount and wallet rules. This keeps a traffic increase alone from moving an inlier into the Medium tier.

$$
R_0=\operatorname{clip}\bigl(\rho(B\alpha),0,100\bigr),\qquad
R_1=
\begin{cases}
\min(R_0,39) & y=+1,\\
R_0 & y=-1.
\end{cases}
\tag{6.11}
$$

Let $W=1$ if `WalletWatchlist` matches either the sender or the receiver, and $W=0$ otherwise. Let $M$ be the maximum of $V$, or zero when $V$ is empty. For a known amount, the large-transfer indicator $A$ equals 1 when the following condition holds and 0 otherwise. An unknown amount gives $A=0$.

$$
v\ge100 \quad\land\quad
\bigl[x_v\ge2 \ \lor\ (n\ge5 \ \land\ M\ge1 \ \land\ v\ge10M)\bigr].
\tag{6.12}
$$

When the amount is known and nonpositive and neither wallet matches, the scorer caps the risk at 25 and resets the prediction to normal. An unknown amount bypasses this cap. The resulting score $R_2$ is subject to a minimum of 80 for a qualifying large transfer and 85 for a wallet match. This gives the final risk $R$.

$$
\begin{gathered}
R_2 =
\begin{cases}
\min(R_1,25) & v\text{ known},\ v\le0,\ W=0,\\
R_1 & \text{otherwise},
\end{cases}\\[4pt]
R=\max(R_2,80A,85W).
\end{gathered}
\tag{6.13}
$$

The shared `severity_from_score` function assigns Low for 0–39, Medium for 40–59, High for 60–79 and Critical for 80–100. A final score of at least 40 qualifies for an alert. An outlier can remain labelled `anomaly` even when quiet traffic lowers its score below 40.

`AnomalyModel._calculate_confidence` uses the distance of $D$ from zero to calculate confidence. The scorer reports a confidence $C$ of at least 50, rising to at least 90 for a watchlist match. The floor symbol denotes integer truncation of a nonnegative value.

$$
C=\max\!\left(50,90W,\left\lfloor\min\!\left(100,\frac{|D|}{0.30}\,100\right)\right\rfloor\right).
\tag{6.14}
$$

For example, consider an asset history containing only twelve transfers of 50 QIE from one sender, five minutes apart from 11:00 through 11:55 UTC on Monday. At noon the sender transfers 125 QIE. Neither wallet is on the watchlist. The 95th percentile is 50 QIE, so the amount feature saturates at 2 while the explanation reports a $2.5\times$ spike.

The 11:55 transfer falls inside the recent window ($b=K=1$). The earlier window contains $a=11$ transfers over $L=55$ minutes, giving $e=1$ and $x_f=(1+1)/1-1=1$. Across the asset, $N=12$ and $S=60$ minutes, so $u=1$. Applying the saved model and scoring rules to $\mathbf{x}\approx(2,1,0,-1,0,1)$ yields Equation (6.15).

$$
\begin{gathered}
\bar h \approx 5.721117,\quad s \approx 0.711097,\quad D \approx -0.064925,\\
B=51,\quad r=2,\quad \alpha=1.05,\\
R_1=\rho(51\times1.05)=54,\quad A=1,\quad R=80.
\end{gathered}
\tag{6.15}
$$

The traffic adjustment produces 54 (Medium). Because the amount exceeds 100 QIE and $x_v=2$, the large-transfer rule raises the final score to 80 (Critical).

## Chapter 7: Summary and Conclusion

ValiGuard connects a chain observation to an operator decision. A pending movement can enter history before its execution result arrives. A trained detector assesses it when sufficient information and a model are available. A qualifying score creates a reviewable alert. Later evidence can update the same movement and close the incident while preserving why it first opened. The dashboard exposes the difference between execution status, risk and resolution.

The local tests provide evidence for wallet authentication, threshold decisions, rollback, replay, filtering and operator controls. The model evaluation recorded 71 false positives among 6,000 held-out normal examples and detected all 1,500 injected anomalies. An analyst deciding how much review effort to allocate needs both numbers. The experiment does not estimate recall for every real incident type. Field evaluation on independently labelled incidents, congestion measurements and end-to-end feed latency remain acceptance work.

## Chapter 8: User Manual

1. **Start a local dashboard.** From the repository root on Windows with the project environment installed, run the command below for a demo. The launcher starts the API on port 5000, waits for health, and opens the console at port 3001. Check the data-source label before interpreting figures. [Local dashboard](http://127.0.0.1:3001/) · [API health](http://127.0.0.1:5000/health)

   ~~~powershell
   .\venv\Scripts\python.exe .\start_project.py --demo
   ~~~

   For a live session, omit `--demo` and configure reachable QIE endpoints. To generate simulated HTTP traffic in the isolated demo, add `--simulate` to the demo command. Use `--no-browser` if you want to open the dashboard yourself. Stop the launcher with Ctrl+C.
2. **Connect a wallet.** Select **Connect wallet**, approve the address in your wallet and sign the displayed challenge. The challenge expires after five minutes and can be used once. The default token lifetime is 24 hours. Request a fresh challenge if verification expires or the signature is rejected. Open **Profile** to check the active identity and operator permissions. The explicit demo build supports a local demo signer when a browser wallet is unavailable.
3. **Navigate and change theme.** On desktop, use the button beside the ValiGuard logo to collapse the sidebar. Select a navigation icon to switch pages in the 64-pixel rail. Select the sun to switch to light mode or the moon to switch to dark mode. The expand button restores labels. The browser remembers both desktop width state and theme on that origin. On a phone, open the menu in the top bar. Selecting a destination, tapping the backdrop, or pressing Escape dismisses the drawer.
4. **Inspect the network and transactions.** Start in **Overview**, check the source label, then open **Transactions**. Read the asset and execution status alongside the score. An unknown score means inference is unavailable for that observation. A pending execution may already have a risk assessment. Open **Validators** for node and validator telemetry. A missing height or unknown sync state calls for checking the configured endpoint.
5. **Review alerts.** Connect a wallet for protected history, open **Alerts**, and select a severity, resolution state, date range or partial transaction hash. Review the reason and timestamp before acting. An authorized operator can resolve an individual open alert or selected alerts. To find the incident afterward, switch the resolution filter to **Resolved** and check the same hash. Alert history uses alert creation time for its date filter.
6. **Preview node setup when needed.** From the repository root, use the command below to inspect the remote-target plan. It performs a dry run. A remote probe checks an existing endpoint. For a self-hosted target, verify sync on the local node after deployment. Staking and registration require separate chain confirmation.

   ~~~powershell
   .\venv\Scripts\python.exe .\backend\qie_setup_manager.py setup --target remote --dry-run
   ~~~

**Table 8.1. Screenshots to insert in the final user manual**

| Figure | Capture | Placeholder |
|---|---|---|
| 8.1 | Overview with data-source label, network summary and expanded sidebar | [Insert actual Overview screenshot here] |
| 8.2 | Collapsed desktop rail with active destination, expand button and sun or moon control | [Insert actual desktop sidebar screenshot here] |
| 8.3 | Mobile navigation drawer with destination labels and theme switch | [Insert actual mobile navigation screenshot here] |
| 8.4 | Wallet profile with identity and role visible, using a demonstration account | [Insert actual wallet profile screenshot here] |
| 8.5 | Alert history with date and resolution filters, transaction identifier and reason | [Insert actual alert-history screenshot here] |

## Chapter 9: Lessons Learnt and Future Work

**What the implementation exposed.** One movement may be observed more than once, and the later observation can be more informative than the first. Joining the observations by movement identity lets the system update execution evidence while preserving the incident history. In the same way, explicit null values prevent missing node telemetry or a model outage from appearing as a healthy result. The regression cases in Chapter 5 capture both lessons.

**What remains to measure.** Evaluate the current detector against independently labelled cases spanning different assets, bridge routes, provider outages and traffic regimes. Retain a chronological holdout and report false positives per operator shift as well as precision and recall. Compare alternative detectors using identical features and held-out periods. Extended Isolation Forest [12] and methods reviewed in [6] provide candidates for an experiment. The current production path uses the shipped Isolation Forest.

**Deployment evidence to collect.** Exercise a PostgreSQL-backed deployment under sustained replay, recovery after an RPC interruption and multiple connected clients. Correlate a movement's ingestion, commit, socket emission and browser receipt. Record latency percentiles, peak backlog and replay correctness with the configuration. For a self-hosted validator deployment, collect the local sync observation and independent evidence of chain registration.

## Reference

The numbered journal articles support the design and testing methods above. Journal impact is a venue-level measure. For context, ACM's July 2024 report lists a 23.8 Journal Impact Factor for *ACM Computing Surveys*. [ACM journal report](https://www.acm.org/binaries/content/assets/press-releases/2024/july/news-release_impact_factors_2024_final.pdf)

1. R. Belchior, A. Vasconcelos, S. Guerreiro and M. Correia. “A Survey on Blockchain Interoperability: Past, Present, and Future Trends.” *ACM Computing Surveys*, vol. 54, 2022 issue. [DOI](https://doi.org/10.1145/3471140)
2. R. Zhang, R. Xue and L. Liu. “Security and Privacy on Blockchain.” *ACM Computing Surveys*, vol. 52, 2020 issue. [DOI](https://doi.org/10.1145/3316481)
3. Y. Xiao, N. Zhang, W. Lou and Y. T. Hou. “A Survey of Distributed Consensus Protocols for Blockchain Networks.” *IEEE Communications Surveys & Tutorials*, vol. 22, pp. 1432–1465, 2020. [DOI](https://doi.org/10.1109/COMST.2020.2969706)
4. V. Chandola, A. Banerjee and V. Kumar. “Anomaly Detection: A Survey.” *ACM Computing Surveys*, vol. 41, 2009. [DOI](https://doi.org/10.1145/1541880.1541882)
5. F. T. Liu, K. M. Ting and Z.-H. Zhou. “Isolation-Based Anomaly Detection.” *ACM Transactions on Knowledge Discovery from Data*, vol. 6, 2012. [DOI](https://doi.org/10.1145/2133360.2133363)
6. G. Pang, C. Shen, L. Cao and A. van den Hengel. “Deep Learning for Anomaly Detection: A Review.” *ACM Computing Surveys*, vol. 54, 2022 issue. [DOI](https://doi.org/10.1145/3439950)
7. T. J. McCabe. “A Complexity Measure.” *IEEE Transactions on Software Engineering*, vol. SE-2, pp. 308–320, 1976. [DOI](https://doi.org/10.1109/TSE.1976.233837)
8. E. T. Barr, M. Harman, P. McMinn, M. Shahbaz and S. Yoo. “The Oracle Problem in Software Testing: A Survey.” *IEEE Transactions on Software Engineering*, vol. 41, pp. 507–525, 2015. [DOI](https://doi.org/10.1109/TSE.2014.2372785)
9. S. Segura, G. Fraser, A. B. Sánchez and A. Ruiz-Cortés. “A Survey on Metamorphic Testing.” *IEEE Transactions on Software Engineering*, vol. 42, pp. 805–824, 2016. [DOI](https://doi.org/10.1109/TSE.2016.2532875)
10. G. Rothermel and M. J. Harrold. “A Safe, Efficient Regression Test Selection Technique.” *ACM Transactions on Software Engineering and Methodology*, vol. 6, pp. 173–210, 1997. [DOI](https://doi.org/10.1145/248233.248262)
11. G. Rothermel, R. H. Untch, C. Chu and M. J. Harrold. “Prioritizing Test Cases for Regression Testing.” *IEEE Transactions on Software Engineering*, vol. 27, pp. 929–948, 2001. [DOI](https://doi.org/10.1109/32.962562)
12. S. Hariri, M. C. Kind and R. J. Brunner. “Extended Isolation Forest.” *IEEE Transactions on Knowledge and Data Engineering*, vol. 33, pp. 1479–1489, 2021. [DOI](https://doi.org/10.1109/TKDE.2019.2947676)

## Appendix

**Table A.1. Evidence and reproduction index**

| Evidence | Project sources or entry point | How to interpret it |
|---|---|---|
| Requirements and baseline | `ValiGuard_Docs/ValiGuard_AI_Proposal.md` and `ValiGuard_Docs/ValiGuard_AI_Phase_1_Documentation_Updated.md` | The proposal defines acceptance objectives. Chapters 1–4 retain the existing design and schema account. |
| Identity and protected endpoints | `backend/auth/routes.py`, `nonce_store.py` and `jwt_auth.py` in the same directory, plus `backend/app.py` | Inspect exact request shapes, nonce consumption, token expiry and authorization results. |
| Node and ingestion | `backend/qie_setup_manager.py`, `backend/qie_node_manager.py`, `backend/ingestion/worker.py` | Check target selection, provider capability checks, observation merging and receipt reconciliation. |
| Persistence and risk policy | `backend/database/models.py`, `backend/core/scoring.py` and `backend/core/severity.py` | Inspect transaction relationships, shared scoring behavior, thresholds and alert provenance. |
| Model evidence | `backend/ml/anomaly_model.py`, `backend/ml/base_detector.py`, `backend/ml/feature_extraction.py`, `backend/ml/train_model.py` and `backend/ml/models/metrics_latest.json` | Section 5.4 identifies the model version. A future training run can replace the latest metrics. |
| Frontend behavior | `new_frontend/src/app/page.js`, `layout.js` and `globals.css` in the same directory, `new_frontend/src/components/ConsoleNavigation.js`, `WalletConnect.js` and `new_frontend/src/lib/displayPreferences.js` | Check visible controls, drawer dismissal, bootstrap preferences and session behavior. |
| Launch and console checks | `start_project.py`, `new_frontend/package.json` and `new_frontend/test/` | Run `npm.cmd --prefix new_frontend test` for console units. Run `npm.cmd --prefix new_frontend run build` to check the production build with installed dependencies. |

**Backend run selection.** Eight full modules were exercised under `backend/`: `test_alert_thresholds.py`, `test_auth.py`, `test_scoring.py`, `test_websocket.py`, `test_dashboard_fixes.py`, `test_mempool.py`, `test_audit_regressions.py` and `test_stage25_node_status.py`. Five targeted functions completed the selection:

- `test_proposal_compliance.py::test_nfr_latency_and_swappable_ml_detector`
- `test_proposal_hardening.py::test_self_hosted_setup_verifies_local_loopback_not_public_gateway`
- `test_proposal_hardening.py::test_operator_allowlist_enforced_on_single_and_bulk_resolution`
- `test_proposal_hardening.py::test_initial_reason_preserved_and_unscored_recovered`
- `test_proposal_hardening.py::test_alert_autoresolve_preserves_tier_and_captures_actual_trigger`

Run `python -m pytest` with these paths from the repository root in the project environment. The documented selection used `DATABASE_URL=sqlite:///:memory:`, `VALIGUARD_INGESTION_WORKER=0`, disabled pytest plugin autoload and cache, and allowed fixtures to allocate their own temporary databases. The backend run reported 670 warnings. Its pass count applies to this selection. The browser and bounded limiter checks are additional checks, outside that count.
