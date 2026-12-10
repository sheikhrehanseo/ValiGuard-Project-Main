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
