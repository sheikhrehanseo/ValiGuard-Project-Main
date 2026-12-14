<!-- PAGE BREAK -->

**Chapter 1**

**Introduction to the Problem**

**Chapter Overview**

A validator may receive a validly signed transfer without knowing whether its size or timing is unusual. This chapter examines that information gap, compares three monitoring approaches, and defines the contribution of ValiGuard AI to the review of QIE bridge activity.

<!-- PAGE BREAK -->

# Chapter 1: Introduction to the Problem

A single blockchain transaction can pay several recipients in different assets. A validator who sees only its hash cannot determine which payment warrants investigation. ValiGuard AI addresses this problem by associating each observable movement with its execution evidence, risk assessment, and review history. The distinction between a transaction and a movement determines what the system measures throughout this study.

## 1.1 Introduction

Cross-chain bridges coordinate transfers across networks that maintain separate ledgers, relying on distinct interoperability designs and verification assumptions (Belchior et al., 2022). A transfer can involve a contract call on one chain and a corresponding release or issuance on another. An observer on QIE can describe the evidence visible on QIE. Establishing that both sides completed correctly requires additional evidence from the other network. This boundary matters when a dashboard labels an operation as confirmed.

The Ronin and Wormhole incidents illustrate why operators need several kinds of evidence when investigating cross-chain bridge activity, where cryptographic, validation, and operational weaknesses create broad attack surfaces (Chainalysis Team, 2022; Duan et al., 2023). The project uses these cases as motivation. It makes no claim that its detector would have identified either incident.

From a software engineering perspective, monitoring is a problem of integrating partial observations. A pending entry may arrive before the execution result, an explorer may list a transfer twice across overlapping pages, and the token contract may supply its decimal precision later. The monitor must revise its account of the movement without erasing the evidence that prompted an earlier decision.

## 1.2 Executive Summary

ValiGuard AI addresses a practical problem for QIE Network V3 validator operators and security analysts. A node can confirm a transfer without explaining whether its amount is unusual for the asset. The project combines automated validator deployment and synchronization with tools for observing, assessing, and investigating transactions.

The proposed system continuously captures pending and confirmed transactions from the QIE mainnet. A machine learning engine compares each transaction with historical activity and assigns a risk score from 0 to 100. A threshold breach triggers an immediate Medium, High, or Critical notification. The dashboard presents a color-coded transaction feed and live bridge traffic charts. Analysts can retrieve past alerts and examine why each transaction was flagged.

The expected outcome is a shorter, more reproducible investigation. A reviewer should be able to establish what the monitor saw, which evidence was missing, why a report opened, and how the latest assessment differs. Early warning depends on the visibility of pending traffic. The available evaluation measures classification on a defined test set. Sustained mainnet coverage and delivery time require separate field measurements.

## 1.3 Purpose

The purpose of the project is to give operators enough context to decide which transfers merit investigation and to preserve the basis for that decision. Consider a payment that appears unusually large during a quiet interval. A reviewer needs the amount, its unit, the reference sample, the sender’s recent activity, and the status of the data source. A number without those details offers little guidance about what to check next.

The project also provides a reproducible way to examine the relationship between infrastructure health and monitoring quality. If a pending feed becomes unavailable, the absence of alerts offers weak evidence about current activity. Recording feed availability alongside the latest block height helps the operator distinguish an observation gap from a genuinely quiet period.

## 1.4 Objective

The primary objective is to help QIE validators identify and investigate unusual network activity. The six objectives follow the functional scope of the project proposal (ValiGuard AI Project Team, 2025).

1. **Automate node orchestration.** Use executable Python scripts to deploy a QIE validator node and manage its synchronization with the blockchain.
2. **Observe mainnet transactions.** Continuously collect pending and confirmed transactions through the QIE mempool and standard remote procedure call (RPC) interfaces.
3. **Quantify anomalous behavior.** Assign every ingested transaction a dynamic risk score from 0 to 100 based on statistical deviations from established historical baselines.
4. **Notify reviewers immediately.** Detect breaches of predefined risk thresholds and label each alert as Critical, High, or Medium.
5. **Visualize live activity.** Display a continuously updated transaction feed with a risk color for each entry and real-time charts of overall bridge traffic.
6. **Support historical audits.** Retain flagged events, provide access to past alerts, and explain why each transaction was flagged.

Coverage requires an explicit denominator. Let $B$ be the set of eligible bridge transaction hashes independently established for a fixed interval, and let $O$ be the set of observed parent hashes for that interval. For a nonempty reference set, equation (1.1) defines the percentage observed.

$$
C = 100\,\frac{\lvert O \cap B\rvert}{\lvert B\rvert} \qquad (1.1)
$$

The intersection excludes unrelated network activity. Counting unique parents prevents a transaction with multiple payouts from increasing the measured coverage. If the reference set is unavailable or empty, the percentage is undefined. An independent check must also compare movement counts and units within matched parents, since parent coverage can conceal a missing token payout.

## 1.5 Problem Statement

A QIE validator may have access to a functioning node, an explorer, and a stream of transaction hashes while still lacking the evidence needed to prioritize a bridge transfer. Signature validation establishes authorization under a key within deterministic consensus protocols (Xu et al., 2023), yet broader blockchain deployments still confront network, contract, and transaction-layer threats (Li et al., 2020). Consensus validity alone does not determine whether an amount is typical for its asset, whether a sender has changed its behavior, or whether another report concerns the same payout.

Three forms of ambiguity complicate this task. First, two providers may describe the same observation differently. Second, one hash may identify a native payment and several token events. Third, a later assessment may change after the provider returns better data. A system that stores only the latest score loses the original explanation. A system that counts every appearance independently inflates traffic and the apparent number of incidents.

The engineering problem is to reconcile these observations while maintaining an auditable connection between the original evidence, the current movement, and each review decision. The system must also communicate the limits of its observations so that missing measurements cannot be mistaken for normal behavior.

## 1.6 Existing Solution

A node status query can establish reachability and sometimes synchronization. An explorer can help a reviewer locate a transaction and examine receipts. These interfaces supply useful evidence, but the reviewer must still associate the receipt with a pending observation, identify the correct token units, and reconstruct the context of an earlier alert.

Forta describes a monitoring network in which scan nodes supply blocks, transactions, and alerts to detection bots. Developers define the conditions that produce a finding (Forta, 2023). Hypernative describes continuous monitoring, behavioral analysis, policy checks, and automated responses across multiple networks (Hypernative, n.d.). Tenderly combines transaction simulation, debugging, and monitoring in a developer workflow (Tenderly, n.d.). Academic blockchain anomaly detection solutions likewise highlight collecting transaction and unconfirmed fork metadata across nodes to expose anomalous behavior (Signorini et al., 2020).

These products illustrate different entry points into an investigation. A developer may begin with an execution trace, a detection rule, or an organizational response policy. The QIE operator in this study begins with a specific node and must establish how much of the relevant activity that node and its supporting providers could observe.

## 1.7 Competitive Analysis

Table 1.1 compares Forta as Competitor A and Hypernative as Competitor B with the proposed validator workflow. These two products address continuous detection most directly. Tenderly provides the complementary simulation perspective discussed in Section 1.6. The comparison uses the vendors’ published descriptions and does not establish relative speed, accuracy, or support for a particular QIE deployment (Forta, 2023; Hypernative, n.d.).

*Table 1.1: Comparison of monitoring approaches for a validator investigation*

| Feature | Competitor A | Competitor B | Proposed Solution |
| --- | --- | --- | --- |
| Product | Forta | Hypernative | ValiGuard AI |
| Starting point | A developer defines a detection bot. | A team defines assets, risks, and response policies. | Python scripts deploy a QIE validator node and manage synchronization. |
| Evidence examined | Scan nodes supply transactions, blocks, and alerts. | Monitoring combines network activity with broader risk signals. | The pipeline observes pending and confirmed QIE mainnet transactions through mempool and RPC connections. |
| Detection method | A bot evaluates its programmed conditions. | The platform combines behavioral analysis and policy checks. | The engine scores deviations from historical baselines on a scale of 0 to 100. |
| Review unit | A bot emits a finding for a matching condition. | A monitored event may initiate a configured response. | A threshold breach prompts an immediate Critical, High, or Medium notification. |
| Operator response | Subscribers consume findings through feeds. | Configured policies can trigger automated action. | Reviewers use a live color-coded feed, bridge traffic charts, and a searchable history of flagging reasons. |
| Evaluation focus | A developer can test bot behavior on selected inputs. | Teams can inspect transactions and evaluate policies. | Tests check source visibility, movement identity, score boundaries, and review history together. |

The comparison establishes a design priority for the project. A useful investigation should survive a change in how a provider describes the transaction. An alert opened before settlement must remain traceable after a receipt reveals additional token movements. This requirement influences both the database keys and the way the console retrieves related records.

## 1.8 Gap Analysis

Table 1.2 identifies gaps in a workflow assembled from separate node, explorer, and alert interfaces. Each row states a condition that an evaluator can reproduce with controlled inputs. The analysis concerns the operator’s workflow and makes no claim that a competing product lacks a particular feature.

*Table 1.2: Gaps in the investigation of QIE activity*

| Area | Existing Situation | Gap | How the Project Addresses It |
| --- | --- | --- | --- |
| Node readiness | An operator installs the client and checks its height manually. | Starting a process provides limited evidence of synchronization. | Python scripts automate deployment and manage synchronization with QIE. |
| Early warning | A gateway may return included transactions for a pending request. | Reviewers may assume that pending activity is visible. | Independent readers check inclusion evidence and report feed availability. |
| Identity | A receipt contains multiple transfers under one hash. | A hash alone cannot identify the disputed payment. | Stable row IDs and event suffixes identify movements within the parent. |
| Asset quantities | Contracts expose different decimal precision. | Raw integers are unsuitable for comparison across tokens. | The decoder retains the asset identity and leaves unresolved quantities unknown. |
| Historical context | New evidence can change the score. | Replacing a reason obscures the original decision. | The detection retains the first qualifying trigger and the latest assessment. |
| Risk interpretation | No model result may be available. | A default zero would suggest low risk. | The system retains unscored rows and retries assessment after recovery. |
| Timely review | An analyst periodically checks an explorer for unusual amounts. | A threshold breach may remain unnoticed between checks. | The service issues immediate notifications at three severity levels. |
| Traffic measurement | An explorer lists individual transactions. | The list obscures changes in aggregate bridge activity. | The dashboard combines a live, color-coded feed with real-time bridge traffic charts. |

An important residual gap concerns external verification. The system can recognize a transfer involving a configured bridge and observe its QIE execution result. Proving that the intended beneficiary received the correct asset on another chain requires a second source of settlement evidence. The present design leaves that question open.

## 1.9 Proposed Solution

ValiGuard AI combines a Python setup utility, a monitoring service, and a browser console. In the full deployment workflow, the utility prepares a supported host, starts the QIE validator node, and manages synchronization. The service monitors pending traffic separately from confirmed mainnet activity. It uses execution results to refine earlier observations when more evidence becomes available.

The scoring service selects a history for the relevant asset. An Isolation Forest estimates how readily a feature vector can be isolated from the learned distribution (Liu et al., 2008). Domain context helps an analyst interpret statistical deviations (Chandola et al., 2009). The application therefore applies explicit rules for traffic intensity, unusually large amounts, and watchlist matches. A detection records the resulting score and context. Qualifying results generate an automatic alert that a reviewer can compare with later evidence.

For example, suppose a confirmed bridge transaction pays 3 QIE and transfers two different tokens. The traffic view counts one parent transaction. The review list can show three movements, each with a separate identifier. Only the 3 QIE contributes to the confirmed native bridge amount. If one token has unknown precision, the reviewer can still inspect the contract and execution state without treating the missing quantity as zero.

The application commits related records before sending updates. When a score crosses an alert threshold, the notification identifies the severity so that an analyst can prioritize the transfer. The analyst can compare the color-coded feed with a chart of overall bridge traffic and reopen the original explanation through a history query. Chapter 2 defines the functional scope and the conditions for evaluating these results.

<!-- PAGE BREAK -->

**Chapter 2**

**Software Requirement Specification**

**Chapter Overview**

The specification establishes the system boundary, names the people and services that interact with ValiGuard AI, and defines acceptance conditions for each function. It also identifies the resources, permissions, and external evidence on which the system depends.

<!-- PAGE BREAK -->

# Chapter 2: Software Requirement Specification

A monitoring service must specify what to do when a provider returns incomplete information. This chapter treats a missing quantity, an unavailable score, and an unknown synchronization state as distinct outcomes. Those distinctions carry through the use cases, design models, and test cases.

## 2.1 Introduction

The project proposal defines the six functional requirements of ValiGuard AI (ValiGuard AI Project Team, 2025). The Phase I documentation, implementation, and evaluation artifacts describe how the project addresses them (ValiGuard AI Project Team, 2026). This software requirement specification (SRS) distinguishes the behavior specified in the proposal from implementation choices and the evidence available for assessment.

### 2.1.1 Purpose

The development team uses the requirements to define interfaces between the node client, ingestion worker, detector, database, and console. Each functional requirement identifies its input and an observable result. An evaluator can therefore inspect a response or a stored record even when a graphical indicator is unavailable.

For the BS Software Engineering final year project in the Department of Software Engineering at The University of Lahore, the specification also establishes a basis for academic evaluation. Supervisors can distinguish an implemented behavior from an acceptance target. A researcher repeating the evaluation can identify the model version, sampling assumptions, and decision thresholds that affect the results.

### 2.1.2 Scope

The scope covers automated deployment and synchronization of a QIE validator node, continuous observation of pending and confirmed QIE mainnet transactions, historical anomaly scoring, real-time alerting, dashboard visualization, and retrospective analysis of flagged transactions. The observation boundary is the QIE side of a transfer.

The implementation uses Tendermint and Ethereum Virtual Machine (EVM) interfaces to interpret transactions. A single parent can contain several transfers or Inter-Blockchain Communication (IBC) messages. Movement identifiers, receipt processing, wallet sessions, and database recovery support the six functions. Their specific implementations are described in Chapters 4, 6, and 8.

The project excludes autonomous blocking, reversal, formal contract verification, full reconstruction of other chains, deployment of non-QIE consensus clients, and native mobile applications. Starting a node does not register a funded validator. Active membership requires an independent chain decision. The browser supports narrow screens through a responsive layout.

### 2.1.3 Definitions, Acronyms, and Abbreviations

Table 2.1 defines the abbreviations used in the technical discussion. Table 2.2 distinguishes domain concepts that lead to different storage, counting, and review decisions.

*Table 2.1: Acronyms, units, and abbreviations*

| Term | Definition |
| --- | --- |
| AI | Artificial intelligence supports the detection of unusual movements. |
| API | An application programming interface defines the requests and responses exchanged by clients and services. |
| aqie | The native base denomination represents one quintillionth of a QIE. |
| CLI | A command-line interface accepts setup and launch options. |
| CORS | Cross-origin resource sharing governs browser access across origins. |
| DeFi | Decentralized finance refers to financial applications implemented through blockchain protocols. |
| ERC-20 | This Ethereum token standard defines, among other operations, a `Transfer` event. |
| EVM | The Ethereum Virtual Machine executes compatible contract instructions. |
| IBC | The Inter-Blockchain Communication protocol supports the exchange of packets between chains. |
| JSON | JavaScript Object Notation encodes structured messages. |
| JWT | A JSON Web Token carries signed session claims. |
| ML | Machine learning estimates patterns from examples. |
| ORM | Object-relational mapping connects program objects to relational records. |
| REST | Representational state transfer is the architectural style used to organize the HTTP resources. |
| RPC | A remote procedure call invokes a method on another service. |
| SPA | A single-page application changes browser views without requiring a full page load for each selection. |
| TPS | Transactions per second measures a rate over an interval. |
| TVL | Total value locked measures assets held at an instant. A sum of transfers during a week measures flow. |
| UTC | Coordinated Universal Time provides the common reference for stored times and date filters. |
| WSL | Windows Subsystem for Linux provides a Linux environment on a Windows host. |

*Table 2.2: Operational and analytical definitions*

| Term | Definition |
| --- | --- |
| Anomaly detection | The system identifies observations that differ from a reference distribution or satisfy explicit contextual rules. |
| Baseline | The amount reference uses earlier positive observations of the same asset. Its method depends on the sample size. |
| Blockchain bridge | A bridge coordinates assets or messages across separate ledgers. |
| Consensus | Participating nodes follow a protocol to agree on ledger state. |
| Detection | A detection holds the current successful assessment of one movement, including a Low result. |
| False positive | A normal example receives a positive anomaly classification under a defined evaluation rule. |
| Inference | A trained model evaluates a feature vector and returns a prediction or decision value. |
| Isolation Forest | An ensemble of randomized trees uses the relative ease of isolating observations to identify unusual examples. |
| Mempool | A provider exposes its local view of transactions awaiting inclusion. A supported empty response differs from an unavailable method. |
| Movement | One decoded transfer or observed message occupies one row in `transactions`. |
| Node orchestration | Executable Python scripts automate deployment and manage node synchronization with the QIE blockchain. |
| Parent transaction | The chain-level transaction groups movements that arise from the same execution. |
| `qied` | The QIE Network V3 daemon and command-line client provide node operations. |
| Risk score | An integer between 0 and 100 expresses review priority. A missing score indicates unavailable inference. |
| Semantic visibility | The reviewer can interpret the unit, parties, historical context, and execution evidence behind a movement. |
| Syntactic validation | A format check establishes whether an input conforms to its required structure. Signature verification separately checks cryptographic authorization. |
| Tendermint | The QIE integration uses this consensus infrastructure through status, block, and transaction interfaces. |
| Trigger | The trigger is the evidence that first justified a particular report. It may differ from the current model reason. |
| Unsupervised learning | The detector learns a reference distribution without an attack label for every training example. |
| Validator | A participant in a proof-of-stake network may propose blocks or vote according to the protocol and its active membership. |

## 2.2 Overall Description

The product occupies a position between a set of external QIE data providers and a group of human reviewers. Its outputs depend on what those providers disclose, when observations arrive, and whether the service can persist and assess them.

### 2.2.1 Product Perspective

ValiGuard AI operates outside consensus. The deployment utility invokes the QIE node manager independently of the web application. Within the monitoring service, Flask exposes public status and protected data resources. The ingestion worker and authenticated submission routes share the scoring and persistence logic. SQLAlchemy manages a PostgreSQL database or a file-backed SQLite database for local work.

The Next.js console reads JSON records and listens for Socket.IO events. An optional webhook receives applicable alert notifications. If a browser loses its connection, the authoritative record remains available through the history interface. A missed event can affect the freshness of the display without invalidating the stored result.

### 2.2.2 Product Functions

The automated node orchestration module establishes the validator environment. The ingestion pipeline then reads pending and confirmed mainnet transactions. For each transaction, the anomaly scoring engine evaluates statistical deviations from historical activity. The alerting mechanism monitors the resulting score and immediately classifies and announces a threshold breach.

The dashboard presents current activity through risk colors and live charts. Historical analysis answers a different question. An analyst looking back at an alert needs the evidence that originally led to the flag, even if the transaction has since been reassessed.

### 2.2.3 User Characteristics

A validator operator understands node configuration, endpoint selection, and the difference between synchronization and active voting. A security analyst needs to interpret token quantities, timestamps, risk tiers, and alert origins. A researcher needs the evaluation split, model version, and counting rules to reproduce an analysis. These users may share the same views while holding different permissions.

The deployment operator needs access to the host. Reviewers use an authenticated session to inspect the live feed and past alerts in the reference implementation. The setup utility and the browser use separate credentials because they operate in different environments.

### 2.2.4 Constraints

Native setup checks total processor and memory capacity and free disk space before installation. A compatible binary, usable genesis data, and suitable permissions remain essential. WSL startup expects initialized Linux files. A remote check verifies an existing endpoint without installing a local node.

Providers differ in their support for pending transactions, block results, and receipts. A positive height indicates that a provider returned a height. A separate synchronization response is necessary to establish readiness. If the checkpoint is absent, the worker begins at the current height. Initial startup therefore leaves earlier intervals outside the observed dataset.

An opaque message may have a stable hash but no known sender, recipient, or value. A token amount may remain unknown until decimal precision becomes available. The monitor cannot infer an outcome from the absence of a receipt. These constraints also limit the interpretation of coverage, alert frequency, and volume charts.

### 2.2.5 Assumptions and Dependencies

The monitor requires a writable database, a consistent time reference, and at least one reachable source for live activity. The worker can supplement RPC results with explorer and registry data. Separate checkpoints preserve completed heights for the Tendermint and EVM readers when `VALIGUARD_CHECKPOINT_PATH` is configured. Their keys distinguish databases.

Background startup can hydrate bounded histories from up to 1,000 recent stored rows in chronological order. Inference requires a loaded detector. The observation may still be recorded when the detector is unavailable. Recovery can later supply an assessment, although the available historical sample may have changed since first observation.

Live authentication requires a compatible browser wallet. The server issues a challenge and verifies an EIP-191 signature over the stored message (Swende & Johnson, 2016). A demonstration build can enable a local signer. The same verification interface determines the resulting session. A wallet login does not give the application custody of the signing key.

### 2.2.6 Apportioning of Requirements

**Phase I establishes the operating environment.** The design assigns FR-01 to the Python deployment utility. The first phase also establishes the interfaces between the node, the transaction store, and the console that the remaining functions use.

**Phase II integrates observation and review.** FR-02 supplies live evidence to FR-03. FR-04 evaluates the resulting scores. FR-05 presents current activity, and FR-06 retrieves earlier alerts and their explanations. This allocation identifies implementation dependencies. Section 5.3.5 evaluates each function separately.

## 2.3 Specific Requirements

Each functional requirement identifies a result that can be observed independently. System requirements define the operating conditions and quality criteria that apply across these functions. The same numeric suffix identifies each function in its use case, activity, sequence, collaboration, and acceptance test.

### 2.3.1 Functional Requirements

Table 2.3 assigns one identifier to each of the six numbered items in the proposal, in the original order. The descriptions retain all fourteen supporting statements (ValiGuard AI Project Team, 2025). The input, output, and workflow columns show how an evaluator can observe each function.

*Table 2.3: Functional requirements and observable results*

| ID | Name | Description | Input | Output | Basic Workflow |
| --- | --- | --- | --- | --- | --- |
| FR-01 | Automated Node Orchestration Module | The system must provide executable Python scripts to fully automate the deployment process of a QIE validator node. The system must automatically handle the synchronization process of the validator node with the QIE blockchain network. | Host configuration and QIE network settings | A deployed, synchronized validator node | Run the Python scripts, deploy the node, and manage synchronization with QIE. |
| FR-02 | Real-Time Data Ingestion Pipeline | The backend system must continuously ingest live transaction data directly from the QIE mainnet. The system must establish connections to monitor both the network's mempool and standard RPC interfaces in real time to capture pending and confirmed transactions. | Live QIE mempool and RPC data | Pending and confirmed transactions | Maintain both connections and ingest live observations continuously. |
| FR-03 | AI-Powered Anomaly Scoring Engine | The integrated machine learning engine must process every ingested transaction to dynamically compute a quantitative risk score. The system must restrict this calculated risk score to a standardized range of 0 to 100. The system must evaluate and assign this score based on the transaction's statistical deviation from established historical baselines. | Each ingested transaction and its historical baseline | A risk score from 0 to 100 | Measure statistical deviation and calculate the score for each transaction. |
| FR-04 | Real-Time Alerting Mechanism | The system must monitor transaction risk scores and trigger instant notifications the moment predefined security thresholds are breached. The system must automatically classify and label all triggered alerts into three distinct severity tiers (Critical, High, or Medium). | Transaction risk scores and predefined thresholds | Immediate notifications labeled Critical, High, or Medium | Detect a threshold breach, assign the severity, and notify the reviewer. |
| FR-05 | Unified Dashboard Visualization | The frontend interface must render a live, continuously updating feed of network transactions. The dashboard must apply intuitive, color-coded visual indicators to represent the specific risk level of each transaction in the feed. The system must generate and display real-time graphical charts illustrating overall bridge traffic. | Live transactions, risk levels, and bridge activity | A color-coded feed and real-time traffic charts | Refresh the feed, color each entry by risk, and update the charts. |
| FR-06 | Historical Analysis and Auditing | The system must retain a database of flagged events and allow users to actively query past alerts. The system must display the explicit contextual reasoning behind every flagged transaction, such as indicating a “10x volume spike,” to assist in manual auditing. | Flagged transactions, their reasons, and a user query | Stored events and past alerts with explanations | Save each flagged event, retrieve matching alerts, and display the reason for each flag. |

The proposal specifies three alert tiers. The implementation also uses Low to describe risk below the alert threshold and an unscored state when the model cannot return a result. Neither state is an alert tier. An unscored transaction remains outstanding when evaluating FR-03, even if ingestion has succeeded.

### 2.3.2 System Requirements

Table 2.4 separates native node prerequisites from the application runtime and quality requirements. The native thresholds are installation checks. They do not establish production sizing for a growing chain, a long retention period, or concurrent use.

*Table 2.4: System requirements and minimum specifications*

| ID | Category | Requirement | Minimum Specification |
| --- | --- | --- | --- |
| SR-01 | Hardware | The native deployment host shall satisfy the setup resource checks. | The host shall provide at least two CPU cores, 4 GiB of total RAM, and 100 GiB of free disk space. A remote check requires network access to an existing endpoint. |
| SR-02 | Software | The application shall run with compatible node, service, browser, and database environments. | The reference setup uses Python 3.12, the pinned Python dependencies, Node.js 20.9 or later with npm, the locked frontend dependencies, and SQLite or PostgreSQL. Live sign-in requires a compatible wallet. Native operation requires QIE V3 and usable genesis data. |
| SR-03 | Non-functional | The service shall meet defined performance, security, reliability, usability, scalability, compatibility, and maintainability criteria. | Inference and live delivery each target less than 100 ms. Initial loading targets two seconds or less. The throughput target is 100 requests per second. Access checks, durable commits, recoverable observations, and accessible status labels apply across operating modes. |

Table 2.5 expands SR-03 into testable criteria. A timing target is evaluated only at the stated measurement points. The presence of a rate limiter, a connection pool, or a cached result cannot establish the achieved throughput.

*Table 2.5: Quality criteria and verification methods for SR-03*

| ID | Quality Attribute | Required Behavior | Verification Method |
| --- | --- | --- | --- |
| NFR-01 | Latency | Measure inference and WebSocket delivery separately against the strict 100 ms threshold. | Inspect individual durations and count samples at or above 100 ms. Check clock alignment for delivery measurements. |
| NFR-02 | Responsiveness | Target an initial dashboard load within two seconds under local reference conditions. | Measure public status separately from protected content with an existing valid session. Exclude human signing time. |
| NFR-03 | Capacity | Target 100 requests per second under a documented local workload. | Record offered, admitted, completed, rejected, and failed requests with response percentiles. |
| NFR-04 | Scalability and recovery | Keep pending readers independent of catch-up work. Bound retries, concurrent receipt reads, and database usage. | Delay one provider, interrupt a block, restart from a checkpoint, and compare stored movement keys. |
| NFR-05 | Usability | Provide a collapsible desktop sidebar and a temporary mobile drawer. Restore supported preferences. | Check 767 px and 768 px widths, keyboard operation, and persistence after reload. |
| NFR-06 | Interpretability | Combine severity colors with text and icons. Distinguish unscored, unknown, empty, degraded, and unavailable states. | Supply one example of each state and verify the label without relying on color. |
| NFR-07 | Protocol compatibility | Support QIE V3, Tendermint, EVM JSON-RPC, and EIP-191 signing. Select the RPC protocol independently of the port. | Exercise explicit protocols and automatic selection with recorded responses. |
| NFR-08 | Interoperability | Expose JSON resources, public health, authenticated events, and an optional asynchronous alert webhook. | Compare stored IDs with REST, event, and test receiver payloads. |
| NFR-09 | Modularity | Select a registered detector through `VALIGUARD_ML_DETECTOR` and expose its readiness. | Compare detector outputs for the supported adapter and test the unavailable state. |
| NFR-10 | Maintainability | Version schema changes and preserve uncertain legacy data. | Upgrade a test database, inspect indexes and nullability, and verify the selective asset backfill. |
| NFR-11 | Access control | Enforce challenge expiry, token validity, and a separate operator policy. | Test expired challenges, invalid sessions, unauthorized closure, and expiration before a broadcast. |
| NFR-12 | Admission control | Enforce the configured application window and the independent proxy policy. | Compare requests just below, at, and above the configured limits in an isolated environment. |

**Performance measurements.** The Analytics view keeps the last 100 valid `inference_latency_ms` values from scored `new_transaction` events in the current session. It reports the latest value, mean, 95th percentile, maximum, and count at or above the limit. Demonstration data supplies no live measurements. For WebSocket delivery of `new_transaction` and `new_alert`, the browser subtracts `emitted_at_ms` from its receipt time and excludes negative differences. Clock error can affect even a positive result. This measurement excludes polling, decoding, and database work.

**Capacity and reliability.** The default poll interval is 2.5 seconds. Failure backoff is capped at 10 seconds. A catch-up pass handles at most 100 heights per chain, and up to eight workers retrieve receipts. The ingestion worker serializes identity checks, writes, and publication. PostgreSQL uses a pool of 20 connections with up to 40 overflow connections. File-backed SQLite uses write-ahead logging. Test reports must identify the selected backend.

**Presentation.** At widths of 768 px or more, the operator can collapse the sidebar to a 64 px rail. Accessible controls preserve navigation, expansion, and theme selection. The console stores `valiguard_theme` and `valiguard_desktop_sidebar` when local storage is available. On smaller screens, selection, a backdrop click, or Escape closes the drawer. The console distinguishes WebSocket delivery, Socket.IO polling, and periodic API refreshes.

**Interfaces and change control.** The service exposes `/health`, versioned resources under `/api/v1`, and events through `/socket.io/`. The standard detector is `isolation_forest`. Its optimized prediction path uses cached tree depths when compatible and falls back to the library decision function. The registered `gnn` adapter reserves an extension point. Its registration does not demonstrate a trained graph model. Alembic records schema changes independently of detector versions.

**Session policy.** The server consumes a five-minute challenge before signature verification and issues a 24-hour HS256 token after successful verification. It checks protected requests and the socket handshake and removes expired sessions before broadcasts. An empty `VALIGUARD_OPERATOR_WALLETS` list denies resolution in production or when `VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST` is enabled. In ordinary local development, an empty list permits authenticated wallets to resolve alerts.

**Request limits.** Decorated routes apply a per-process sliding window of 60 seconds keyed by remote address. The default `VALIGUARD_RATE_LIMIT` is 1,000 requests per minute. Excess requests receive HTTP 429. The production Nginx configuration applies a separate limit of 100 requests per second per address to API traffic, with a burst allowance of 20. A capacity test must report both policies so that admission failures remain distinguishable from processing failures.

<!-- PAGE BREAK -->

**Chapter 3**

**Use Case Analysis**

**Chapter Overview**

The chapter identifies the external roles, defines the boundary of the monitoring system, and describes the conditions under which each function succeeds, follows an alternative path, or ends in an exception. One system view connects the individual scenarios.

<!-- PAGE BREAK -->

# Chapter 3: Use Case Analysis

A validator operator uses the deployment scripts to establish a synchronized node. The network supplies transactions, and an analyst uses the resulting scores, alerts, and traffic charts to investigate unusual behavior. This chapter traces each of these goals to one proposal requirement.

## 3.1 Introduction

A use case describes a goal at the boundary of ValiGuard AI. For an interactive function, a person or API client requests an outcome. For automatic processing, an external provider supplies the initiating evidence, or a reviewer is the beneficiary of the processing. The internal worker, detector, and database appear as collaborating components in Chapter 4.

A use case reaches its main postcondition when its specified result is observable. For example, a setup log can show that the node process started while the node is still catching up. In that situation, the log helps diagnose progress, but synchronization remains incomplete. The use cases record such outcomes separately from success.

## 3.2 Actors

Three roles participate in the six use cases. The operator and the analyst may be the same person. The network supplies external observations independently of either person’s actions.

- **Validator operator.** The operator initiates the Python deployment scripts on the selected host and examines the synchronization outcome.
- **QIE mainnet.** Network peers provide synchronization data. Mempool and RPC interfaces expose pending transactions, blocks, and execution evidence.
- **Security analyst.** The analyst receives risk notifications, monitors the transaction feed and charts, and queries the stored reasons for past alerts. An auditor performs the same review role when examining a historical interval.

## 3.3 System-Wide Use Case Diagram

Figure 3.1 shows the six functions within the ValiGuard AI boundary. The labeled links identify each participant’s contribution or the result that the participant receives. The order of execution appears in the behavioral models in Chapter 4.

```mermaid
flowchart LR
    O["Validator operator"]
    Q["QIE mainnet"]
    A["Security analyst"]
    subgraph SYS["ValiGuard AI"]
        direction TB
        U1(["UC-01 Automated Node Orchestration Module"])
        U2(["UC-02 Real-Time Data Ingestion Pipeline"])
        U3(["UC-03 AI-Powered Anomaly Scoring Engine"])
        U4(["UC-04 Real-Time Alerting Mechanism"])
        U5(["UC-05 Unified Dashboard Visualization"])
        U6(["UC-06 Historical Analysis and Auditing"])
    end
    O <-->|Setup and status| U1
    Q -->|Chain data| U1
    Q -->|Pending and confirmed| U2
    Q -->|Ingested activity| U3
    U3 -->|Scores| A
    U4 -->|Alerts| A
    U5 <-->|Live views| A
    U6 <-->|Queries and reasons| A
```

*Figure 3.1: System-wide use cases for the six proposal requirements*

The operator begins deployment, and the QIE network supplies both synchronization and transaction data. The scoring engine processes ingested observations without a separate analyst request. A notification draws attention to a threshold breach. The analyst can inspect the live context or retrieve the original basis for a flag at a later time.

## 3.4 Use Case Descriptions

Each use case has the same numeric suffix and name as its corresponding entry in Table 2.3. The descriptions distinguish the main outcome, valid variations in how evidence arrives, and exceptions that prevent completion. The scenarios following the tables explain how to judge the outcome in a particular operating context.

### 3.4.1 UC-01: Automated Node Orchestration Module

Figure 3.2 shows the operator initiating automated deployment and the network supplying the data needed to synchronize the new node.

```mermaid
flowchart LR
    O["Validator operator"]
    Q["QIE mainnet"]
    subgraph SYS["ValiGuard AI"]
        direction TB
        U1(["UC-01 Automated Node Orchestration Module"])
    end
    O -->|Starts deployment| U1
    Q -->|Supplies chain data| U1
    U1 -->|Synchronization result| O
```

*Figure 3.2: UC-01: Automated Node Orchestration Module*

The scripts coordinate installation and startup on the selected host. Once the daemon can communicate with peers, it follows the chain until the synchronization check reports that it has caught up. The operator receives the result without having to configure each stage manually.

Table 3.1 distinguishes a complete deployment from a preliminary configuration check.

*Table 3.1: UC-01: Automated Node Orchestration Module*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-01 |
| Related Requirement | FR-01 |
| Use Case Name | Automated Node Orchestration Module |
| Actors | Validator operator and QIE mainnet. |
| Description | Executable Python scripts deploy a QIE validator node and manage its synchronization with the network. |
| Preconditions | The operator has access to a supported host, the deployment scripts, and the network settings for QIE. The host can reach the required installation sources and peers. |
| Main Flow | 1. The operator invokes the full deployment workflow. 2. The scripts prepare the host and configure the QIE client. 3. The scripts start the node and initiate synchronization. 4. The node exchanges chain data with peers. 5. The scripts confirm that synchronization has completed. |
| Alternative Flows | If a compatible client already exists, the scripts can use it during configuration. If the node is catching up, the synchronization check continues while the daemon processes blocks. |
| Exceptions | A failed prerequisite or startup error interrupts deployment. An unreachable endpoint, missing synchronization evidence, or an exhausted wait leaves the result unverified. |
| Postconditions | On success, the QIE validator node is deployed and synchronized with the network. |

**Evidence of completion.** Consider an operator who can read a block height immediately after startup. The local node might be hundreds of blocks behind its peers. A positive height establishes that the endpoint answered. The operator checks the synchronization indicator from the same endpoint before recording a successful outcome. Whether the account holds voting power is a separate consensus matter.

### 3.4.2 UC-02: Real-Time Data Ingestion Pipeline

Figure 3.3 identifies the two sources of live QIE mainnet observations.

```mermaid
flowchart LR
    Q["QIE mainnet"]
    subgraph SYS["ValiGuard AI"]
        direction TB
        U2(["UC-02 Real-Time Data Ingestion Pipeline"])
    end
    Q -->|Pending transactions| U2
    Q -->|Confirmed transactions| U2
```

*Figure 3.3: UC-02: Real-Time Data Ingestion Pipeline*

A pending observation can precede block inclusion, while another transaction may first become visible in a block. These paths converge in the ingestion pipeline. The observer can associate both sightings with the same transaction without assuming that a pending entry will eventually execute.

Table 3.2 defines continuous ingestion across both interfaces and identifies the effect of a source interruption.

*Table 3.2: UC-02: Real-Time Data Ingestion Pipeline*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-02 |
| Related Requirement | FR-02 |
| Use Case Name | Real-Time Data Ingestion Pipeline |
| Actors | QIE mainnet through its mempool and standard RPC interfaces. |
| Description | The backend continuously ingests live mainnet transactions and distinguishes pending observations from confirmed transactions. |
| Preconditions | The backend is running with access to QIE mainnet endpoints. Both the mempool and standard RPC methods are available for the full observation interval. |
| Main Flow | 1. The backend establishes both connections. 2. It reads pending transactions from the mempool while following new blocks through RPC. 3. It matches later confirmation evidence to earlier observations. 4. It supplies each observed transaction to the scoring pipeline and continues monitoring. |
| Alternative Flows | A transaction first encountered in a confirmed block enters directly with its available execution evidence. A supported mempool query may return an empty set during a quiet interval. |
| Exceptions | An unsupported method or a disconnected provider creates a gap in source coverage. A missing receipt leaves the execution outcome uncertain until stronger evidence arrives. |
| Postconditions | The pipeline supplies observed pending and confirmed transactions for processing and continues to monitor both sources. |

**Observation interval.** A useful comparison follows two parent hashes through the same block interval. The first appears in the pending feed and later in a successful block. The second appears only in that block. The resulting inventory contains two distinct parents. The arrival order explains the different observation histories. It provides no basis for assigning the second transaction a fabricated pending time.

### 3.4.3 UC-03: AI-Powered Anomaly Scoring Engine

Figure 3.4 relates transactions supplied by QIE to the risk estimates available to the analyst.

```mermaid
flowchart LR
    Q["QIE mainnet"]
    A["Security analyst"]
    subgraph SYS["ValiGuard AI"]
        direction TB
        U3(["UC-03 AI-Powered Anomaly Scoring Engine"])
    end
    Q -->|Transactions via ingestion| U3
    U3 -->|Risk scores via dashboard| A
```

*Figure 3.4: UC-03: AI-Powered Anomaly Scoring Engine*

The model compares transaction characteristics with earlier observations. The analyst receives the resulting score through the dashboard. A score expresses the priority of the observation for investigation, while the historical evidence provides the context needed to interpret it.

Table 3.3 defines the expected result for every transaction and the treatment of incomplete assessments.

*Table 3.3: UC-03: AI-Powered Anomaly Scoring Engine*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-03 |
| Related Requirement | FR-03 |
| Use Case Name | AI-Powered Anomaly Scoring Engine |
| Actors | QIE mainnet as the source of ingested transactions and the security analyst as the recipient of scores. |
| Description | The machine learning engine dynamically computes a quantitative score from 0 to 100 for each ingested transaction based on statistical deviation from established historical baselines. |
| Preconditions | An observation has entered the pipeline. The scoring engine can access the model and the relevant historical observations. |
| Main Flow | 1. The engine receives a transaction. 2. It selects comparable historical observations. 3. It computes features that describe the statistical deviation. 4. It applies the model and bounds the result to the range from 0 to 100. 5. It makes the score available for alerting and display. |
| Alternative Flows | When one transaction contains several transfers, the implementation evaluates each movement against the history of its own asset. A later receipt may provide additional evidence for reassessment. |
| Exceptions | An unavailable model leaves the assessment outstanding. A provisional estimate produced with insufficient history cannot establish that the transaction was compared with an established baseline. |
| Postconditions | Each successfully assessed transaction has a bounded numerical result supported by historical evidence. Any missing assessment remains identifiable for evaluation. |

**Interpreting a deviation.** Suppose two assets have the same observed transfer amount of 500 units. Earlier transfers of the first asset cluster near 50 units, whereas earlier transfers of the second cluster near 500. Pooling the histories would obscure the first deviation. The example illustrates why the model needs the asset identity and the sample behind its comparison. It does not prescribe a particular score for either transaction.

### 3.4.4 UC-04: Real-Time Alerting Mechanism

Figure 3.5 shows the security analyst receiving a notification when a score breaches a predefined threshold.

```mermaid
flowchart LR
    A["Security analyst"]
    subgraph SYS["ValiGuard AI"]
        direction TB
        U4(["UC-04 Real-Time Alerting Mechanism"])
    end
    U4 -->|Immediate severity notification| A
```

*Figure 3.5: UC-04: Real-Time Alerting Mechanism*

The scoring service supplies the decision value internally. The analyst receives an alert automatically, without polling the history page. Each alert carries one label from the three severity tiers in the proposal.

Table 3.4 separates a qualifying breach from a score that remains below the notification threshold.

*Table 3.4: UC-04: Real-Time Alerting Mechanism*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-04 |
| Related Requirement | FR-04 |
| Use Case Name | Real-Time Alerting Mechanism |
| Actors | Security analyst. |
| Description | The system monitors transaction risk scores, issues an immediate notification when a predefined security threshold is breached, and labels the alert Critical, High, or Medium. |
| Preconditions | A valid risk score is available, the security thresholds are defined, and the receiving analyst is connected for the delivery test. |
| Main Flow | 1. The system observes the new score. 2. It compares the value with the predefined thresholds. 3. It selects the applicable severity tier. 4. It immediately issues the labeled notification to the analyst. |
| Alternative Flows | If the score is below all alert thresholds, monitoring continues without an alert. If more than one lower bound is met, the highest applicable tier determines the label. |
| Exceptions | An unavailable score prevents a threshold decision. A delivery failure leaves receipt unverified even when a qualifying event is present in storage. |
| Postconditions | The analyst receives a notification identifying the qualifying transaction and its severity. A nonqualifying result produces no alert. |

**Timing evidence.** A test records when the system first recognizes the qualifying score, when it emits the notification, and when the receiving client observes it. The difference between the first and last times captures the delay experienced after the decision. Finding the alert in the database establishes persistence, while a matching client event establishes delivery. A detector benchmark alone cannot demonstrate either outcome.

### 3.4.5 UC-05: Unified Dashboard Visualization

Figure 3.6 connects the analyst’s dashboard session to the live transaction feed and bridge traffic charts.

```mermaid
flowchart LR
    A["Security analyst"]
    subgraph SYS["ValiGuard AI"]
        direction TB
        U5(["UC-05 Unified Dashboard Visualization"])
    end
    A -->|Opens dashboard| U5
    U5 -->|Live feed and traffic charts| A
```

*Figure 3.6: UC-05: Unified Dashboard Visualization*

The transaction list shows the risk of individual entries. The graphical view summarizes traffic across the bridge. Their units differ because a single transaction can produce several movements, and an observed movement may still be pending.

Table 3.5 specifies how both views respond to new transactions during a live session.

*Table 3.5: UC-05: Unified Dashboard Visualization*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-05 |
| Related Requirement | FR-05 |
| Use Case Name | Unified Dashboard Visualization |
| Actors | Security analyst. |
| Description | The dashboard continuously displays transactions, applies color-coded risk indicators to each entry, and updates graphical charts of overall bridge traffic in real time. |
| Preconditions | The analyst can access the dashboard. A live transaction source, risk results, and bridge traffic data are available. |
| Main Flow | 1. The analyst opens the dashboard. 2. The dashboard displays the transaction feed. 3. It applies the corresponding risk color to each scored entry. 4. It draws charts of bridge traffic. 5. It refreshes the feed and charts as new information arrives. |
| Alternative Flows | A change to an existing transaction updates its risk indicator. A confirmation can change settled bridge volume without creating a second parent transaction. |
| Exceptions | An interrupted stream leaves the visible information potentially stale. A missing risk result prevents the dashboard from assigning a valid risk color to that entry. |
| Postconditions | The analyst sees current transactions with their risk indicators and charts reflecting the available bridge traffic. |

**Reading the display.** A newly confirmed bridge payment may arrive while the list already contains its pending observation. The analyst should see the execution state change on the same entry. If the transaction also contains a token transfer, the list can show an additional movement. The chart of distinct transactions still counts one parent. A comparison is meaningful only when the chart unit and time interval are known.

### 3.4.6 UC-06: Historical Analysis and Auditing

Figure 3.7 shows an analyst querying stored alerts and receiving an explanation for each matching transaction.

```mermaid
flowchart LR
    A["Security analyst"]
    subgraph SYS["ValiGuard AI"]
        direction TB
        U6(["UC-06 Historical Analysis and Auditing"])
    end
    A -->|Queries past alerts| U6
    U6 -->|Flagged events and reasons| A
```

*Figure 3.7: UC-06: Historical Analysis and Auditing*

The database retains flagged events beyond the live session. The analyst can return to an earlier alert and inspect the contextual reason recorded when the transaction was flagged. A newer assessment may have a different reason.

Table 3.6 identifies the information needed to reconstruct a historical decision.

*Table 3.6: UC-06: Historical Analysis and Auditing*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-06 |
| Related Requirement | FR-06 |
| Use Case Name | Historical Analysis and Auditing |
| Actors | Security analyst acting as an auditor. |
| Description | The system retains flagged events in a database, permits queries of past alerts, and displays the explicit reason behind each flagged transaction. |
| Preconditions | For the main flow, at least one flagged event has been stored with its transaction and explanation. The analyst has access to the alert history. |
| Main Flow | 1. The analyst specifies search criteria. 2. The system searches the stored alerts. 3. The analyst selects a matching event. 4. The system displays the transaction and the contextual evidence that explains why it was flagged. |
| Alternative Flows | Several alerts may match a time interval. The analyst can narrow the query to a particular event. A successful query with no matches returns an empty result. |
| Exceptions | An unavailable database prevents retrieval. If the original reason is missing, the evidence is insufficient to complete the audit of that event. |
| Postconditions | The analyst can identify each retrieved flag and explain the original decision using the stored context. |

**Audit example.** An alert describes a tenfold increase in volume. If the recorded comparison is 500 units against a reference of 50 units, the reviewer can check the ratio, the asset, and the time of the observation. A later baseline of 100 units would yield a different ratio. Recomputing the reason with that later sample would change the historical explanation.

<!-- PAGE BREAK -->

**Chapter 4**

**Design**

**Chapter Overview**

The design translates each requirement into a flow of data, a set of decisions, and a sequence of interactions. It explains how the system preserves movement identity, separates the first alert trigger from later assessments, and communicates incomplete evidence to its users.

<!-- PAGE BREAK -->

# Chapter 4: Design

The design follows a transaction from the QIE network to its stored explanation. The deployment utility establishes the node environment. The monitoring service then acquires evidence, computes risk, and publishes qualifying alerts. The dashboard and history queries use the same stored movement identifiers. The architecture and data model explain how those identifiers survive changes in the underlying evidence.

## 4.1 Architecture Diagram

Figure 4.1 organizes the system into six layers. The external sources supply evidence. Ingestion and orchestration acquire that evidence and manage the selected node. The intelligence layer computes features and risk. The application layer coordinates access and writes. Persistence retains the record, and presentation supports investigation.

```mermaid
flowchart TB
    subgraph Ext["QIE data sources"]
        Net["Tendermint, EVM, explorer and Cosmos REST"]
    end
    subgraph Ops["Ingestion and orchestration"]
        Setup["Python deployment scripts"] -->|configure and synchronize| Node["Node manager"]
        Node -->|observations| Worker["Pending readers and chain loop"]
    end
    subgraph Core["Application and API"]
        Score["Shared scoring service"]
        Events["Event callbacks"]
        API["Flask query resources"]
        Score -->|threshold decision| Policy["Alert severity policy"]
    end
    subgraph ML["Machine learning"]
        Model["Anomaly model"] --> Detect["Isolation Forest"]
        Model --> Features["Asset history and watchlist"]
    end
    subgraph Data["Persistence"]
        Store[("SQLAlchemy with PostgreSQL or SQLite")]
    end
    subgraph View["Presentation"]
        Web["Live feed, bridge charts and alert history"]
    end
    Net -->|chain evidence| Node
    Worker -->|movements| Score
    Score -->|feature context| Model
    Score -->|atomic write| Store
    Store -->|history| API
    API -->|query results| Web
    Policy -->|qualifying alert| Store
    Worker -->|commit callback| Events
    Events -->|updates| Web
    Events -.->|alert callback| Hook["Optional webhook"]
```

*Figure 4.1: Layered architecture of ValiGuard AI*

The deployment scripts and monitoring worker share the node manager but operate independently. The worker invokes `score_and_persist_transaction` to stage a movement, a detection, and any qualifying alert in one database session. After commit, the application can notify authenticated subscribers and a configured webhook. A new browser session reconstructs the investigation from the database.

**Failure boundaries.** A provider failure affects the evidence available to the worker. A detector failure affects the interpretation of an observation. A database failure affects whether the application can claim a durable change. A delivery failure affects the freshness of the console. Keeping these outcomes distinct permits a recovery procedure appropriate to the failed step.

**Identity across layers.** The external hash identifies the parent operation. Within persistence, a movement key distinguishes sibling transfers. A numerical primary key gives the browser an enduring reference even if that key changes. Finally, each alert has a separate identity. Each identifier answers a separate question about the record.

## 4.2 Entity Relationship Diagram and Data Dictionary

Figure 4.2 models the five application tables at Alembic revision `c3d4e5f6a7b8`. The dictionary distinguishes database constraints from application conventions. It also identifies the nullable fields that allow an observation to survive incomplete provider data.

### 4.2.1 Entity Relationships

```mermaid
erDiagram
    bridges |o..o{ transactions : identifies
    transactions ||..o{ anomaly_detections : has
    transactions ||..o{ alerts : has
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

*Figure 4.2: Application entities, keys, and cardinalities*

A bridge may have no associated movements or many movements. A movement references at most one bridge. A detection or alert requires exactly one movement. The schema allows several detections per movement, although normal rescoring updates a detection in place. Validators form a separate registry. The absence of a validator foreign key prevents an unsupported inference about which validator approved a particular transfer.

### 4.2.2 Data Dictionary

The dictionary uses PK for primary key, FK for foreign key, and UK for a unique key. Defaults describe SQLAlchemy behavior when a value is omitted. A nullable field permits an unknown value. An index supports lookup and does not by itself impose uniqueness. All application timestamps use UTC.

Table 4.1 defines the bridge registry. A route label may identify a monitored path even when its address does not represent a copyable EVM contract.

*Table 4.1: Bridge registry attributes*

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Required, PK, indexed | This key identifies a bridge. |
| `address` | String(255) | Required, unique, indexed | The address identifies a registered contract or route. Analytics includes only 40-hex-digit, `0x`-prefixed addresses in `contract_addresses` for copying. |
| `chain_name` | String(50) | Required, composite-indexed with `created_at` | The label identifies the bridge network or route. |
| `status` | BridgeStatus | Required, default `ACTIVE` | The registry records the bridge’s operating state. The valid states are ACTIVE, PAUSED, and INACTIVE. |
| `created_at` | DateTime | Required, indexed, default current UTC time | This field records when the row was inserted. |
| `last_verified_at` | DateTime | Nullable, default current UTC time on insertion and update | This field records the most recent verification or ORM update. |

Table 4.2 records the movement identity separately from the external parent hash. Nullability permits storage before all parties, units, or routing claims are known.

*Table 4.2: Movement attributes in the transactions table*

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Required, PK, indexed | This key identifies a movement. |
| `tx_hash` | String(255) | Required, unique, indexed | The movement key uses a lowercased EVM parent hash. Additional token and IBC movements may use `#logN`, `#ttN`, or `#msgN` suffixes. |
| `bridge_id` | Integer | Nullable, FK to `bridges.id`, indexed | The key identifies a matched bridge when available. |
| `source_chain` | String(50) | Nullable | This field identifies the source network or normalized route. |
| `destination_chain` | String(50) | Nullable | This field identifies the destination network or route. |
| `value` | Float | Nullable | The value uses the movement’s own units and remains null when unknown. |
| `asset_symbol` | String(50) | Nullable, default `"QIE"` | This field records a native symbol, token symbol, or Cosmos denomination. Explicit null and unknown legacy units are preserved. |
| `asset_address` | String(255) | Nullable | This field identifies a token contract or a non-native Cosmos denomination with a `cosmos:` prefix. |
| `sender` | String(255) | Nullable | The decoder records the originating account when available. |
| `receiver` | String(255) | Nullable | The decoder records the recipient when available. |
| `timestamp` | DateTime | Required, indexed, default current UTC time | The field records the network or observation time. Settlement may refresh it. Saved cyclic features preserve the time used for the assessment. |
| `status` | TransactionStatus | Required, default `PENDING` | The field records execution independently of risk and review. The valid states are PENDING, CONFIRMED, and FAILED. |
| `anomaly_score` | Float | Nullable | This field holds the latest valid risk score. A null value represents an unscored observation. |
| `is_flagged` | Boolean | Nullable, indexed, default `False` | The flag indicates whether the current score is actionable. This flag is independent of alert resolution. |
| `created_at` | DateTime | Required, indexed, default current UTC time | This field records when the row was inserted. |
| `updated_at` | DateTime | Nullable, default current UTC time on insertion and update | This field records the last ORM update. |

Table 4.3 identifies the columns supporting the current assessment. The feature document retains the additional evidence needed to inspect the original trigger.

*Table 4.3: Assessment attributes in the anomaly detections table*

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Required, PK, indexed | This key identifies a detection. |
| `transaction_id` | Integer | Required, FK to `transactions.id`, indexed | The key identifies the parent movement. |
| `anomaly_score` | Float | Required | The current score uses the 0–100 scale. |
| `confidence` | Float | Required | The scorer reports confidence on a 0–100 scale. |
| `features_used` | JSON | Nullable | The document can store six feature values, availability flags, `volume_comparison`, traffic and watchlist evidence, trigger metadata, `automatic_alert_id`, and the rescore count. The document may also contain `token_log_index` and observed `status_history`. |
| `model_version` | String(50) | Required | The version identifies the detector used for this assessment. |
| `detected_at` | DateTime | Required, indexed, default current UTC time | The timestamp marks the first recorded detection. |
| `severity` | SeverityLevel | Required, indexed, default `LOW` | The stored risk levels are `LOW`, `MEDIUM`, `HIGH`, and `CRITICAL`. A Low assessment is below the threshold for triggering an alert. |
| `reason` | String(500) | Nullable | This text explains the current assessment. |
| `created_at` | DateTime | Required, default current UTC time | This field records when the row was inserted. |
| `updated_at` | DateTime | Nullable, default current UTC time on insertion and update | This field records the last ORM update. |

Table 4.4 defines an individual review record. A resolved alert remains available for historical queries, including when the model subsequently changes its assessment.

*Table 4.4: Alert attributes and review state*

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Required, PK, indexed | This key identifies a report. |
| `transaction_id` | Integer | Required, FK to `transactions.id`, indexed | The key identifies the movement associated with the report. |
| `alert_type` | AlertType | Required, indexed | This field identifies the report category. The types are ANOMALY, TIMEOUT, and ERROR. |
| `severity` | SeverityLevel | Required, indexed, default `MEDIUM` | FR-04 uses only `CRITICAL`, `HIGH`, and `MEDIUM` for triggered alerts. The shared database type also permits `LOW` for compatibility with older records. |
| `message` | String(500) | Required | The text contains a submitted reason or a generated message. The detection preserves the first model trigger across rescoring. |
| `is_resolved` | Boolean | Required, indexed, default `False` | The flag records closure by an operator or a fall below 40 for an open automatic report. |
| `created_at` | DateTime | Required, indexed, default current UTC time | History filters use the time the alert opened. |
| `resolved_at` | DateTime | Nullable | The timestamp records closure and remains null while the report is open. |
| `updated_at` | DateTime | Nullable, default current UTC time on insertion and update | This field records the last ORM update. |

Table 4.5 describes the validator registry. A missing uptime measurement carries a different meaning from a measured value of zero.

*Table 4.5: Validator registry attributes*

| Attribute | Data type | Constraints and ORM defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Required, PK, indexed | This key identifies a validator. |
| `address` | String(255) | Required, unique, indexed | The address uniquely identifies a validator. |
| `name` | String(255) | Required | The directory displays this validator name. |
| `stake_amount` | Float | Required, default `0.0` | The service uses this stake when it estimates a share in the absence of chain power. |
| `uptime_percentage` | Float | Nullable | This field records measured uptime when known. A null value represents missing telemetry. |
| `is_active` | Boolean | Required, indexed, default `True` | The flag indicates whether the validator is active in the registry. |
| `joined_at` | DateTime | Required, indexed, default current UTC time | This field records when the registry marked the validator as having joined. |
| `created_at` | DateTime | Required, default current UTC time | This field records when the row was inserted. |
| `updated_at` | DateTime | Nullable, default current UTC time on insertion and update | This field records the last ORM update. |

Table 4.6 makes the multiplicities and the application-level link explicit. The link inside the JSON document has a different enforcement mechanism from the three foreign keys.

*Table 4.6: Relationships, participation, and enforcement*

| Parent | Dependent Reference | Cardinality | Enforcement and Meaning |
| --- | --- | --- | --- |
| `bridges.id` | `transactions.bridge_id` | One bridge to zero or more movements | The nullable FK permits a movement with zero or one matched bridge. |
| `transactions.id` | `anomaly_detections.transaction_id` | One movement to zero or more detections | The required FK prevents a detection without a movement. The scorer normally revises the current record. |
| `transactions.id` | `alerts.transaction_id` | One movement to zero or more reports | The required FK allows independent manual and automatic reports on the same movement. |
| `alerts.id` | `features_used.automatic_alert_id` | One detection identifies zero or one automatic alert | The application checks the ID and the associated movement. No database FK exists inside the JSON document. |
| `validators.id` | No dependent FK | Independent registry | Address uniqueness identifies each record. Analytics combines validator measures without linking a signer to a movement. |

Table 4.7 identifies the evidence fields that matter during a historical review. Their availability depends on the model, successful decoding, and the age of the record.

*Table 4.7: Interpretation of assessment evidence and derived fields*

| Location | Field or Group | Interpretation |
| --- | --- | --- |
| Detection JSON | Feature values and availability indicators | The vector supplies model inputs. Availability distinguishes absent evidence from a numerical zero. |
| Detection JSON | `volume_comparison` | The reference, ratio, sample count, method, and applicable percentile describe the comparison at inference. |
| Detection JSON | `alert_trigger_score`, `alert_trigger_severity`, `alert_trigger_reason` | These values preserve the first qualifying assessment independently of subsequent model fields. |
| Detection JSON | `automatic_alert_id` and `rescore_count` | The ID identifies the owned automatic report. The counter records subsequent assessments. |
| Detection JSON | `token_log_index` and `status_history` | The index distinguishes token events. The history describes observed execution changes. |
| Movement response | `raw_entry` and `severity` | The serializer identifies an undecoded sender and maps an available score to a tier. |
| Alert response | `alert_origin`, `trigger_reason`, `model_reason` | The query distinguishes evidence of report origin, the reason for opening it, and the current assessment. |
| Validator response | Power and its source indicator | Chain data or a share of recorded stake supplies the displayed figure. |

### 4.2.3 Integrity and Schema Evolution

The database enforces unique movement keys, bridge addresses, and validator addresses. Composite indexes cover `bridges(chain_name, created_at)` and `transactions(bridge_id, created_at)`. The ORM stores uppercase enumeration member names and serializes their lowercase values. PostgreSQL uses native enumerations. SQLite represents the corresponding values as strings.

Alembic maintains its revision separately in `alembic_version.version_num`. Revision `73004a4a6ea8` created the five tables. Revision `a1f2c3d4e5b6` converted the older INFO, WARNING, and ERROR alert levels to LOW, MEDIUM, and HIGH while retaining CRITICAL. Revision `b2c3d4e5f6a7` made parties, amounts, route labels, and bridge association nullable.

Revision `c3d4e5f6a7b8` introduced the asset columns and allowed unknown uptime. The asset backfill assigned QIE only to legacy rows whose source label was `QIE Native Transfer` and whose sender was known. This restriction prevents an unknown historical unit from increasing the reported native volume.

## 4.3 Data Flow Diagrams

The context diagram identifies the information exchanged across the product boundary. The Level 1 diagram follows the same exchanges through the six processes defined in Table 2.3. The data stores identify logical groups of information that the relational schema supports.

### 4.3.1 Level 0 Context Diagram

Figure 4.3 represents ValiGuard AI as a single process. It identifies the settings, network observations, and analytical queries that enter the system and the results that leave it.

```mermaid
flowchart LR
    O["Validator operator"] -->|Host and network settings| V(["0. ValiGuard AI"])
    V -->|Deployment and sync status| O
    V -->|Peer and RPC requests| Q["QIE mainnet"]
    Q -->|Chain data and pending and confirmed transactions| V
    A["Security analyst"] -->|Dashboard and history queries| V
    V -->|Live risk feed and bridge charts| A
    V -->|Immediate alert and severity| A
    V -->|Past alerts and explanations| A
```

*Figure 4.3: Level 0 data flow diagram of ValiGuard AI*

The operator receives the deployment result from the same system that subsequently observes the mainnet. Requests to QIE obtain synchronization evidence and live data. The analyst can receive a notification independently of a history request. A history request reads evidence that the system retained from an earlier decision.

### 4.3.2 Level 1 Data Flow Diagram

Figure 4.4 assigns one process to each functional requirement. The numbers identify the six proposal items. The diagram separates the records used for statistical comparison from the records used to explain a flag.

```mermaid
flowchart TB
    O["Validator operator"] -->|Host and network settings| P1(["1. Deploy and synchronize node"])
    P1 -->|Deployment and sync status| O
    P1 -->|Peer requests| Q["QIE mainnet"]
    Q -->|Chain data| P1
    P1 -->|Node endpoint| P2(["2. Ingest mainnet transactions"])
    P2 -->|RPC requests| Q
    Q -->|Mempool and confirmed transactions| P2
    P2 -->|Observed movements| D1[("D1. Transactions")]
    P2 -->|Current observation| P3(["3. Score historical deviation"])
    D1 -->|Earlier observations| P3
    P3 -->|Score and context| D2[("D2. Assessments")]
    P3 -->|Risk score| P4(["4. Classify and notify"])
    P4 -->|Flag and trigger| D3[("D3. Alert history")]
    P4 -->|Immediate alert and severity| A["Security analyst"]
    D1 -->|Transactions and bridge activity| P5(["5. Visualize activity"])
    D2 -->|Risk levels| P5
    A -->|Dashboard query| P5
    P5 -->|Live risk feed and bridge charts| A
    A -->|History query| P6(["6. Retrieve and explain flags"])
    D3 -->|Matching events| P6
    D2 -->|Decision evidence| P6
    D1 -->|Transaction context| P6
    P6 -->|Past alerts and explanations| A
```

*Figure 4.4: Level 1 data flows for the six proposal functions*

The ingestion process supplies a current observation and maintains a record of earlier activity. The engine compares the observation with the appropriate history. A qualifying score produces an alert whose original context remains available after subsequent assessments. The dashboard reads both transaction and assessment data. Historical retrieval joins those records with the relevant alert.

The stores in Figure 4.4 describe logical data flows. In the physical implementation, the application can commit related rows together. For example, trigger evidence associated with a detection helps explain the alert to which it refers. The apparent separation of D2 and D3 does not require an intermediate commit or a second database.

The chain loop matches Tendermint `block_results`, Ethermint events, and `eth_getTransactionReceipt` responses. It can use `tx_search` to reconcile pending EVM hashes and `eth_getTransactionByHash` to recover the corresponding transaction. These lookups precede the serialized identity check. A slow response therefore need not hold the worker’s write lock throughout a network request.

When a receipt client is available, two incomplete attempts can defer the EVM block. On the third attempt the worker can preserve unresolved movements as pending and progress beyond the height. A later reconciliation pass checks up to 25 recent pending EVM candidates. These bounds prevent one missing receipt from indefinitely delaying all subsequent observations. They also mean that the age and size of a pending backlog matter when evaluating coverage.

## 4.4 Class Diagram

Figure 4.5 assigns responsibilities to the principal Python classes and identifies the relationships between the persistent entities. The diagram shows selected public operations. Module-level functions remain outside the class interfaces.

```mermaid
classDiagram
    class QIESetupManager {
        +resolve_target()
        +run_full_setup()
        +check_local_sync()
        +check_remote_sync()
    }
    class QIENodeManager {
        +rpc_call()
        +evm_rpc_call()
        +check_node_health()
        +wait_for_sync()
    }
    class IngestionWorker {
        +run()
        +poll_once()
        +process_raw_transaction()
        +recover_unscored_transactions()
    }
    class DatabaseManager {
        +get_session()
    }
    class AnomalyModel {
        +score(transaction)
        +hydrate_from_transactions()
        +is_loaded()
    }
    class FeatureExtractor {
        +extract_features()
        +compare_volume()
    }
    class BaseAnomalyDetector {
        +load()
        +predict_raw()
        +get_metadata()
    }
    class WalletWatchlist {
        +match_transaction()
    }
    class SocketManager {
        +emit_transaction()
        +emit_alert()
    }
    QIESetupManager ..> QIENodeManager : verifies
    IngestionWorker --> QIENodeManager : polls
    IngestionWorker --> DatabaseManager : uses
    IngestionWorker --> AnomalyModel : evaluates
    IngestionWorker ..> SocketManager : notifies
    AnomalyModel --> FeatureExtractor : selects
    AnomalyModel --> WalletWatchlist : checks
    AnomalyModel --> BaseAnomalyDetector : invokes
    BaseAnomalyDetector <|-- IsolationForestDetector
    BaseAnomalyDetector <|-- GraphDetectorAdapter
    DatabaseManager ..> Bridge : maps
    DatabaseManager ..> Validator : maps
    DatabaseManager ..> Transaction : maps
    DatabaseManager ..> AnomalyDetection : maps
    DatabaseManager ..> Alert : maps
    Bridge "0..1" -- "0..*" Transaction : identifies
    Transaction "1" -- "0..*" AnomalyDetection : has
    Transaction "1" -- "0..*" Alert : has
```

*Figure 4.5: Class responsibilities and persistent associations*

The setup manager and worker both depend on `QIENodeManager`. The model delegates feature extraction to an asset-specific extractor and inference to a registered detector. The worker acquires a session from `DatabaseManager`. The callback dependency on `SocketManager` applies after a successful write. The entity associations use the same multiplicities as the relational model.

The module `backend/core/scoring.py` supplies `score_and_persist_transaction` and `automatic_alert_for`. The former accepts movement fields, an anomaly model, and a caller-owned session. The latter locates a report associated with an existing detection. Their placement allows the worker and Flask routes to share the policy without making an ORM entity responsible for network delivery.

The worker’s `run` method starts enabled readers. The `poll_once` method samples the configured inputs synchronously for direct callers. A test using a single pass can establish that a source is called and its result is decoded. A separate concurrency test is necessary to establish that a delayed chain loop leaves the pending path responsive.

## 4.5 Activity Diagrams

The activity diagrams describe the decisions that determine whether each proposal function reaches its intended result. The diagrams show the full deployment path, continuous monitoring, and the responses to incomplete evidence. The accompanying algorithms and operating parameters describe the reference implementation.

### 4.5.1 AD-01: Automated Node Orchestration Module

Figure 4.6 shows how the Python scripts carry a full installation through to verified node synchronization. The native Linux path illustrates the deployment steps on a supported host.

```mermaid
flowchart TB
    A([Invoke Python scripts]) --> B[Resolve host and QIE settings]
    B --> C{Host checks pass?}
    C -->|No| X([Deployment incomplete])
    C -->|Yes| D[Install or locate qied]
    D --> E[Initialize node home, genesis and peers]
    E --> F{Configuration and startup succeed?}
    F -->|No| X
    F -->|Yes| G[Begin synchronization with QIE peers]
    G --> H[Read local height and sync indicator]
    H --> I{Synchronization verified?}
    I -->|Yes| Y([Node deployed and synchronized])
    I -->|No| J{Checks remaining?}
    J -->|Yes| K[Wait for the next check]
    K --> H
    J -->|No| Z([Synchronization unverified])
```

*Figure 4.6: AD-01: Automated Node Orchestration Module*

The installation script checks the host before downloading or configuring the daemon. The daemon synchronizes its local state with network peers. The script observes progress through the local endpoint. An exhausted verification period indicates that the script could not establish readiness within the available time. The daemon may still be processing blocks.

**Host preparation.** The native installer checks for at least two processor cores, 4 GiB of memory, and 100 GiB of free disk space. Passing these checks permits the installer to proceed. A running node can still experience storage or network delays during synchronization. The test records the host values and the synchronization outcome separately.

An explicit target takes precedence. Automatic selection chooses local installation on Linux. On other hosts, a configured external endpoint takes priority. Otherwise, the resolver tries Docker, then WSL on Windows, and finally remote verification. A dry run identifies this choice before native resource checks or installation. The operator can therefore inspect an automatic selection without treating the preview as evidence that the binary works.

Native preparation writes the node configuration and initializes genesis. Docker preparation generates the Dockerfile and Compose configuration. WSL startup checks for the initialized binary and node home. Local verification targets loopback even if the monitoring gateway points elsewhere. The default setup wait permits 12 attempts at five-second intervals. A remote check without waiting still performs a single probe.

**Endpoint selection.** A monitoring service may use an already synchronized provider while the new installation is still catching up. For a full deployment test, the local RPC address, reported network, observed height, and synchronization flag belong to the same node. If the monitoring gateway answers in place of the local process, a successful response cannot establish that deployment has completed.

### 4.5.2 AD-02: Real-Time Data Ingestion Pipeline

Figure 4.7 illustrates simultaneous monitoring of the QIE mempool and the standard RPC interfaces. Both paths remain active across successive observations.

```mermaid
flowchart TB
    A([Connect to QIE mainnet]) --> B[Run continuous independent readers]
    B --> C[Read the mempool]
    B --> D[Request blocks and receipts through RPC]
    C --> E{Pending entry available?}
    E -->|No| C
    E -->|Yes| F[Decode pending transaction]
    D --> G{New block data available?}
    G -->|No| D
    G -->|Yes| H[Decode included transactions and outcomes]
    F --> I[Match each parent and movement]
    H --> I
    I --> J{Matching observation exists?}
    J -->|Yes| K[Reconcile stronger evidence]
    J -->|No| L[Record first observation]
    K --> M[Supply transaction for assessment]
    L --> M
    M --> N([End one observation cycle])
```

*Figure 4.7: AD-02: Real-Time Data Ingestion Pipeline*

The two readers advance independently. A pending transaction can be assessed before the next block arrives. Receipt data can establish that an earlier observation succeeded or failed. The worker also accepts a first observation from a block when the mempool did not expose that transaction. Completion of one observation leaves the readers active.

Each stream repeats independently. A proposed height can occur on an EVM pending object. A real block hash or a block number accompanied by a transaction index establishes inclusion for filtering purposes. If the primary read yields no eligible entries, the worker inspects the pending part of `txpool_content`. Overlapping explorer pages are processed from the oldest entry in the fetched snapshot to the newest.

The opaque Tendermint path derives a SHA-256 identity from raw transaction bytes. A successful EVM receipt may add several ERC-20 `Transfer` events (Vogelsteller & Buterin, 2015). The decoder checks event structure, contract, parent association, removal status, and repeated log indexes. It retrieves symbols and decimals through `eth_call` when possible. A native payment keeps its own amount even if the token metadata request fails.

**Unit conversion.** Let $r$ denote the integer quantity reported by a provider and let $d$ denote the established number of decimal places. The decoder uses equation (4.1) to obtain the display quantity $v$.

$$
v = \frac{r}{10^d} \qquad (4.1)
$$

For native QIE, the scale has 18 decimal places. For a token with six decimal places, a raw quantity of 2,500,000 represents 2.5 token units. Assigning the native scale to this token would drastically understate the quantity. The implementation uses floating-point storage for analytical values, which limits the exact reproduction of very large base-unit integers. An audit that requires full integer precision must consult the original chain evidence.

An EVM movement uses a lowercased parent hash. Additional token movements receive `#logN` for a decimal log index or `#ttN` for an ordinal when the index is absent. Additional messages can receive `#msgN`. A token that originally occupied the bare hash can move to a suffix when a later source establishes native value. The stable primary key preserves dependent rows. The worker aligns the in-memory key only after the database accepts the change.

**Continuity of observation.** An empty result from a supported pending method describes a completed read. A timeout, unsupported method, or response containing only included transactions has different evidentiary value. An evaluator compares the provider status with the arrival times of pending and confirmed observations. Counting requests alone would conceal a reader that repeatedly returns unusable data.

**Reconciliation example.** Two providers can return a native amount and two token logs for the same parent in different orders. The monitor first identifies the parent and then determines which transfer each record represents. A second log with the same amount and recipient can be a distinct payment. Comparing log positions preserves both transfers while preventing a repeated observation of either log from increasing the count.

### 4.5.3 AD-03: AI-Powered Anomaly Scoring Engine

Figure 4.8 shows the scoring path for each ingested transaction. The engine measures deviation against earlier activity, then converts the model result to a bounded score.

```mermaid
flowchart TB
    A([Receive an ingested transaction]) --> B[Identify the movement and its asset]
    B --> C[Select historical observations]
    C --> D[Compute statistical and temporal features]
    D --> E{Model result available?}
    E -->|No| F[Retain the unscored observation]
    F --> G[Retry after recovery]
    G --> C
    E -->|Yes| H[Apply the score transformation]
    H --> I[Constrain the result to 0 through 100]
    I --> J[Retain score and historical context]
    J --> K{More movements in this transaction?}
    K -->|Yes| B
    K -->|No| L([All movements assessed])
```

*Figure 4.8: AD-03: AI-Powered Anomaly Scoring Engine*

The scoring path uses the earlier sample before incorporating the current amount into history. For a parent with several transfers, each movement receives a separate comparison. The implementation stores movement scores. It does not define a single aggregate score for a parent with several movements. An evaluation of transaction coverage must therefore account for every movement associated with each parent.

The extractor partitions observations by lowercased asset address or native symbol. Its default bounded histories hold up to 1,000 entries. A short history can still support a human-readable median even though the model uses logarithmic scaling. The six ordered inputs are `value_normalized`, `frequency_deviation`, `hour_sin`, `hour_cos`, `day_sin`, and `day_cos`. The watchlist and traffic factor influence later decisions outside this six-element vector.

**Amount feature.** Let $n$ be the number of eligible positive amounts, $v$ the current positive quantity, and $p$ the configured percentile of that sample. The default percentile is the 95th. Equation (4.2) defines the detector input $x_v$ for a positive transfer.

$$
x_v = \begin{cases}
\min(\ln(1+v)/20,1) & n<10 \\
\min(v/p,2) & n\geq 10
\end{cases} \qquad (4.2)
$$

When the amount is missing or nonpositive, the numerical feature takes the value zero. A separate availability indicator distinguishes the two cases. For inspection, the saved `volume_comparison` uses a median with one to nine observations and the configured percentile thereafter. For prior values of 2, 4, and 6 units, an amount of 12 units is three times the median. The corresponding model input is approximately 0.128. The displayed ratio and the feature serve different purposes.

**Sender cadence.** The extractor examines up to 24 hours of activity and counts recent observations for the sender over five minutes. Let $s$ include the current observation exactly once, and let $e$ be the expected five-minute count derived from earlier activity, with a minimum of one. In the regular comparison branch, equation (4.3) gives the bounded sender deviation $x_f$.

$$
x_f = \min(10,\max(-1,s/e-1)) \qquad (4.3)
$$

An unknown sender or fewer than five history entries gives a neutral feature. If eligible history exists but the sender has no prior activity in either interval, the implementation can return a deviation of negative one. Where enough earlier data exists, the expected count uses the sender’s earlier count divided by the number of five-minute intervals before the recent window. A large steady sender can therefore differ from a previously quiet sender with the same current count.

**Cyclic time.** Let $h$ be the UTC hour including the minute fraction, and let $w$ be the weekday index with Monday as zero. Equation (4.4) encodes a periodic value $t$ with period $P$. The extractor applies it once to the hour with period 24 and once to the weekday with period seven.

$$
g(t,P)=\left(\sin(2\pi t/P),\cos(2\pi t/P)\right) \qquad (4.4)
$$

The two coordinates place times on either side of midnight near one another. A single linear hour feature would instead separate 23 and 0 by most of the numerical range. The stored coordinates preserve the time used for inference even when a later settlement observation updates the movement timestamp.

Recovery operates on persisted observations, so an interruption need not destroy the evidence of a transfer. The scheduled pass checks up to 50 unscored rows at roughly 30-second intervals when the detector is loaded. The worker method also accepts a separate limit for direct callers. A delayed inference can use a different available history, which makes the stored sample count and model version important to later interpretation.

**Conversion from the forest decision.** The default detector returns a decision value $d$. For this detector, equation (4.5) specifies the base risk $b$ before traffic scaling. A registered adapter can instead provide its own bounded base risk.

$$
b(d)=\begin{cases}
\operatorname{round}(35(1-\min(1,d/0.25))) & d\geq0 \\
\operatorname{round}(40+60\min(1,|d|/0.35)) & d<0
\end{cases} \qquad (4.5)
$$

The wrapper compares recent traffic with a rolling rate. Insufficient history gives a neutral factor. For a nonnegative traffic ratio $r$, equation (4.6) gives the adjustment $a$ before rounding the factor to three decimal places.

$$
a(r)=\begin{cases}
0.90+0.20r & r<0.5 \\
1 & 0.5\leq r<1.5 \\
\min(1.15,1+0.05(r-1)) & r\geq1.5
\end{cases} \qquad (4.6)
$$

The wrapper rounds the product of base risk and traffic factor, confines it to the supported interval, and caps a default inlier at 39 before applying additional evidence. An explicit nonpositive amount without a watchlist match limits the score to 25. A missing amount is exempt from this rule. The model can still use sender and temporal evidence when the quantity is unknown.

A positive transfer of at least 100 asset units receives a minimum score of 80 if its normalized value reaches two. A second route to the same minimum requires at least five prior positive values, a historical maximum of at least one unit, and an amount at least ten times that maximum. A watchlist match raises the minimum score to 85 and the minimum reported confidence to 90. The wrapper confines the final integer to the interval from 0 to 100.

For example, a default decision of negative 0.175 yields a base score of 70. A traffic ratio of two applies a factor of 1.05. Rounding the product yields 74, which is High. If a wallet matches the watchlist, the final score becomes at least 85 and enters the Critical tier. The numerical result is a priority measure. A score of 85 does not establish an 85 percent probability of malicious intent.

**Coverage and baseline availability.** A list of valid scores proves that those particular observations were assessed. It cannot establish that every ingested transaction was processed. The evaluator starts with an independent inventory of the ingested transactions, expands their movement identifiers, and checks the matching detections. A missing score and a provisional score based on sparse history represent different limitations. The first lacks a numerical result. The second lacks adequate historical evidence for evaluating deviation.

### 4.5.4 AD-04: Real-Time Alerting Mechanism

Figure 4.9 traces a new score through the three alert thresholds and the immediate notification path. The numerical boundaries are parameters of the reference implementation.

```mermaid
flowchart TB
    A([Monitor transaction scores]) --> B{Valid score available?}
    B -->|No| C([Await assessment])
    B -->|Yes| D{Score at least 80?}
    D -->|Yes| E[Label Critical]
    D -->|No| F{Score at least 60?}
    F -->|Yes| G[Label High]
    F -->|No| H{Score at least 40?}
    H -->|Yes| I[Label Medium]
    H -->|No| J([No qualifying breach])
    E --> K[Associate alert with transaction and reason]
    G --> K
    I --> K
    K --> L{Commit succeeds?}
    L -->|No| M([No committed alert])
    L -->|Yes| N[Immediately emit labeled notification]
    N --> O([Continue monitoring])
```

*Figure 4.9: AD-04: Real-Time Alerting Mechanism*

For a new breach, the highest satisfied threshold determines the label. A score of 80 produces a Critical alert, 60 produces a High alert, and 40 produces a Medium alert. A score of 39 is below the notification threshold. The alert and its explanation are committed together so that a recipient can query the evidence as soon as the notification arrives.

The descending comparisons assign a value at a boundary to the higher tier. Because the classifier serves worker and API callers, test doubles can supply fractional values immediately below a boundary even though the production wrapper emits integers. A display label such as Normal represents the Low interval. An unavailable result takes a different path and never enters the numerical scale.

The scorer first checks the stored `automatic_alert_id`. For older records, the trigger evidence must identify one report unambiguously. A coincidentally similar manual message cannot justify replacing several possible reports. A falling score closes an identifiable open automatic report below 40. The current detection can therefore be Low while the historical report retains its last qualifying tier.

Committed movement changes can generate `new_transaction`, and qualifying assessments can also produce `new_anomaly`. Alert creation or change uses `new_alert`, while closure uses `alert_resolved`. The status broadcaster supplies `node_status` independently. Webhook transmission has a five-second timeout and does not hold the database transaction open. A notification failure therefore requires delivery investigation without reversing the underlying review decision.

**Reassessment and delivery.** The first qualifying score identifies the original reason for opening an alert. A later qualifying score can change the current tier of an open record. In an evaluation, a duplicate copy of a previously delivered message cannot demonstrate notification of the later decision. Correlating the alert identifier, tier, and decision time distinguishes the observations. A test of a fresh breach starts with a transaction that has no earlier alert.

### 4.5.5 AD-05: Unified Dashboard Visualization

Figure 4.10 describes the two views that the dashboard refreshes during a live session. The transaction list shows individual risk levels, and the charts show bridge activity across the selected interval.

```mermaid
flowchart TB
    A([Open the dashboard]) --> B[Load recent transactions and traffic data]
    B --> C[Render the transaction feed]
    C --> D{Risk score available?}
    D -->|Yes| E[Apply risk color and label to each scored entry]
    D -->|No| F[Identify entries awaiting assessment]
    E --> G[Draw charts of overall bridge traffic]
    F --> G
    G --> H{Session active?}
    H -->|No| I([End session])
    H -->|Yes| J[Receive updates or refresh the data]
    J --> K[Merge entries and refresh traffic totals]
    K --> C
```

*Figure 4.10: AD-05: Unified Dashboard Visualization*

The browser combines a recent page of transactions with subsequent changes. A matching identifier updates an existing row. A new transaction can displace an older entry from the visible page. The charts use server aggregates across the relevant interval, so their totals do not depend on the number of rows that fit on the screen.

When the analyst pauses the display, a snapshot preserves the visible selection while traffic continues to arrive. An update for an existing ID can change its status without becoming a second movement. The drawer asks for `transaction_id` and `limit=1` so that the selected evidence remains independent of the current page order. The copy control returns the parent blockchain hash. The alert lookup deliberately uses the more specific movement ID.

Each daily bucket in the seven-day series counts distinct parent hashes as `tx_count` and movement rows as `total_transactions`. The `total_volume` field concerns observed native QIE. The `bridge_volume` field additionally requires confirmation and bridge attribution through a linked bridge, a configured or registered contract party, or a normalized IBC route. The risk distribution uses detection time. It can therefore change on a different day from the original observation.

**Analytical denominators.** Let $L$ denote the number of Low records and $S$ the number of scored records in the same population. When $S$ is positive, equation (4.7) defines the low-risk share shown for that population.

$$
P_{\mathrm{low}}=100\,\frac{L}{S} \qquad (4.7)
$$

If eight of ten scored records are Low and another five observations lack a score, the low-risk share is 80 percent. The five missing assessments belong in a separate count. The recent open-anomaly measure counts distinct currently flagged movements with at least one unresolved Medium, High, or Critical anomaly report created in the preceding 24 hours. Two qualifying reports on one movement contribute one to that count.

**Checking a live chart.** Consider a day with two confirmed bridge payments of 3 QIE and 5 QIE. A third pending payment of 7 QIE arrives twice. The distinct transaction count can increase once while the confirmed bridge amount remains 8 QIE. If execution later succeeds and bridge attribution is established, the confirmed amount becomes 15 QIE. A graph that reaches 22 QIE in this example has counted the repeated payment twice.

**Interpreting risk colors.** A test can hold the movement ID constant and change its returned tier. The reviewer compares the displayed color and text with the tier in the response. When the result is unavailable, the display distinguishes missing evidence from a measured Low value. The same check after a page refresh helps reveal a difference between the event handler and the initial query.

### 4.5.6 AD-06: Historical Analysis and Auditing

Figure 4.11 traces a flagged event from its original storage to a later query. The retained reason belongs to the flagging decision, even when the latest model assessment has changed.

```mermaid
flowchart TB
    A([Transaction flagged]) --> B[Associate event with its original explanation]
    B --> C[Retain the flagged event in the database]
    C --> D[Receive a historical query]
    D --> E[Search matching alerts]
    E --> F{Query succeeds?}
    F -->|No| G([Retrieval unavailable])
    F -->|Yes| H{Matching events?}
    H -->|No| I([Display an empty result])
    H -->|Yes| J[Select an alert and its transaction]
    J --> K{Original reason available?}
    K -->|No| L([Identify incomplete evidence])
    K -->|Yes| M[Display transaction and original reasoning]
    M --> N([Review historical evidence])
```

*Figure 4.11: AD-06: Historical Analysis and Auditing*

The event enters the database when the alerting process commits its result. A later query can find the event independently of the live delivery channel. If several transfers share a parent, the alert’s movement identifier selects the relevant transfer. The analyst can inspect the original comparison and decide whether the evidence justifies further investigation.

The trigger captures the first qualifying reason, score, and severity. The current assessment records the latest model output, including confidence and version. The feature document can also retain a token log index, the reference sample, the traffic adjustment, a watchlist match, and a rescore count. The status history records observed changes only. These fields support comparison of two decisions without implying a complete archive of every historical feature vector.

Exact `alert_id` and `transaction_id` values must be positive integers below $2^{63}$. A partial `tx_hash` match ignores case. Creation dates accept ISO 8601 values and normalize explicit offsets to UTC. A date-only upper bound includes the entire specified day. The service sorts first by descending `created_at` and then by descending `id`. Its default limit is 50, its permitted range is 1 to 100, and the offset must be nonnegative.

**Audit procedure.** A time filter on the alert creation date can exclude a transaction observed on the preceding day. An analyst investigating a delayed assessment first checks the observation time, then the time of the alert, and then the evidence stored with that alert. A second query by alert identifier removes ambiguity about which event a date range selected.

**Context of a volume spike.** A statement that volume increased tenfold requires a comparable quantity, a reference value, and the unit of comparison. A ratio based on a previous maximum differs from one based on a median. The reviewer checks the method recorded for the decision. If the reference quantity is absent or zero, a numerical ratio cannot be reconstructed from that evidence.

## 4.6 Sequence Diagrams

The sequence diagrams identify when an observation becomes available to the next participant. The interactions distinguish a synchronization check from a successful start, an assessment from a persisted alert, and a committed record from a notification that has reached its recipient.

### 4.6.1 SD-01: Automated Node Orchestration Module

Figure 4.12 follows a deployment request from the operator to the local node. The sequence shows how automated synchronization depends on a successful startup.

```mermaid
sequenceDiagram
    actor O as Operator
    participant S as Python setup
    participant H as Host
    participant N as QIE node
    participant Q as QIE peers
    O->>S: Run full deployment
    S->>H: Check resources and client
    H-->>S: Host readiness
    alt Host is ready
        S->>H: Install and configure qied
        H->>N: Start the configured node
        N->>Q: Request chain data
        Q-->>N: Supply blocks
        loop Until synchronized or checks exhausted
            S->>N: Read local height and sync flag
            N-->>S: Report current state
        end
        S-->>O: Return synchronization outcome
    else Host cannot proceed
        S-->>O: Identify failed prerequisite
    end
```

*Figure 4.12: SD-01: Automated Node Orchestration Module*

The Python utility initiates synchronization by starting a configured daemon with access to peers. The block exchange proceeds independently of the status requests. The setup manager interprets the local response after each check. If the check interval ends first, the operator has an incomplete verification result.

The setup manager resolves the requested target before it contacts a binary source. A preview ends after resolution. In a native run, the resource result gates the binary request. This ordering lets a test verify the absence of installation calls as well as the text of a failed report.

The runtime participates only in a self-hosted deployment. When a bounded wait is requested, the node manager repeats the status exchange until synchronization is verified or the attempt budget is exhausted. A remote endpoint cannot supply the missing startup result of a local process.

**Interpreting a retry.** A test node can return a rising sequence of heights while its synchronization flag continues to indicate that it is catching up. A final response with the same height and a completed synchronization indicator changes the deployment outcome. A test that compares only successive heights would fail to distinguish these cases.

### 4.6.2 SD-02: Real-Time Data Ingestion Pipeline

Figure 4.13 shows the pending reader and the block reader working in parallel. A transaction may first appear in either branch.

```mermaid
sequenceDiagram
    participant M as QIE mempool
    participant R as QIE RPC
    participant W as Ingestion worker
    participant D as Movement store
    participant S as Scorer
    par Pending loop
        W->>M: Read pending transactions
        M-->>W: Pending observations
    and Chain loop
        W->>R: Read blocks and execution results
        R-->>W: Transactions and receipts
    end
    loop For each available observation
        W->>W: Decode and identify movements
        W->>D: Look up parent and movement keys
        D-->>W: Prior evidence if present
        W->>W: Reconcile execution and amount
        W->>S: Supply current observation
        S-->>W: Staged assessment or unscored record
        W->>D: Commit associated changes
        D-->>W: Accepted identity
    end
```

*Figure 4.13: SD-02: Real-Time Data Ingestion Pipeline*

The parallel region represents independent recurring readers. The worker handles each available result as it arrives. A pending read can supply an observation while the block reader is waiting for receipts. The database lookup establishes whether the new evidence describes an existing movement or another transfer within the same parent.

A worker launch creates independent pending readers. The chain loop uses the last completed height for a given database and chain. A restart resumes at the following height. An interrupted height may be read again, which makes the movement-level duplicate check essential.

The decoder evaluates the receipt outcome before expanding token logs. The inner loop operates on eligible transfer events, so repeated or removed entries do not generate additional movements. Missing precision affects only the relevant quantity. Other transfers from the same parent remain usable.

The worker invokes the scorer inside its own session. This lets the key change, any new native payment, and dependent evidence succeed together. A rollback prevents the event callback and the post-commit history rename. The sequence concerns ordering inside one worker and does not imply a distributed lock.

**Evidence of continuity.** A controlled test delays a block response while the mempool continues to return newly identified transactions. The arrival time of each pending observation is compared with the start and end of the delay. Pending records accepted during the interval provide direct evidence of independent progress. Merely observing two active worker threads would give weaker evidence.

### 4.6.3 SD-03: AI-Powered Anomaly Scoring Engine

Figure 4.14 orders the historical lookup, feature calculation, inference, and return of the bounded risk score.

```mermaid
sequenceDiagram
    participant W as Worker
    participant S as Scorer
    participant H as Asset history
    participant M as ML detector
    participant D as Data store
    loop For every ingested transaction and movement
        W->>S: Supply current transaction evidence
        S->>H: Select prior comparable activity
        H-->>S: Reference and deviation features
        S->>M: Evaluate the feature vector
        alt Inference succeeds
            M-->>S: Return decision value
            S->>S: Compute risk within 0 to 100
            S->>D: Stage score and evidence
            S-->>W: Return assessment
        else Inference unavailable
            M-->>S: No usable result
            S->>D: Stage observation without a score
            S-->>W: Identify outstanding assessment
        end
    end
```

*Figure 4.14: SD-03: AI-Powered Anomaly Scoring Engine*

The scoring service obtains a historical comparison before asking the model for a decision. The model supplies a decision value, and the wrapper produces the score used by the alert policy. If the detector is unavailable, the worker can preserve the observation in the same database session. Recovery begins from that retained evidence.

Snapshotting the prior amounts prevents the transfer from increasing its own reference value. The frequency calculation removes an earlier representation of the same hash, then counts the current observation once in the recent sender window. The two operations serve different statistical purposes.

The original request can finish with a retained observation and no detection. A later recovery cycle revisits the stored row through the same evaluator. The client must distinguish the original observation time, execution outcome, and time at which a score became available.

**Evaluating the sequence.** A replay can supply observations in an order that differs from their blockchain timestamps. The evaluator records the timestamp of the transaction, the comparison interval, and the sample count used in the scoring call. Including a later transaction in an earlier reference sample would give the detector information that was unavailable at the time under examination.

### 4.6.4 SD-04: Real-Time Alerting Mechanism

Figure 4.15 follows the first threshold breach for a transaction from the score comparison to receipt of a labeled notification.

```mermaid
sequenceDiagram
    participant S as Scorer
    participant W as Worker
    participant P as Severity policy
    participant D as Database
    participant E as Event service
    actor A as Analyst
    W->>S: Process observation
    S->>P: Evaluate a valid score
    P-->>S: Return classification
    alt Medium or High or Critical
        S->>D: Stage alert and original reason
        D-->>S: Return alert identity
        S-->>W: Return staged result
        W->>D: Commit changes
        alt Commit succeeds
            D-->>W: Confirm write
            W->>E: Dispatch alert immediately
            E-->>A: Send immediate labeled alert
        else Write fails
            D-->>W: Report rollback
        end
    else Below the threshold
        S->>D: Stage assessment alone
        S-->>W: Return nonqualifying result
        W->>D: Commit assessment
    end
```

*Figure 4.15: SD-04: Real-Time Alerting Mechanism*

The first decision identifies a qualifying score. The second establishes whether the alert has a durable identity that the recipient can query. The caller invokes the event service following a successful commit. There is no scheduled history poll between the successful write and the notification request.

The caller first obtains the severity string and then checks whether that tier belongs to the actionable set. This sequence keeps the stored classification consistent with the flag used for filtering. It starts only after inference has produced a valid numerical result.

The sequence shows the scoring operation together with its caller’s commit callback. A report can be updated only when its ownership is established. If the alert has been resolved, the scorer can still refresh the detection without creating another automatic investigation.

Before sending to the protected room, the manager checks for expired sessions. The callback can separately dispatch an HTTP notification. Reconnection restores eligibility for future events. The browser requests current records to account for any interval during which no messages arrived.

**Delivery measurement.** When event emission and display occur on different machines, a difference between their clocks can distort the measured delay. A controlled run records the clock source for each timestamp or uses a single observing test harness. The test correlates the receiving event with the stored identifier so that an unrelated alert cannot satisfy the delivery check.

### 4.6.5 SD-05: Unified Dashboard Visualization

Figure 4.16 shows how the browser initializes the live display and updates it as new transaction and bridge data arrive.

```mermaid
sequenceDiagram
    actor A as Analyst
    participant B as Dashboard
    participant R as Query API
    participant E as Event service
    A->>B: Open live dashboard
    B->>E: Subscribe to live updates
    B->>R: Request recent transactions
    R-->>B: Return entries and risk levels
    B->>R: Request bridge traffic totals
    R-->>B: Return chart series
    B-->>A: Display color-coded feed and charts
    loop While monitoring
        E-->>B: Supply transaction or risk update
        B->>B: Match entry and apply risk color
        B->>R: Refresh traffic data
        R-->>B: Return updated series
        B-->>A: Refresh feed and charts
    end
```

*Figure 4.16: SD-05: Unified Dashboard Visualization*

The initial requests establish the visible page and chart window. Event messages can change an individual row before the next aggregate refresh. The sequence represents a refresh cycle and does not imply that every individual event causes a separate chart request. The observer measures when each view reflects the same underlying change.

The console preserves the visible list independently of the current collection. A detail request still reads durable evidence by ID and can therefore reveal a later assessment than the frozen row. Resuming refreshes the list so that the operator can reconcile the two views.

The API returns aggregates computed over stored records. The timing panel uses valid events observed in the current browser session. A reviewer can therefore retrieve a week of historical activity immediately after login and still have no evidence about the current inference latency.

**Testing presentation delay.** For an observed bridge payment, the reviewer records the time of the committed change, the first visible feed update, and the first chart refresh that includes it. The intervals answer different questions. A fast list update cannot establish the refresh time of an aggregate query. The chart comparison also requires a transaction eligible for the displayed measure.

### 4.6.6 SD-06: Historical Analysis and Auditing

Figure 4.17 shows how a historical query links an alert to the transaction evidence that explains the original decision.

```mermaid
sequenceDiagram
    actor A as Auditor
    participant B as History view
    participant R as Alert API
    participant D as Database
    A->>B: Enter alert search criteria
    B->>R: Submit query
    R->>D: Select matching retained alerts
    D-->>R: Return matches and total
    alt One or more matches
        R->>D: Obtain movements and trigger context
        D-->>R: Return original and current evidence
        R-->>B: Provide events with explanations
        A->>B: Select a flagged transaction
        B-->>A: Present reason and historical comparison
    else No matching alerts
        R-->>B: Return empty page
        B-->>A: Show no matching events
    end
```

*Figure 4.17: SD-06: Historical Analysis and Auditing*

The query begins with alert selection. The movement and its detection provide context for each matching record. The ordered messages express the logical lookup. A relational implementation can retrieve the associated records in a joined query. The result remains useful after the live session that received the notification has ended.

For an exact movement query, several reports may be valid results. The service determines the origin of each record and returns the original reason separately from the latest assessment. The console can display an empty page as a completed search because the request itself succeeded.

**Relationship to the original write.** The trigger captured when the alert first qualified is the basis of the audit. An assessor can create a controlled example, change the model result, and then retrieve the same alert from another session. If the display replaces the original explanation with the new one, it has lost the historical context even though the query returns the expected record count.

**Interpreting an empty search.** An offset beyond the last available match can produce an empty page while the total remains positive. The first follow-up is to examine the returned total and repeat the request from the beginning of the result set. A failed request provides no equivalent evidence about the contents of storage.

## 4.7 Collaboration Diagrams

The collaboration diagrams identify the objects that exchange information for each function. Message numbers indicate the order of interactions in one representative execution. The activity and sequence diagrams describe the alternative outcomes when a participant cannot complete its part.

### 4.7.1 CD-01: Automated Node Orchestration Module

Figure 4.18 assigns deployment decisions to the Python setup manager and chain synchronization to the configured node.

```mermaid
flowchart TB
    O["Validator operator"] -->|1. Run deployment scripts| S["Setup manager"]
    S -->|2. Check and prepare host| H["Host runtime"]
    H -->|3. Start configured daemon| N["QIE validator node"]
    N -->|4. Exchange chain data| Q["QIE peers"]
    S -->|5. Request verification| M["Node manager"]
    M -->|6. Read synchronization state| N
    N -->|7. Report progress| M
    M -->|8. Return result| S
    S -->|9. Report deployment outcome| O
```

*Figure 4.18: CD-01: Automated Node Orchestration Module*

The runtime controls startup, and the node exchanges blocks with peers. The setup manager delegates the interpretation of the status response to the node manager. Messages 6 and 7 can repeat as synchronization progresses. The operator receives the final outcome from the script that initiated the deployment.

The host runtime supplies resource facts and runs the selected binary. The binary source supplies an artifact only for an eligible installation. Neither collaborator determines whether an external monitoring endpoint should be treated as a deployment target.

The setup manager translates operator intent into deployment choices. The node manager understands provider responses. This division permits the same health interpretation for a remote check and a local check while keeping endpoint selection explicit.

**Responsibility for failures.** A missing binary is a host preparation issue. A daemon that starts but cannot discover peers requires investigation of the network settings. A daemon that exchanges blocks while the script reads a different endpoint exposes a verification error. The exchange in Figure 4.18 helps identify the participant whose evidence is needed in each case.

### 4.7.2 CD-02: Real-Time Data Ingestion Pipeline

Figure 4.19 identifies how two network readers share a decoder and a movement store while continuously ingesting QIE transactions.

```mermaid
flowchart TB
    M["QIE mempool"] -->|1. Return pending data| P["Pending reader"]
    P -->|2. Supply pending evidence| W["Ingestion worker"]
    R["QIE RPC"] -->|3. Return block and receipt| B["Block reader"]
    B -->|4. Supply confirmed evidence| W
    W -->|5. Decode transaction| D["Decoder"]
    D -->|6. Return movement keys| W
    W -->|7. Match earlier observations| T[("Movement store")]
    W -->|8. Supply reconciled evidence| S["Scoring service"]
```

*Figure 4.19: CD-02: Real-Time Data Ingestion Pipeline*

The numbered example follows a transaction seen first in the mempool and later in a block. Both readers can independently initiate decoding. The worker uses the same identity rules for observations from either source. The first two messages may be absent for a transaction that first becomes visible in a confirmed block.

A successful pending read cannot confirm that the associated block has been processed. Only completion of the height permits the chain loop to advance its marker. Both paths can submit evidence for the same parent without sharing a progress counter.

Log position disambiguates separate payouts. The contract supplies the unit interpretation. The worker receives a set of movements with individual keys and can reconcile them independently even when the token contract returns incomplete metadata.

The scorer can stage several dependent objects without issuing an independent commit. The history and event services depend on the caller for the accepted identity. A client can therefore use a received ID for a subsequent exact lookup.

### 4.7.3 CD-03: AI-Powered Anomaly Scoring Engine

Figure 4.20 identifies the participants that turn a transaction’s historical context into a risk score.

```mermaid
flowchart TB
    W["Ingestion worker"] -->|1. Submit transaction| S["Scoring service"]
    S -->|2. Request comparison| F["Feature extractor"]
    F -->|3. Select earlier activity| H[("Asset history")]
    H -->|4. Return reference sample| F
    F -->|5. Return deviation features| S
    S -->|6. Evaluate features| M["ML detector"]
    M -->|7. Return decision| S
    S -->|8. Stage bounded score and reason| D[("Assessment store")]
    S -->|9. Supply score| P["Alert policy"]
```

*Figure 4.20: CD-03: AI-Powered Anomaly Scoring Engine*

The extractor identifies comparable observations, and the detector evaluates the resulting feature vector. The service converts the decision into a score within the proposal’s range before sharing it with the alert policy. A retained explanation connects the numerical result with its historical context.

The model supplies the asset identity and the movement timestamp. The extractor applies those constraints consistently to the rolling sample and exposes the comparison method. Altering the underlying history for one contract must not change the comparison for another contract with the same symbol.

The detector evaluates the vector, whereas the watchlist contributes evidence about the parties. The wrapper combines these inputs. The repository supplies previously unscored records to a later pass without requiring an additional chain event.

**Independent checks.** A fixed detector response isolates conversion of a decision value into a score. A separate comparison using a fixed model and two controlled histories tests whether the intended reference actually reaches the detector. Both checks are useful because a score within the correct range can still reflect a comparison with the wrong asset.

### 4.7.4 CD-04: Real-Time Alerting Mechanism

Figure 4.21 locates the severity policy, persistence step, and notification service involved in a threshold breach.

```mermaid
flowchart TB
    S["Scoring service"] -->|1. Supply risk score| P["Severity policy"]
    P -->|2. Return applicable tier| S
    S -->|3. Stage qualifying event| D[("Alert store")]
    S -->|4. Return pending changes| W["Ingestion worker"]
    W -->|5. Commit transaction| D
    D -->|6. Confirm write| W
    W -->|7. Dispatch labeled alert| E["Event service"]
    E -->|8. Notify immediately| A["Security analyst"]
```

*Figure 4.21: CD-04: Real-Time Alerting Mechanism*

The score comparison determines whether an alert qualifies. The worker owns the write and dispatches the committed result. The event service delivers the label and alert identity to the analyst. If the write fails, messages 7 and 8 do not occur for the rejected change.

The policy object represents the functions in `backend/core/severity.py`. The scorer translates the returned tier into its persistence representation. The detection retains the classification, while the movement flag supports queries that do not require a full evidence record.

The resolver uses stored evidence to determine which report the detector owns. The session retains all reports on the movement. The event service receives the ID of the report whose state changed, allowing the console to update only that investigation.

A webhook receiver need not participate in a dashboard session. A delayed receiver does not determine whether a browser can inspect a committed alert. The browser merges reports by alert ID, preserving independent messages that share a movement ID.

### 4.7.5 CD-05: Unified Dashboard Visualization

Figure 4.22 shows how the dashboard draws the live transaction feed and bridge traffic charts from the application’s query and event services.

```mermaid
flowchart TB
    A["Security analyst"] -->|1. Open session| B["Dashboard"]
    B -->|2. Request recent entries| R["Query API"]
    R -->|3. Return risk levels| F["Transaction feed"]
    F -->|4. Supply color-coded rows| B
    B -->|5. Request overall traffic| R
    R -->|6. Supply time series| C["Chart component"]
    C -->|7. Draw traffic charts| B
    E["Event service"] -->|8. Deliver new observations| B
    B -->|9. Refresh presentation| A
```

*Figure 4.22: CD-05: Unified Dashboard Visualization*

The list and chart components represent different populations. The list receives individual risk levels, whereas the chart component receives an aggregate series. An incoming event can update the list and subsequent aggregate refreshes can incorporate the changed observation. The browser presents both within the same dashboard.

An incoming event may reorder the live collection. The drawer receives an identity from the selected record and queries the API independently. A delayed response can then be associated with the requested movement without searching the latest visible page.

The server can identify sibling movements and assign bridge attribution across the stored interval. The browser can measure only the events it receives. Combining the charts in one view does not give them a common sample population.

**Consistency across views.** The API owns the counting rules. The feed owns the visible order and the risk indicator for each row. The chart component owns the association between dates and graphical values. A mismatch in the chart can be isolated by comparing the underlying transaction identities, the API totals, and the plotted values in that order.

### 4.7.6 CD-06: Historical Analysis and Auditing

Figure 4.23 identifies the participants that preserve the connection between an alert and the evidence presented in a historical audit.

```mermaid
flowchart TB
    A["Auditor"] -->|1. Specify search criteria| V["History view"]
    V -->|2. Query past alerts| R["Alert API"]
    R -->|3. Find matching flags| D[("Alert records")]
    D -->|4. Return alert and movement IDs| R
    R -->|5. Request original evidence| T[("Movements and detections")]
    T -->|6. Return reason and context| R
    R -->|7. Supply explained results| V
    V -->|8. Display selected flag and reason| A
```

*Figure 4.23: CD-06: Historical Analysis and Auditing*

The retained alert identifies the event under review. The movement supplies transaction details, and the detection supplies the recorded trigger context. The response combines the three records so that the auditor can identify both the transfer and the reason it was flagged.

The durable relationship from an alert to a movement is a database foreign key. The reverse identification of the automatic alert resides in JSON. The application must therefore validate that identifier against the movement before relying on it.

The API combines the alert message, movement, and detection to distinguish `automatic`, `manual`, and `unknown` origins. The compatibility fields `reason` and `initial_reason` carry the trigger in an alert response. The latest assessment appears separately in `model_reason`.

**Identifying the reason.** For a parent with two token transfers, a search by hash may identify both movements. Selecting the alert associated with the second transfer directs the query to its specific evidence. A comparison based only on the shared parent could display the correct hash alongside the wrong amount or historical baseline.

## 4.8 State Transition Diagrams

The first state model distinguishes transaction execution from the assessment that can trigger an alert. The second follows node preparation and synchronization. An observation can be pending even when the local node is fully synchronized.

### 4.8.1 Transaction and Alert Lifecycles

Figure 4.24 separates execution from automatic alerting. The two regions describe distinct aspects of the same movement. The recorded explanation remains available when a later score changes the current assessment.

```mermaid
stateDiagram-v2
    state "Execution" as Exec {
        [*] --> Pending : Await result
        [*] --> Confirmed : First success
        [*] --> Failed : First failure
        Pending --> Confirmed : Success
        Pending --> Failed : Failure
        Confirmed --> Failed : Corrected outcome
    }
    state "Threshold assessment" as Review {
        [*] --> Unscored
        Unscored --> BelowThreshold : Score below 40
        Unscored --> Flagged : Score at least 40
        BelowThreshold --> Flagged : First qualifying assessment
        Flagged --> Flagged : Update qualifying tier
        Flagged --> Archived : Score falls below 40
        Archived --> Archived : Retain original reason
    }
```

*Figure 4.24: Execution evidence and automatic alert states*

An observation may arrive as pending, confirmed, or failed. An explicit later failure can correct an inclusion-based confirmation. A stale pending observation cannot demote a settled movement. The automatic alert policy uses a separate decision. A first qualifying assessment opens an alert. If a lower score subsequently closes it, the original reason remains available for a historical query. The label Archived represents this retained, closed record.

A sibling token movement inherits no assumed pending transition from its parent or another payout. The history endpoint uses `status_history` when available and falls back to the current observed state otherwise. A chronological view must therefore distinguish a single recorded confirmation from a complete account of the time spent pending.

### 4.8.2 Validator Node Lifecycle

Figure 4.25 traces deployment through configuration, startup, and synchronization. The full orchestration path reaches its successful terminal state only after a synchronization check succeeds.

```mermaid
stateDiagram-v2
    [*] --> Preparing : Run deployment scripts
    Preparing --> Ready : Configured
    Preparing --> Unsuccessful : Setup error
    Ready --> Started : Start succeeds
    Ready --> Unsuccessful : Start fails
    Started --> Checking : Start synchronization checks
    Checking --> Syncing : Catching up
    Checking --> Synced : Verified
    Checking --> Unknown : No sync evidence
    Syncing --> Checking : Retry
    Unknown --> Checking : Retry
    Checking --> Incomplete : Wait exhausted
    Synced --> [*]
    Unsuccessful --> [*]
    Incomplete --> [*]
```

*Figure 4.25: Node preparation and synchronization states*

Tendermint supplies height and `catching_up`. The EVM fallback reads `eth_blockNumber` and `eth_syncing`. A height without synchronization evidence leads to an unknown state. A bounded wait can finish without verified synchronization. The operator may repeat the check later. The lifecycle ends at operational readiness and makes no assertion about delegated stake or active membership.

## 4.9 Component Diagram

Figure 4.26 identifies the interfaces between the browser, Flask resources, ingestion worker, intelligence components, relational storage, and optional receiver. The diagram places page-specific components beside the services that supply their information.

```mermaid
flowchart TB
    subgraph Client["Browser components"]
        UI["Next.js console"]
        Detail["Transaction drawer"]
        Feed["Feed and timing panel"]
        UI --> Detail
        UI --> Feed
    end
    UI -->|wallet proof| Auth["Auth routes and nonce store"]
    Detail -->|movement ID| API["Flask resources"]
    UI -->|queries| API
    API -->|database session| ORM["SQLAlchemy"]
    API -->|traffic aggregates| Charts["Bridge charts"]
    CLI["Setup CLI"] --> Node["QIE node manager"]
    Node -->|chain data| Worker["Ingestion worker"]
    Worker --> Score
    Score --> Model["Model and extractor"]
    Score --> Threshold["Severity policy"]
    Threshold -->|alert decision| ORM
    Model --> Artifact[("Fitted forest")]
    Score --> ORM
    ORM --> DB[("Application tables")]
    Worker -->|after commit| Callback["Event callbacks"]
    Charts --> UI
    Callback -->|alert| Hook["Webhook"]
    Callback --> Socket["Socket manager"]
    Socket -->|eligible events| Feed
```

*Figure 4.26: Runtime components and service interfaces*

The browser combines server queries with event-driven refreshes. The transaction drawer retrieves exact evidence, the list controls the visible snapshot, and the inference panel summarizes timed events. All three depend on the application’s interpretation of movement identity. The worker coordinates model inference and persistence before the event service publishes updates.

**Refresh policy.** In live mode the console refreshes public status and eligible protected data approximately every five seconds. Backend node telemetry is cached for 30 seconds. With background services active, the status broadcaster emits every ten seconds. A browser receiving frequent messages can therefore display a repeated observation until the cache expires.

**Movement history.** The resource `GET /api/v1/bridge/history` accepts `severity`, `flagged`, `tx_hash`, `source_chain`, `from`, `to`, `transaction_id`, `sort`, `limit`, and `offset`. Dates apply to the movement timestamp. Default order uses descending timestamp and ID. The recent sort takes the first available value of `updated_at`, `created_at`, and `timestamp` and breaks ties by descending ID. The default page contains 15 rows. Clients can request 1 to 100 rows with a nonnegative offset.

Table 4.8 connects the remaining query resources with the decisions they support. All paths in the table are relative to `/api/v1`.

*Table 4.8: Query interfaces and interpretation of responses*

| Resource | Access | Evidence Returned |
| --- | --- | --- |
| `GET /qie/node/status` | Public | The response includes node status, detector readiness, and available source health. |
| `GET /qie/evm/status` | Public | The client receives the available EVM status independently of general node status. |
| `GET /qie/account/{address}` | Public | The caller checks lookup success before interpreting the balance and denomination. |
| `GET /qie/validator/info` | Authenticated | The presence indicator and details concern the requested validator address. |
| `GET /alerts` | Authenticated | The result contains a filtered page, total, original reason, and available current assessment. |
| `GET /analytics/daily-stats` | Authenticated | The response separates traffic, native quantities, and severity measures. |
| `GET /analytics/open-anomalies` | Authenticated | The count concerns distinct actionable movements with qualifying open reports in the last 24 hours. |
| `GET /analytics/validator-stats` | Authenticated | The response supplies validator and route measures, including eligible contract addresses. |
| `GET /analytics/model-accuracy` | Authenticated | The resource reads saved evaluation metrics for the model artifact. |

## 4.10 Deployment Diagram

Figure 4.27 places the application processes, persistent stores, and external interfaces on their respective hosts. It includes both a direct development connection and a proxied deployment.

```mermaid
flowchart TB
    subgraph Device["Operator device"]
        Wallet["Wallet"] -->|signature| Browser["Browser"]
    end
    subgraph Service["Application host"]
        Edge["Nginx 80 or 443"]
        Next["Next.js 3001"]
        Flask["Flask and Socket.IO 5000"]
        Worker["In-process worker"]
        ML["Detector and asset history"]
        CP[("Checkpoints")]
        CLI["Setup CLI"]
        Edge -->|console| Next
        Edge -->|API and socket| Flask
        Next -->|rewrites| Flask
        Flask --> Worker
        Worker --> ML
        Worker --> CP
    end
    Browser -->|proxy| Edge
    Browser -->|direct| Next
    Flask -->|sessions| DB[("PostgreSQL or local SQLite")]
    Flask -->|alert| Hook["Webhook receiver"]
    CLI -->|setup or probe| Q["QIE host or gateway"]
    Worker -->|RPC| Q
    Worker -->|supplement| Extra["Explorer and Cosmos REST"]
```

*Figure 4.27: Application deployment and external connections*

The browser runs on the operator’s device. The application host serves Next.js on port 3001 and Flask with Socket.IO on port 5000. The in-process worker shares detector state and database access with the application. The QIE node may run on the same host or behind a remote endpoint. A database service and an optional webhook receiver have distinct connectivity requirements.

The launcher waits for `/health` before starting the console. The Flask paths `/`, `/dashboard`, and `/dashboard.html` provide service metadata and the dashboard URL. Browser requests use same-origin paths. Next.js rewrites `/api/*`, `/health`, and `/socket.io/` through `VALIGUARD_BACKEND_URL`, then `NEXT_PUBLIC_API_URL`, with `http://127.0.0.1:5000` as the fallback.

The development Nginx configuration listens on port 80. The production configuration redirects HTTP traffic to TLS on port 443 and routes UI, API, and Socket.IO requests to their services. Local QIE defaults include peer traffic on 26656, Tendermint RPC on 26657, EVM RPC on 8545, Cosmos REST on 1317, and gRPC on 9090. These defaults describe the configured topology. A deployment must document the endpoints it actually uses.

The worker’s histories and lock belong to its process. A deployment that starts several application processes with live ingestion enabled can introduce overlapping readers. A production rollout should designate the intended ingestion owner and verify replay behavior before increasing the process count. Database uniqueness limits duplicate keys, but process-local histories alone cannot coordinate scoring across workers.

## 4.11 Requirements Traceability

Table 4.9 provides the correspondence between each functional requirement, its behavioral models, and its use case test. A change to a threshold or its exception path can be followed across the row without relying on figure numbers, which identify placement within this chapter.

*Table 4.9: Functional requirements, behavioral models, and acceptance tests*

| Function | Requirement | Use Case | Activity | Sequence | Collaboration | Test |
| --- | --- | --- | --- | --- | --- | --- |
| Automated Node Orchestration Module | FR-01 | UC-01 | AD-01 | SD-01 | CD-01 | UT-01 |
| Real-Time Data Ingestion Pipeline | FR-02 | UC-02 | AD-02 | SD-02 | CD-02 | UT-02 |
| AI-Powered Anomaly Scoring Engine | FR-03 | UC-03 | AD-03 | SD-03 | CD-03 | UT-03 |
| Real-Time Alerting Mechanism | FR-04 | UC-04 | AD-04 | SD-04 | CD-04 | UT-04 |
| Unified Dashboard Visualization | FR-05 | UC-05 | AD-05 | SD-05 | CD-05 | UT-05 |
| Historical Analysis and Auditing | FR-06 | UC-06 | AD-06 | SD-06 | CD-06 | UT-06 |

<!-- PAGE BREAK -->

**Chapter 5**

**Testing**

**Chapter Overview**

The evaluation examines the integrity of stored movements, the behavior of the anomaly detector, and the reliability of the operator’s review tools. It separates the results obtained from executable tests and a saved evaluation dataset from the deployment tests that require a controlled deployment environment.

<!-- PAGE BREAK -->

# Chapter 5: Testing

The evaluation follows the six proposal functions from node deployment through historical audit. Each function has a use case test. Additional tests examine the decisions, data transformations, and failure conditions that can affect those outcomes. Recorded regression results provide evidence for the specific implementation paths that were exercised.

## 5.1 SQA Introduction

Software quality assurance (SQA) combines prevention, verification, and evaluation. In ValiGuard AI, preventive measures include a shared severity policy, explicit migration history, and distinct demonstration storage. Verification compares actual responses and committed records with expected outcomes. Evaluation examines how much evidence those results provide about deployment conditions.

The black box techniques follow equivalence partitioning, boundary value analysis, decision tables, and state transitions. The structural tests examine statements, decisions, and paths in a defined function (International Software Testing Qualifications Board, 2024). The combination addresses a common problem in monitoring software. A response can appear correct even though an additional report was created or a later update erased its original reason.

The highest-priority failures include premature claims of synchronization, gaps in transaction ingestion, missing or misleading risk scores, delayed notifications, stale traffic charts, and loss of the original flagging reason. Each can affect an operator’s judgment even when the application remains responsive.

## 5.2 Test Case Specifications

The test specification defines the initial data, stimulus, expected response, and independent evidence used to judge a case. Table 5.6 defines the six functional acceptance tests. The other test cases examine supporting algorithms, quality attributes, and integration behavior. Section 5.8 reports the executed regression suites separately. A passing module test alone cannot establish the outcome of an end-to-end acceptance test.

### 5.2.1 Environment and Test Data

Table 5.1 defines the principal fixtures. Each write test uses an isolated database or a transaction that the test can discard. Time-sensitive fixtures use fixed UTC timestamps so that a change of local time zone does not change the outcome.

*Table 5.1: Controlled fixtures and independent checks*

| Fixture | Initial Condition | Independent Check |
| --- | --- | --- |
| F-01 | A node double returns different local and remote heights, with optional synchronization flags. | The call record identifies the queried endpoint and the number of attempts. |
| F-02 | A parent contains a 3 QIE payment and two token transfers with distinct event indexes. | Compare parent count, movement IDs, asset units, and the links from each report. |
| F-03 | A fixed-score detector returns a selected value, a reason, or no usable result. | Read the movement, detection, report count, and emitted IDs after commit. |
| F-04 | An alert has an original reason, a later assessment, and a known creation time. | Compare the saved reason with the response to a subsequent historical query. |
| F-05 | A live dashboard receives entries of known risk, repeated IDs, and a confirmed bridge payment. | Compare the displayed colors, list contents, and plotted values with the independent event inventory. |
| F-06 | An isolated receiver records notifications and can delay its response. | Compare captured events against committed rows and verify rollback behavior. |
| F-07 | A saved six-column feature matrix and a versioned forest share the same feature order. | Recompute the confusion matrix directly from predictions and supplied labels. |

### 5.2.2 Execution and Acceptance Criteria

Before a case begins, the tester records the software revision, database engine, mode, model version, and clock reference. Each run starts from a known record count. The tester captures the input and expected result, executes the action, then checks the response, persistent state, and relevant events. An unexpected response or an unexpected side effect constitutes a failure.

A blocked case identifies its unmet dependency. An unavailable public endpoint, for example, prevents a field coverage measurement even if an offline replay passes. A defect record should identify the smallest reproducible input, the expected state, the observed difference, and the regression test that prevents recurrence. Test records must omit bearer tokens, signing keys, and database credentials.

## 5.3 Black Box Test Cases

The black box cases exercise externally observable behavior. Inputs are selected so that a failure identifies a particular decision, such as the difference between an absent result and a valid zero. The expected outcomes apply equally to interactive use and automated verification of the same interface.

### 5.3.1 Equivalence Partitions

Table 5.2 groups inputs that should follow the same processing rule. At least one representative of each valid and invalid group is necessary because the groups lead to different persistence or display behavior.

*Table 5.2: Equivalence partitions for observation and review*

| Test ID | Partition and Representative | Expected Outcome |
| --- | --- | --- |
| EP-01 | A supported pending method returns an empty list. | The source is available, and the observation count is zero. |
| EP-02 | Both primary and fallback pending methods are unsupported. | The source is unavailable. The result cannot establish zero network activity. |
| EP-03 | The receipt includes valid logs, a removed log, and a duplicated indexed log. | Exactly the distinct valid transfers are eligible for storage. |
| EP-04 | Token precision is zero, positive, or unavailable. | Zero decimals preserve the integer quantity. Positive precision scales it. Missing precision leaves it unknown. |
| EP-05 | A query selects one stored alert, several alerts, or no matching alerts. | Every matching event carries its own original explanation. An empty result contains no unrelated records. |
| EP-06 | A native QIE transfer is pending, confirmed with bridge attribution, or confirmed without bridge attribution. | Only the attributed, confirmed native transfer contributes to settled bridge volume. |
| EP-07 | A movement query succeeds with no rows or fails while reading storage. | The console distinguishes an empty result from an unavailable result. |
| EP-08 | A score is zero, positive, or missing. | A real zero receives a Low detection. A positive result follows the tier policy. A missing score remains unscored. |

### 5.3.2 Boundary Value Analysis

Table 5.3 tests values next to each discontinuity. Decimal probes exercise the shared numerical policy directly. Production movement scores are integers, so the corresponding integration cases also include the adjacent whole numbers.

*Table 5.3: Boundary inputs and expected classifications*

| Test ID | Boundary | Probe Values | Expected Outcome |
| --- | --- | --- | --- |
| BV-01 | Score limits | 0 and 100 | The endpoints are Low and Critical. The wrapper bounds calculated values to this interval. |
| BV-02 | Medium threshold | 39, 39.9, 40, 41 | The first two are Low. The last two are Medium. Only the latter qualify for alerts. |
| BV-03 | High threshold | 59, 59.9, 60, 61 | The first two are Medium. The last two are High. |
| BV-04 | Critical threshold | 79, 79.9, 80, 81 | The first two are High. The last two are Critical. |
| BV-05 | Reference size | 0, 1, 9, 10 positive values | The method changes from unavailable to median and then to percentile at ten. |
| BV-06 | Page limit | 0, 1, 100, 101 | Only 1 and 100 are accepted at these extremes. |
| BV-07 | Exact report ID | 0, 1, $2^{63}-1$, $2^{63}$ | The two interior values are valid query inputs even if no corresponding record exists. |
| BV-08 | Offset | Negative one, zero, one | A negative offset is invalid. The other values select a valid starting position. |
| BV-09 | Layout width | 767 px and 768 px | The narrower view uses a temporary drawer. The wider view permits a collapsible rail. |
| BV-10 | Latency cutoff | 99.9 ms, 100 ms, 100.1 ms | The last two samples count as threshold violations. |
| BV-11 | Native resource checks | One and two cores, 3.99 and 4 GiB RAM, 99 and 100 GiB free | Each lower value fails its own check. Each minimum passes when the other requirements are satisfied. |
| BV-12 | Alert creation date | Last instant of the requested UTC day and first instant of the next day | A date-only upper bound includes the first record and excludes the second. |

### 5.3.3 Decision Table Testing

Table 5.4 holds the movement identity constant and varies model availability, existing automatic ownership, and current priority. Each row assumes that the database accepts the write. Manual reports remain independent in every row.

*Table 5.4: Automatic alert decision rules*

| Rule | Existing Automatic State | New Assessment | Expected Detection and Alert Behavior |
| --- | --- | --- | --- |
| DT-01 | No report | Unavailable | A new movement remains unscored. An earlier valid assessment survives a failed rescore. |
| DT-02 | No report | Low | Store a detection without an automatic alert. |
| DT-03 | No report and no prior trigger | Medium or higher | Create one report and retain the first trigger and report ID. |
| DT-04 | Open | Medium or higher | Keep the same alert ID, update the actionable tier, and preserve the first reason. |
| DT-05 | Open | Low | Close the automatic report and retain its last alerting tier. |
| DT-06 | Resolved | Any valid score | Update the current assessment while retaining the closed review decision. |
| DT-07 | Ambiguous legacy ownership | Medium or higher | Preserve existing reports and avoid introducing another automatic report. |
| DT-08 | Open | Unavailable | Keep the prior valid assessment and the existing review state. |

A strong decision-table test compares the row count and alert ID as well as the current tier. A faulty implementation could create a new Critical report while leaving an earlier High report open. The visible priority might look correct, but the number of open reports and the ownership link would reveal the defect.

### 5.3.4 State Transition Testing

Table 5.5 tests both accepted transitions and attempted regressions. Each test begins from the named state and checks the final state as well as any associated event or audit evidence.

*Table 5.5: Lifecycle transitions and invariants*

| Test ID | Initial State and Stimulus | Expected State and Invariant |
| --- | --- | --- |
| ST-01 | A pending movement receives a successful receipt twice. | The movement is confirmed. The second receipt creates no duplicate transition. |
| ST-02 | A confirmed movement receives stale pending evidence. | It remains confirmed with the same movement ID. |
| ST-03 | A previously included movement receives an explicit failed outcome. | The state changes to failed. Inclusion alone cannot restore success. |
| ST-04 | A resolved automatic report receives a new Critical score. | The detection changes, and the report remains resolved. |
| ST-05 | A flagged movement receives a later model explanation. | The displayed original trigger remains unchanged and can be distinguished from the latest assessment. |
| ST-06 | A synchronized node loses the method that supplied its sync flag. | After refresh, the report preserves uncertainty if the remaining evidence establishes only height. |
| ST-07 | A displayed movement changes from Medium to High. | Its risk color and text change on the same row. The chart of distinct parent transactions does not count the update as another transaction. |
| ST-08 | A block is interrupted after a partial write and then replayed. | Previously accepted identities remain stable. The completed checkpoint advances only after processing. |

### 5.3.5 Use Case Testing

Table 5.6 defines one acceptance scenario for each use case in Section 3.4. The test identifier shares the numeric suffix of the functional requirement. Each row covers every supporting statement for that proposal item. Where a live connection is necessary, a replay can test the logic but cannot establish mainnet performance.

*Table 5.6: Acceptance tests for all functional use cases*

| Test ID | Use Case | Input and Action | Expected Outcome |
| --- | --- | --- | --- |
| UT-01 | UC-01 | Run the executable Python deployment scripts on a supported clean host configured for QIE. Observe configuration, startup, and synchronization with the network. | The scripts deploy the node and manage synchronization automatically. The local endpoint reports that the node has caught up. A preview or an unverified startup is insufficient. |
| UT-02 | UC-02 | Observe a defined interval on the QIE mainnet through the mempool and standard RPC interfaces. Compare the continuous record with an independent pending sample and confirmed block inventory. | Both connections supply live data. The record captures pending and confirmed transactions over the interval. Any missing observations or gaps in either source are identified when judging the result. |
| UT-03 | UC-03 | Use established histories and a complete inventory of ingested transactions. Vary the size of a transfer relative to its baseline and inspect the features and scores for every transaction. | Every ingested transaction has a quantitative assessment based on statistical deviation. Every score lies between 0 and 100, inclusive. A missing score or absent baseline leaves the corresponding check incomplete. |
| UT-04 | UC-04 | Monitor a connected client while separate transactions produce scores of 39, 40, 59, 60, 79, 80, and 100. Match the decision, emission, and arrival times for each breach. | The client receives immediate alerts labeled Medium at 40 and 59, High at 60 and 79, and Critical at 80 and 100. The score of 39 produces no alert. The timing record covers actual receipt. |
| UT-05 | UC-05 | Keep the dashboard open while transactions at different risk levels arrive. Confirm an attributed bridge transfer and compare the plots with independently calculated totals. | The feed updates continuously without a manual reload. Each scored entry displays its expected risk color. The graphical charts reflect the change in overall bridge traffic in real time. |
| UT-06 | UC-06 | Store multiple flagged events, including a tenfold volume increase. Start a new session, query past alerts, and inspect the explanation for each match after a later reassessment. | The database retains the flagged events. The query retrieves the matching alerts. Each displayed reason explains the original flag, including the tenfold increase for the relevant transaction. |

The numerical cutoffs in UT-04 exercise the implemented policy. The proposal establishes the three alert labels and the need for immediate notification. Section 5.5 describes the separate performance measurements. A successful test of the threshold function alone provides no evidence of delivery time or live chart refresh.

## 5.4 White Box Test Cases

The structural evaluation targets `severity_from_score` in `backend/core/severity.py`. This small function reaches the database and console indirectly through several callers. A boundary error would therefore affect more than one interface. The analysis counts only the function body and reports the effect of the measured paths without extrapolating to the entire repository.

### 5.4.1 Cyclomatic Complexity

Figure 5.1 represents the three descending comparisons, four return statements, entry, and a shared exit. The shared exit is a modeling convention that permits all returns to participate in one connected control-flow graph.

```mermaid
flowchart TD
    A([Entry]) --> B{"Score at least 80?"}
    B -->|True| C["Return Critical"]
    B -->|False| D{"Score at least 60?"}
    D -->|True| E["Return High"]
    D -->|False| F{"Score at least 40?"}
    F -->|True| G["Return Medium"]
    F -->|False| H["Return Low"]
    C --> I([Exit])
    E --> I
    G --> I
    H --> I
```

*Figure 5.1: Control flow of the shared severity classifier*

Each successful comparison ends the search immediately. The longest path reaches the final Low return after three false outcomes. The graph has 11 edges, nine nodes, and one connected component. Each additional comparison introduces one independent route through the function.

Using the standard graph measure with $E$ edges, $N$ nodes, and $P$ connected components, equation (5.1) gives the cyclomatic complexity (McCabe, 1976).

$$
V(G)=E-N+2P=11-9+2(1)=4 \qquad (5.1)
$$

The four independent paths also exhaust the possible routes through this loop-free function. They do not exhaust the input domain. Boundary tests remain necessary because one representative per path could miss a comparison that incorrectly excludes equality.

### 5.4.2 Statement Coverage

A local Python line trace recorded the executed lines for inputs 0, 39, 39.9, 40, 59.9, 60, 79.9, 80, and 100. Lines 35, 37, and 39 contain the decisions. Lines 36, 38, 40, and 41 return the four possible tiers. The declaration, comments, and documentation string are outside this count. Each of the seven executable statements occupies one source line.

Let $S_e$ be the number of distinct executed statements and $S_t$ the total number of executable statements in the function body. Equation (5.2) gives the observed statement coverage.

$$
C_s=100\,\frac{S_e}{S_t}=100\,\frac{7}{7}=100\% \qquad (5.2)
$$

### 5.4.3 Decision Coverage

Each of the three comparisons has a true outcome and a false outcome. The trace reached all three return branches and the final fall-through branch. A Critical input alone exercises only the true branch at the first decision. A Low input supplies the false outcome of all three decisions but exercises none of the three immediate returns.

Equation (5.3) uses observed decision outcomes $D_e$ and total outcomes $D_t$. The six outcomes were inferred from the executed line sequences.

$$
C_d=100\,\frac{D_e}{D_t}=100\,\frac{6}{6}=100\% \qquad (5.3)
$$

### 5.4.4 Path Coverage

Table 5.7 records a representative execution of each distinct path. The classifier returns lowercase strings. Display labels use title case elsewhere in the system.

*Table 5.7: Observed execution paths in the severity classifier*

| Test ID | Input | Outcomes in Evaluation Order | Executed Lines | Observed Return |
| --- | --- | --- | --- | --- |
| WB-01 | 80 | True | 35, 36 | `critical` |
| WB-02 | 60 | False, true | 35, 37, 38 | `high` |
| WB-03 | 40 | False, false, true | 35, 37, 39, 40 | `medium` |
| WB-04 | 39.9 | False, false, false | 35, 37, 39, 41 | `low` |

All four feasible paths were observed. The result does not measure the availability checks that precede classification, transaction rollback, callback order, or operator permissions. Those responsibilities require separate integration tests.

## 5.5 Performance Testing

The evaluation distinguishes detector execution, service processing, event delivery, and initial rendering. A low average for the detector cannot establish an upper bound for the complete route from a network observation to a visible alert.

### 5.5.1 Model Evaluation and Reproduction

The saved model version `20261202_124314` uses a chronological 80/20 split of the normal examples. The earlier 24,000 examples formed the training population. The remaining 6,000 normal examples and 1,500 QIE-calibrated synthetic anomalies formed the evaluation set. The saved configuration uses 200 trees, 512 samples per tree, a contamination setting of 0.005, and a feature fraction of 1.0.

The reproduction loaded `isolation_forest_20261202_124314.joblib` and selected the six columns in the artifact’s recorded order from `backend/ml/models/training_dataset.csv`. The forest returned negative one for an outlier and positive one for an inlier. Table 5.8 compares these predictions with the supplied labels. The resulting counts agree with `metrics_20261202_124314.json`.

*Table 5.8: Reproduced confusion matrix for the saved Isolation Forest*

| Reference Class | Predicted Anomaly | Predicted Normal | Total |
| --- | --- | --- | --- |
| Synthetic anomaly | 1,500 | 0 | 1,500 |
| Held-out normal | 71 | 5,929 | 6,000 |
| Total | 1,571 | 5,929 | 7,500 |

Let $TP$, $TN$, $FP$, and $FN$ denote true positives, true negatives, false positives, and false negatives. Accuracy in equation (5.4) measures correct classifications across the evaluation population.

$$
A=\frac{TP+TN}{TP+TN+FP+FN}=\frac{7429}{7500}\approx 0.9905 \qquad (5.4)
$$

Precision in equation (5.5) measures the share of predicted anomalies that belong to the positive reference class. Recall in equation (5.6) measures the share of that reference class detected.

$$
P=\frac{TP}{TP+FP}=\frac{1500}{1571}\approx 0.9548 \qquad (5.5)
$$

$$
R=\frac{TP}{TP+FN}=\frac{1500}{1500}=1 \qquad (5.6)
$$

The harmonic mean in equation (5.7) combines precision and recall. The result agrees with the stored F1 score to four decimal places.

$$
F_1=\frac{2TP}{2TP+FP+FN}=\frac{3000}{3071}\approx 0.9769 \qquad (5.7)
$$

The evaluation yielded 99.05% accuracy, 95.48% precision, 100% recall, and a 1.18% false positive rate among normal examples. The 71 false positives represent a potential investigation cost. The perfect recall applies to the supplied synthetic anomaly population. It cannot establish recall for unseen forms of abuse. The direct forest evaluation also excludes later risk adjustments, so these counts do not predict the exact number of automatic reports in a live session.

### 5.5.2 Timing Measurements

The original training script timed a call to `predict` and a call to `decision_function` for each of the first 100 held-out normal vectors. Its recorded mean was 13.165 ms. A separate local repetition used the same two calls per vector, the saved feature order, and a monotonic high-resolution timer. The local environment used Windows on a four-core Intel Core i5-1035G1, Python 3.12.7, and scikit-learn 1.3.2.

Table 5.9 separates the two measurements. The second run recorded each interval individually. Its 95th percentile uses linear interpolation between ordered observations. Neither run timed feature extraction, persistence, network polling, browser rendering, or a socket round trip.

*Table 5.9: Detector timing for individual feature vectors*

| Measurement | Sample Count | Mean | Median | 95th Percentile | Maximum | At Least 100 ms |
| --- | --- | --- | --- | --- | --- | --- |
| Saved evaluation | 100 | 13.165 ms | Unreported | Unreported | Unreported | Unreported |
| Local repetition | 100 | 6.116 ms | 6.063 ms | 7.505 ms | 10.040 ms | 0 |

The two means come from separate executions. Host load, environment, and timing conditions can differ. Their difference does not establish an optimization. All local samples met the detector-only target under the recorded conditions. An acceptance decision for live inference and delivery requires separate observations under load.

### 5.5.3 Deployment Measurement Plan

Table 5.10 defines the measurements still required to assess the deployment targets. The proposed durations specify a repeatable experiment. No live capacity or response-time result is inferred from these settings.

*Table 5.10: Performance acceptance procedures for a controlled deployment*

| Test ID | Procedure | Evidence and Acceptance Rule |
| --- | --- | --- |
| PF-01 | Collect 1,000 scored live events in consecutive windows of 100. Record every reported inference duration. | Report missing samples separately. Count each duration at or above 100 ms as a violation. |
| PF-02 | Synchronize host and browser clocks. Compare emission and receipt for numbered WebSocket transaction and alert events. | Report valid sample count, clock offset, missing IDs, and threshold violations. Delivery targets less than 100 ms. |
| PF-03 | Repeat 30 initial loads with a valid existing session. Separate cold and warm caches. | Time navigation to the first usable protected view. Record every result exceeding two seconds. |
| PF-04 | In an isolated test deployment, offer 100 requests per second for ten minutes after warm-up under a documented admission policy. | Compare the 60,000 offered requests with completed responses. Report HTTP 429 separately from processing failures and measure queue growth. |
| PF-05 | Compare one fixed block interval with an independently enumerated set of eligible parent hashes. | Apply equation (1.1), list missing parents, and reconcile the expected payouts within each matched parent. |

## 5.6 Stress Testing

Stress testing examines how the system behaves when work arrives faster than a dependency can process it. A test deployment should use synthetic or recorded provider responses, a disposable database, and a test receiver. The mainnet and public gateways are outside the stress-test boundary.

Table 5.11 specifies the proposed workload and the evidence needed to distinguish graceful degradation from lost data. The tester records the software revision, database configuration, resource ceilings, and queue sizes before increasing the workload.

*Table 5.11: Stress and recovery experiments*

| Test ID | Controlled Condition | Recovery Check |
| --- | --- | --- |
| SS-01 | Increase local replay from 25 to 50, 100, and 125 parent observations per second for two minutes per step. | Compare distinct parent and movement counts against the fixture after draining. Record the first sustained backlog and resource use. |
| SS-02 | Withhold a receipt for three block attempts, then make it available. | Verify the two deferrals, retained pending evidence, later reconciliation, and absence of duplicate payouts. |
| SS-03 | Stop the detector for a batch larger than one scheduled recovery pass. | Count pending assessments across successive passes. Confirm that existing valid scores survive and new assessments retain the same movement IDs. |
| SS-04 | Introduce a transient database failure during a token rekey. | Inspect the original token ID and alert links. Verify that no uncommitted update was announced. Replay after recovery. |
| SS-05 | Delay an isolated webhook receiver beyond five seconds and reconnect the dashboard during event delivery. | Confirm that reports remain queryable and the refreshed console converges on the stored IDs. |

The tester stops a run if the agreed resource ceiling is reached or if a committed record cannot be reconciled. After the stimulus ends, the tester measures recovery time, the number of unresolved rows, and the final checkpoint. A responsive web process alone cannot demonstrate recovery if the ingestion backlog continues to grow.

## 5.7 System Testing

System testing follows the effects of a change across module boundaries. Table 5.12 combines the proposal functions in five scenarios. A controlled replay supplies repeatable transaction evidence. Deployment and live observation also require measurements on the intended host and QIE network.

*Table 5.12: End-to-end system acceptance scenarios*

| Test ID | Integrated Workflow | Required Evidence |
| --- | --- | --- |
| SY-01 | Deploy a node with the Python scripts, verify synchronization, and start both mainnet readers. | The verified node and ingestion endpoint refer to the intended chain. Mempool observations and confirmed blocks arrive during the monitored interval. |
| SY-02 | Replay a pending native payment, followed by its successful receipt and two token logs. Inspect the scored movements and charts. | Three movements retain their distinct units and risk evidence. The chart counts one parent. Only eligible native QIE contributes to confirmed bridge volume. |
| SY-03 | Supply transactions with known historical deviations and observe threshold decisions at a connected dashboard. | The qualifying decisions produce immediate notifications with the expected tiers. The feed displays the corresponding risk indicators. The chart totals agree with the input inventory. |
| SY-04 | Record a flagged transaction, change its assessment, and retrieve the earlier alert in a new session. | The history retains the matching event and its original contextual reason. The analyst can distinguish that reason from the current assessment. |
| SY-05 | Interrupt a block during processing, restore ingestion, and compare the results with an uninterrupted run. | The recovered observations match by identity, unit, and execution evidence. Every missing assessment is accounted for, and repeated observations do not inflate the bridge charts. |

## 5.8 Regression Testing

Regression testing uses the existing Python and JavaScript test suites to detect changes in previously verified behavior. The backend run used a temporary copy of the application and test files without the live database or the local environment file. The test configuration disables background ingestion for ordinary tests, substitutes local RPC addresses, and excludes `test_qie_node_manager.py` from collection. A dedicated startup test separately evaluates the default import path.

The backend command was `python -m pytest -q --disable-warnings --tb=short` with pytest 7.4.3. The frontend command was `node --test "test/*.test.mjs"` from `new_frontend` with Node.js 24.12.0. Table 5.13 reports the observed results for source revision `81522cf`. These counts include the repository’s parameterized tests.

*Table 5.13: Executed regression suites and limits of the evidence*

| Suite | Passed | Failed | Scope and Limitations |
| --- | --- | --- | --- |
| Backend | 277 | 0 | The selected suite covers routes, scoring, storage, ingestion, authorization, events, and launcher behavior. The runner reported 3,120 warnings. |
| Frontend | 28 | 0 | The suite exercises API handling, dashboard data, timing, explanations, transaction feed behavior, and wallet balances. It does not establish browser layout quality. |
| Combined | 305 | 0 | These results concern the collected automated tests. Deployment performance and the full acceptance scenarios require separate evidence. |

The automated results support the tested behaviors under controlled conditions. In particular, the regression suite checks that a manual message survives rescoring, an ambiguous legacy report is protected, a failed parent write rolls back a token rename, and an expired socket receives no protected telemetry. The warning count warrants a separate dependency and compatibility review. A passing assertion does not establish that every warning is harmless.

Future regression runs should retain the fixed-score fixtures when changing model implementations. Otherwise, a change in learned decision values can conceal an unrelated defect in tier mapping. Conversely, a detector update requires a separate evaluation against a versioned dataset even when all deterministic application tests pass.

<!-- PAGE BREAK -->

**Chapter 6**

**Tools and Techniques**

**Chapter Overview**

The chapter explains how the software stack supports node management, transaction reconciliation, model inference, and review. It identifies the implementation artifacts needed to reproduce a result and the tradeoffs that accompany each technical choice.

<!-- PAGE BREAK -->

# Chapter 6: Tools and Techniques

The monitoring service performs operations with very different timing characteristics. A receipt request depends on a remote provider, a model evaluates an in-memory vector, and a database commit establishes the durable result. The tools selected for each stage must preserve the order of these operations while allowing independent work to proceed.

## 6.1 Development Environment and Tool Selection

The project separates the Python service from the JavaScript console. Their responsibilities meet at versioned HTTP resources and Socket.IO messages. Table 6.1 lists the principal tools associated with the evaluated implementation. Versions refer to project pins, package declarations, or the recorded test environment.

*Table 6.1: Implementation tools and technical responsibilities*

| Area | Tool or Version | Project Responsibility |
| --- | --- | --- |
| Runtime | Python 3.12.7 and Node.js 24.12.0 in the test environment | Python runs application and model code. Node.js runs frontend tooling and tests. |
| Web service | Flask 3.0.0 and Flask-SocketIO 5.6.1 | The service handles versioned resources, protected rooms, and live delivery. |
| Validation | Pydantic 2.8.0 | Request models express field requirements and constraints, including positive validation amounts. |
| Node integration | QIE V3, `qied`, Requests 2.31.0, and psutil 5.9.8 | The utilities configure supported targets, query providers, and inspect host resources. |
| Numerical processing | NumPy 1.26.4 and pandas 2.2.3 | Numerical operations produce feature vectors and support evaluation data preparation. |
| Detector | scikit-learn 1.3.2 and joblib | The project fits the forest, persists its metadata, and loads the selected artifact. |
| Persistence | SQLAlchemy 2.0.23, Alembic 1.13.1, and psycopg 3.1.17 | These libraries map records, migrate the schema, and support PostgreSQL connectivity. |
| Local storage | File-backed SQLite | An isolated local database supports development and repeatable tests. |
| Console | Next.js 16.0.7 and React 19.2.0 | Components manage navigation, session state, live lists, and exact evidence retrieval. |
| Visualization | Chart.js 4 and `react-chartjs-2` bindings | Charts display daily counts, risk distribution, and volume in defined units. |
| Wallet integration | ethers 6 and eth-account 0.11.3 | The browser signs a challenge, and the service recovers the corresponding address. |
| Verification | pytest 7.4.3 and the Node.js test runner | Deterministic fixtures check backend behavior and client-side transformations. |

The backend requirements file declares the Python environment. The frontend package file identifies direct dependencies, while its lockfile resolves the installed dependency graph. A reproducible experiment should retain both files, the interpreter versions, and the model artifact. A source revision alone cannot recreate an evaluation if a different detector or a different feature order is loaded.

## 6.2 Node Integration and Data Acquisition

The Python setup manager implements the deployment and synchronization workflow in FR-01. The monitoring worker implements FR-02 through separate readers for time-sensitive pending observations and longer block-processing tasks. A remote gateway also permits development and testing of ingestion independently of a local installation.

### 6.2.1 Deployment Abstraction

The setup manager resolves the target, examines platform capabilities, and chooses a preparation path. On a native host it can check processor count, memory, disk space, and the executable. Docker support generates deployment configuration. The WSL path relies on an existing Linux initialization. A remote target invokes the node manager without creating a local chain installation.

A target selection is therefore a decision about where an operation occurs. Protocol selection is a separate decision about how to interpret the response. An HTTPS endpoint can serve Tendermint methods even though it lacks the customary local port. The explicit protocol setting makes this behavior testable when a gateway hostname is ambiguous.

### 6.2.2 Provider Reconciliation

The worker treats a pending entry as early evidence. It obtains later evidence from block results, receipts, explorer snapshots, and supported registry interfaces, reflecting approaches that gather on-chain and unconfirmed transaction metadata across nodes (Signorini et al., 2020). It filters entries already associated with a mined block before labeling activity as pending. A successful empty read and a failed read lead to different health reports.

At the execution stage, the worker validates the event against the parent and excludes removed or malformed records. The ERC-20 standard defines the transfer event and permits optional metadata, including decimals (Vogelsteller & Buterin, 2015). The project therefore treats event identity and quantity conversion as two separate operations. A reviewer can identify the movement even if its amount cannot yet be expressed in display units.

### 6.2.3 Concurrency and Replay

The worker uses independent readers for eligible pending feeds and bounded concurrency for network retrieval. It serializes the local decision to match, write, and publish a movement. Carrying out network reads before that critical section reduces the time during which an unrelated movement must wait for access to shared state.

A checkpoint records completed progress for each reader. Replaying an interrupted block is expected behavior. The worker must obtain the same durable identities after replay, whether an explorer, a receipt, or a pending entry reached the database first. This property is particularly important when a later record reveals both native value and token payouts.

## 6.3 Machine Learning Techniques

For FR-03, the analytical pipeline combines an unsupervised detector with application rules that estimate priority. The distinction matters when interpreting a classification error. An unexpected result may arise from a feature, a learned decision, a traffic multiplier, or a watchlist match. The last two adjustments are implementation choices.

### 6.3.1 Isolation Forest and Feature Representation

Isolation Forest uses randomized partitions to isolate observations. Observations separated by relatively few partitions can indicate unusual behavior within the learned population without constructing dense profiling models (Liu et al., 2008, 2012), making sub-sampled isolation suitable for unsupervised tabular triage (Chandola et al., 2009). The project uses the scikit-learn implementation through an adapter, preserving a stable application interface for inference and metadata (Pedregosa et al., 2011).

The feature representation contains two behavioral values and four cyclic time coordinates. The amount feature scales a transfer relative to an asset-specific sample. The frequency feature compares the sender’s recent activity with its earlier cadence. The time coordinates preserve proximity across daily and weekly boundaries. Chapter 4 specifies the numerical transformations and the conditions under which the service substitutes a neutral input.

Consider two contracts that share a display symbol. A transfer that is routine for a high-volume contract may be exceptional for the other. Selecting an extractor by asset address protects the amount reference from this ambiguity. It does not train a separate forest for every token. The trained detector evaluates a common representation produced by distinct histories.

### 6.3.2 Training, Evaluation, and Versioning

The training program prepares the input matrix, fits the selected forest, evaluates predictions, and saves a model payload and a metrics record. The versioned payload includes the fitted estimator, ordered feature names, normalization percentile, and training time. The record preserved for this study identifies the chronological split and the source of the synthetic anomalies.

Evaluation of a sequential process requires attention to the order in which observations update the extractor. A future amount must never increase the reference against which an earlier transfer is judged. Repeated observations of the same transfer must also be excluded from their own baseline. The saved feature matrix supports a direct prediction check, while a complete audit of feature generation requires the ordered source observations and extractor settings.

The application supports selecting a detector through the `BaseAnomalyDetector` interface. A compatible adapter exposes loading, readiness, raw prediction, and metadata. Before replacing the model, a maintainer should check the feature order, missing-input behavior, prediction direction, version identifier, and latency. Future replacements can evaluate bias-mitigating hyperplane splits such as Extended Isolation Forest (Hariri et al., 2021) or account-interaction network embeddings via the graph adapter boundary (Wu et al., 2022).

### 6.3.3 Contextual Rules and Explanations

The wrapper translates the forest decision into a bounded priority and applies contextual adjustments. An explicit zero-value call may be routine, whereas a missing amount may reflect an incomplete provider response. The wrapper therefore retains amount availability as separate information. It also records a wallet match independently of the six numerical features.

An explanation should identify the available facts behind a priority. A reference based on three earlier movements is less representative than one based on a long series. The console exposes the sample count and method so a reviewer can weigh that limitation. An explanation of a watchlist match should identify the affected party without treating every transfer involving that party as proof of misconduct.

## 6.4 Persistence and Interface Techniques

The application uses three complementary techniques. A transaction boundary preserves alert evidence for historical queries under FR-06. A separate event channel carries the immediate notifications specified in FR-04. The dashboard in FR-05 combines these events with queries for current transactions and bridge traffic.

### 6.4.1 Transaction Management and Migration

SQLAlchemy groups the movement and its related changes within a session. The caller commits the session after scoring. When a new native payment displaces a token from the bare hash, the application changes the token key without replacing its row. Both the original report link and the detection’s foreign key survive the change.

Alembic upgrades an existing schema through named revisions. The asset migration illustrates why migration testing needs populated fixtures. A migration that succeeds against an empty database may still assign a native symbol to an old token record with unknown units. The project’s selective backfill allows an uncertain legacy observation to remain uncertain.

### 6.4.2 Authentication and Event Delivery

The browser signs the issued message through ethers. The server checks the single-use challenge, verifies the recovered address, and issues a signed JWT. A JWT represents claims that a receiving service can validate (Jones et al., 2015). ValiGuard AI uses the claims to establish the session, then evaluates operator privileges separately for protected review actions.

The client uses ordinary HTTP requests to reconstruct authoritative state and Socket.IO to learn about changes. A stable alert ID supports independent dismissal and resolution of reports on the same movement. On reconnection, a history refresh restores current data even when the client missed an event during the interruption.

### 6.4.3 Console and Visualization

The React components maintain the active view, selected record, display preferences, and connection state. Each scored entry uses a color and text to convey its risk level. A separate transaction drawer requests evidence on demand, which avoids sending the full feature document for every row in a scrolling list.

The charts distinguish counts from quantities. The traffic series counts parent transactions. The movement list retains individual payments. Native bridge totals apply a confirmation and attribution rule. Token amounts retain their own symbols and contract context. A graph of weekly transfer volume cannot establish total value locked without a separate balance measurement.

## 6.5 Reproducibility and Maintenance

Table 6.2 identifies the artifacts a maintainer should retain when investigating a discrepancy. Each artifact answers a different question about the behavior of the evaluated version.

*Table 6.2: Project artifacts used to reproduce and diagnose results*

| Artifact | Location | Diagnostic Use |
| --- | --- | --- |
| Dependency declarations | `requirements.txt` and `new_frontend/package-lock.json` | Reconstruct the evaluated runtime and client dependencies. |
| Launch configuration | `start_project.py` and `.env.example` | Determine mode selection, database isolation, port checks, and startup order without revealing local secrets. |
| Node and feed clients | `backend/qie_node_manager.py` and `backend/ingestion/worker.py` | Identify which RPC operations and reconciliation rules supplied a record. |
| Scoring policy | `backend/core/scoring.py` and `backend/core/severity.py` | Check trigger retention, ownership, and tier transitions. |
| Feature logic | `backend/ml/feature_extraction.py` and `backend/ml/anomaly_model.py` | Reconstruct eligibility, time encoding, and adjustments applied to the forest decision. |
| Model artifacts | `backend/ml/models/` | Match the forest, input order, evaluation matrix, and recorded metrics by version. |
| Schema history | `backend/database/models.py` and `backend/database/versions/` | Compare an observed field with its model definition and migration history. |
| Client behavior | `new_frontend/src/` and `new_frontend/test/` | Verify how responses become visible labels, selected rows, and alerts. |

A reproducible report should record the chain interval, provider type, exact model artifact, database revision, enabled modes, and an anonymized example of the discrepancy. These details allow another evaluator to distinguish a changed dependency from a changed input population or a revised application rule.

<!-- PAGE BREAK -->

**Chapter 7**

**Summary and Conclusion**

**Chapter Overview**

This chapter assesses the project against its original objectives. It identifies the evidence supporting the implementation, explains the limits of the evaluation, and states what a validator can reasonably conclude from the resulting console.

<!-- PAGE BREAK -->

# Chapter 7: Summary and Conclusion

The project examines whether a QIE validator can follow an unusual transfer from its first available observation to the evidence behind a historical alert. The answer depends on successful deployment, source visibility, statistical context, and the ability to retrieve the original explanation.

## 7.1 Summary of the Project

ValiGuard AI combines automated QIE validator deployment and synchronization with continuous observation of mainnet transactions. The Python scripts prepare the node, and separate readers collect pending and confirmed transactions. A stable movement identity allows the system to interpret several payments within one parent transaction.

The scoring engine compares movement characteristics with historical activity and maps the result to a scale of 0 to 100. A threshold breach initiates the notification process. The applicable label is Critical, High, or Medium. The current assessment can change when richer evidence arrives, while the original trigger remains available for review.

The dashboard combines the color-coded transaction feed with bridge traffic charts. A reviewer can query stored alerts and examine the reason for each flag after the live session ends. The combination allows a reviewer to compare a specific transfer with activity across the monitored interval.

## 7.2 Assessment of Objectives

Table 7.1 compares the six objectives in Section 1.4 with the available evidence. The observations distinguish what the implementation supports from what remains to be verified in an operational deployment.

*Table 7.1: Objective assessment and remaining evidence*

| Objective | Evidence Available | Conclusion and Remaining Work |
| --- | --- | --- |
| FR-01 Automated Node Orchestration Module | The Python scripts support host checks, configuration, startup, and bounded verification of synchronization. | A full deployment on a clean host with recorded synchronization evidence is needed to establish the complete outcome. |
| FR-02 Real-Time Data Ingestion Pipeline | The worker uses independent pending and block readers, receipt processing, and replay controls. | Continuous coverage of both mainnet sources requires a comparison with independent observations over the same interval. |
| FR-03 AI-Powered Anomaly Scoring Engine | The model reproduced the saved confusion matrix. The implementation bounds scores and retains historical features. | The evaluation does not establish a baseline-supported score for every live transaction. Missing scores, sparse history, and multiple transfers per parent require separate accounting. |
| FR-04 Real-Time Alerting Mechanism | The severity policy distinguishes all three alert tiers. The event path publishes committed alerts. | Immediate receipt at the client requires a measured delivery trace. The 100 local detector probes measure only the detector. |
| FR-05 Unified Dashboard Visualization | The console provides a live feed with risk indicators and charts that distinguish transaction counts from bridge quantities. | A browser test with controlled live changes is needed to verify the colors and the update delay of both views. |
| FR-06 Historical Analysis and Auditing | Stored alerts link to movement records and retain the original trigger separately from the current assessment. | An audit sample can establish whether each flag retains enough context for a reviewer to explain the decision. Legacy records can lack original evidence. |

## 7.3 Interpretation of Results

The direct model reproduction identified all 1,500 supplied synthetic anomalies and classified 71 of 6,000 held-out normal examples as anomalous. The composition of that dataset matters. Synthetic anomalies represent one fifth of the evaluation population. A deployment with a much lower prevalence can produce a different proportion of correct alerts even if the underlying detection and false positive rates remain stable.

An illustrative calculation shows the effect. Suppose 10,000 observations contain ten genuinely anomalous cases. If an illustrative detector finds all ten and incorrectly flags 1.18% of the other 9,990 observations, a reviewer would receive approximately 118 false positives alongside the ten true positives. Only about 8% of the resulting findings would be true positives. This example illustrates the sensitivity of precision and precision-recall trade-offs to low real-world incident prevalence (Saito & Rehmsmeier, 2015), a factor that also shapes practitioner threshold tuning and alert-fatigue management (Ma et al., 2025). The actual prevalence of incidents in QIE traffic remains unknown.

The application adds contextual rules after the forest prediction. A watchlist match can elevate a movement independently of the statistical decision. Automatic closure can later reduce the number of open reports. For that reason, the number of predicted anomalies, the number of currently flagged movements, and the number of unresolved reports need not agree.

## 7.4 Limitations

The monitor sees the QIE evidence made available by its providers. It cannot observe every private submission or establish complete mempool visibility from an empty response. A fresh worker begins near the current chain height when it has no checkpoint. A historical chart may consequently represent only part of its earliest displayed day.

Some asset quantities depend on metadata that a provider may not supply. A missing precision value prevents safe conversion. A confirmed native transfer involving a known bridge establishes a local movement, but the intended recipient’s outcome on another network requires separate evidence. The design preserves these boundaries in its units and status labels.

The evaluation uses calibrated synthetic anomalies and a particular selection of normal examples. It does not establish the model’s ability to recognize every future incident. The automated regression results also exclude independent validation of production topology, sustained traffic, and operator effectiveness. The system’s confidence field has not been calibrated as a probability of financial loss.

## 7.5 Conclusion

The implementation connects a QIE movement with its assessed priority and the historical reason for a flag. The strongest evidence concerns movement identity, state reconciliation, deterministic severity rules, and reproduction of the saved detector evaluation.

A reviewer can identify the payment that generated an alert, examine the evidence available at that time, and compare the current assessment. The remaining evaluation concerns end-to-end deployment, continuous observation, scoring coverage, notification timing, live visualization, and the completeness of stored explanations. The controlled results alone cannot establish a reduction in actual losses.

<!-- PAGE BREAK -->

**Chapter 8**

**User Manual**

**Chapter Overview**

This chapter explains how to install ValiGuard AI, verify its data source, and sign in. The illustrated procedures follow a transaction from the network overview to its risk assessment and alert history. They also cover session permissions, troubleshooting, and support.

<!-- PAGE BREAK -->

# Chapter 8: User Manual

Sections 8.1 through 8.3 cover access, installation, node configuration, and startup. Sections 8.4 through 8.8 illustrate the user interface, including wallet sign-in, navigation, transaction review, alert resolution, and recovery. Table 2.3 defines the six functional requirements.

The screenshots show the ValiGuard AI console in local test sessions. The wallet provider controls the account selection and signature prompts, which vary by browser and extension. Views labeled **Demo data** use the built-in examples. Views labeled **Live mode** use an isolated application service with synthetic transfers, temporary wallets, and no connection to the QIE mainnet. Amounts, scores, and timings illustrate how to read the screens. They provide no evidence of mainnet activity or production performance.

## 8.1 Access and Preparation

A host administrator installs the software and configures the environment. A console user needs the application address and, for protected information, a compatible wallet. Table 8.1 summarizes the access needed for common tasks.

*Table 8.1: Responsibilities and access requirements*

| Role | Access Needed | Available Tasks |
| --- | --- | --- |
| Visitor | Reachable console or public API | Inspect public node status, read QIE news, check the current profile, and prepare a support request. |
| Authenticated reviewer | A verified wallet session | Review movements, history, risk evidence, validators, and reports. Submit manual concerns through the authenticated API. |
| Authorized operator | A verified session with resolution permission | Perform the reviewer tasks and close one or several eligible alerts. |
| Deployment administrator | Access to the application host and configuration | Install dependencies, choose endpoints and storage, run the setup utility, and manage services. |

A console operator does not need host access to investigate a stored alert. Conversely, the person who starts the application must still establish a wallet session before opening protected live records.

## 8.2 Installation and Configuration

The following instructions use PowerShell from the repository root. A Linux or WSL installation uses the corresponding Python executable under `venv/bin/`. The commands assume a fresh checkout. Preserve an existing environment and database before making changes to an operational installation.

### 8.2.1 Install the Application

Use Python 3.12 and a compatible Node.js installation with npm. The reference console requires Node.js 20.9 or later. Confirm that ports 5000 and 3001 are available. A local QIE installation has additional resource requirements listed in Table 2.4. Remote monitoring can use an existing endpoint.

Create the Python environment and install the application dependencies. Install the console packages from the lockfile in `new_frontend`.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix new_frontend ci
```

For a first installation, create the local configuration file only if one does not already exist.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
```

Review the resulting file locally. Existing environment variables can take precedence over the values read from the file. If a setting appears unchanged after a restart, check the launching shell as well as the saved configuration.

### 8.2.2 Choose Storage and Provider Settings

Table 8.2 lists the settings that affect data provenance and access. The values in a deployment should reflect its actual services. Most settings appear in `.env.example`, whereas `VALIGUARD_BACKEND_URL` and `NEXT_PUBLIC_SUPPORT_EMAIL` are optional frontend settings configured when needed.

*Table 8.2: Operator configuration guide*

| Setting | Purpose | Operator Check |
| --- | --- | --- |
| `DATABASE_URL` | Selects the live database. | Confirm the intended PostgreSQL service or the local `valiguard.db` file. |
| `DEMO_DATABASE_URL` | Selects the demonstration database. | Use a different physical database, such as `valiguard_demo.db`. |
| `QIE_RPC_URL` and `QIE_RPC_PROTOCOL` | Select the main endpoint and its protocol. | Choose `auto`, `tendermint`, or `evm` according to the endpoint. |
| `QIE_EVM_RPC_URL` and `QIE_EVM_RPC_ENABLED` | Configure the EVM client and enable its reader. | Confirm that it refers to the same network as the principal endpoint. |
| `QIE_CHAIN_ID` | Identifies the intended chain configuration. | The project’s sample chain identifier is `qie_1990-1`. |
| `MEMPOOL_ENABLED` | Controls pending observation. | Confirm that the relevant gateway supports the requested pending methods. |
| `QIE_EXPLORER_API_URL` and `QIE_COSMOS_REST_URL` | Supply supplementary network evidence. | Compare the configured network identity with the node target. |
| `VALIGUARD_CHECKPOINT_PATH` | Stores completed heights for replay. | Select a writable location and retain it across live restarts. |
| `VALIGUARD_ML_DETECTOR` | Selects a registered detector. | Use `isolation_forest` with the intended fitted artifact for the evaluated configuration. |
| `VALIGUARD_BRIDGE_CONTRACTS` | Identifies configured bridge contract addresses. | Check each entry against the operator’s approved registry before interpreting bridge totals. |
| `VALIGUARD_FLAGGED_WALLETS` and `VALIGUARD_WATCHLIST_PATH` | Provide contextual address matches. | Verify the approved source and record its version with the evaluation. |
| `VALIGUARD_OPERATOR_WALLETS` | Lists wallets authorized for resolution. | Enter the intended comma-separated addresses and confirm the result in Profile. |
| `VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST` | Enforces the explicit operator policy in local operation. | Set the value to `1` when unlisted wallets must remain unable to close reports. |
| `VALIGUARD_JWT_SECRET` | Supplies server-side token signing material. | Production requires a strong, private, nondefault value of at least 16 characters. |
| `VALIGUARD_BACKEND_URL` | Selects the console’s upstream service. | The local fallback is `http://127.0.0.1:5000`. |
| `VALIGUARD_ALERT_WEBHOOK_URL` | Selects an optional alert receiver. | Confirm the intended destination before enabling delivery. The application also recognizes `WEBHOOK_URL`. |
| `NEXT_PUBLIC_SUPPORT_EMAIL` | Selects the support composer’s destination. | Without this setting, the composer prepares text for copying. |

The default development policy may allow any authenticated wallet to resolve alerts when the list is empty. To evaluate a read-only session, configure an explicit operator list or enable strict mode, restart the backend, and verify the permission shown in Profile. Keep private settings out of browser-exposed variables and support messages.

### 8.2.3 Deploy and Synchronize the Node

Use the following preview to inspect the target chosen for the current platform. A dry run does not start the node or establish synchronization.

```powershell
.\venv\Scripts\python.exe backend\qie_setup_manager.py setup --target auto --dry-run
```

For an existing remote node, request a single check without waiting for synchronization. Review the reported endpoint, height, and synchronization evidence.

```powershell
.\venv\Scripts\python.exe backend\qie_setup_manager.py setup --target remote --no-wait-sync
```

For a self-hosted installation, identify the correct `local`, `docker`, or `wsl` target explicitly. Review the moniker, chain ID, node home, genesis source, peers, seeds, and ports before running setup. The following commands illustrate a Docker preview followed by preparation without startup on a host configured for Docker.

```powershell
.\venv\Scripts\python.exe backend\qie_setup_manager.py setup --target docker --dry-run
.\venv\Scripts\python.exe backend\qie_setup_manager.py setup --target docker --no-start
```

For the full deployment on a supported Linux host, activate the project’s Python environment and select `local`. Confirm the moniker, chain ID, node home, peers, and ports. Supply the approved genesis source through configuration or the `--genesis-url` option when required. Run the setup command from the project root with startup and synchronization checks enabled.

```bash
python backend/qie_setup_manager.py setup --target local
```

Read the reported local endpoint, height, and synchronization result. If the daemon is still catching up when the wait expires, check its progress again before recording completion. The WSL path expects existing initialized files. Preview, preparation without startup, and remote verification each cover only part of the full deployment procedure. A synchronized node does not by itself establish validator registration.

## 8.3 Starting and Stopping the Application

The launcher checks dependencies, verifies the port configuration, applies database migrations, and starts the services in order. Its health check precedes startup of the console. Review the selected database before running a migration against an existing installation.

### 8.3.1 Demonstration Mode

For a practice session, start the demonstration environment from the repository root.

```powershell
.\venv\Scripts\python.exe start_project.py --demo --no-browser
```

Open `http://127.0.0.1:3001` and confirm the **Demo data** indicator. The console uses sample activity. The live worker and checkpoint writes are disabled. Some demonstration interactions update the sample view locally. They do not establish that a live database record changed.

After signing in as described in Section 8.4, open **Overview**. In Figure 8.1, the **Demo data** label beside the wallet and the **Demo feed** indicator above the status panel identify the source of the readings.

![Desktop dashboard with demo indicators, feed status, summary metrics, a seven-day traffic chart, and counts by risk level.](screenshots/figure-8-01-demo-overview.png)\
*Figure 8.1: Network overview in demonstration mode*

Read the status panel before interpreting the charts. Each source displays **Demo** in this session. The traffic chart covers seven days, while the risk panel counts movements scored today. The two totals therefore answer different questions.

To exercise the optional HTTP simulator, stop the current run and use both demo flags.

```powershell
.\venv\Scripts\python.exe start_project.py --demo --simulate --no-browser
```

The simulator generates synthetic API traffic in the isolated environment. The sample view and the simulator are separate mechanisms. The displayed sample charts cannot verify the number of simulated requests that the API accepted. A request for `--simulate` without `--demo` leaves the launcher in live mode and skips simulation.

### 8.3.2 Live Monitoring

Stop the demonstration session before starting live monitoring. Confirm the intended provider URLs, storage, checkpoint path, and operator policy. Start the application with the standard launcher.

```powershell
.\venv\Scripts\python.exe start_project.py
```

The launcher normally opens the browser. To open it manually, add `--no-browser` and visit `http://127.0.0.1:3001`. Confirm the **Live mode** label. The service health resource is `http://127.0.0.1:5000/health`. The backend root supplies service information. Use port 3001 for the console.

Check the node height and synchronization status. Inspect the status of each enabled feed and the model. A live-mode badge establishes the selected application mode. It cannot confirm that every provider method is available. A new installation without a checkpoint begins with current observations, so historical charts may be incomplete. For live mainnet observation, verify both the mempool connection and the standard RPC reader. Compare a pending entry with its later block evidence when available. If the pending source is unavailable, a stream of confirmed transactions alone cannot demonstrate full ingestion coverage.

Figure 8.2 shows the initial screen when the application service is reachable but the local test instance has no connection to a QIE node.

![Signed-out overview with Connect wallet, an offline QIE RPC connection, a loaded model, and protected values shown as dashes.](screenshots/figure-8-02-signed-out-overview.png)\
*Figure 8.2: Live-mode overview before wallet sign-in*

The **AI model** indicator reads **Loaded**, while **QIE RPC** reads **Offline**. Check each source separately. A dash in a protected field means that the console has no value to display. Do not record it as zero.

To examine the chart before signing in, select **Preview sample history** under **Network traffic**. Figure 8.3 identifies the preview by its **Sample history** label.

![Network traffic panel displaying a seven-day sample and the Close sample control.](screenshots/figure-8-03-sample-history.png)\
*Figure 8.3: Sample transaction history available before sign-in*

Use **Close sample** to return to the initial view. The preview does not authenticate the user or retrieve protected transaction records.

### 8.3.3 Shutdown and Restart

Use Ctrl+C in the terminal that owns the launcher. Allow the managed processes to exit before starting another session. The application launcher and a separately managed QIE node have different lifecycles. Verify the node independently if the maintenance task also concerns node availability.

Before a restart, retain the intended database and checkpoint file. After restart, compare the reported mode, endpoint, and recent movement IDs with the previous session. A repeated block can be part of normal recovery. Investigate unexpected duplicate movements by recording the parent hash, movement IDs, and asset addresses.

## 8.4 Wallet Sign-In and Session Roles

The console requests a wallet address and a signature over a service challenge. The following steps establish a session for protected views.

1. Select **Connect wallet**. If the browser provides a compatible wallet, select the account intended for the investigation.
2. Review the requested sign-in message. The sign-in flow requires a message signature. It does not require a payment, a private key, or a recovery phrase.
3. Approve the intended message in the wallet. If the challenge expires or the signature is declined, start a fresh request.
4. Open **Profile** and verify the connected address and authentication status. Check whether operator permissions show **Alert Resolution Enabled** or **Read-Only**.
5. Return to **Overview** and verify that protected records load. If an authorization prompt appears again, confirm the intended account before renewing the session.

An injected wallet takes precedence when present. In an explicitly enabled demo environment without an injected wallet, the console can use its demonstration signer. A sample balance and demo session describe the demonstration only.

In **Profile**, compare the wallet address with the account selected at sign-in. Figure 8.4 shows the permissions available to the demonstration operator.

![Session details listing a demonstration wallet, Demo session, and Alert Resolution Enabled.](screenshots/figure-8-04-demo-profile.png)\
*Figure 8.4: Profile with alert resolution enabled in a demo session*

The copy control beside **Connected Wallet** provides the full address. The **Demo session** label identifies the scope of the permission to resolve sample alerts.

Figure 8.5 shows a second session in which the wallet passed authentication and the service granted read-only access.

![Profile showing Authenticated and Read-Only for a temporary test wallet.](screenshots/figure-8-05-read-only-profile.png)\
*Figure 8.5: Authenticated profile with read-only access*

This reviewer can inspect protected records. If an alert requires closure, provide its identifier to an authorized operator. The balance message beneath the wallet reflects the availability of a separate balance lookup.

A session normally expires after 24 hours. If the stored session remains valid for the selected address, the console can reuse it. Otherwise, it requests a new proof. To disconnect, select the connected wallet control and verify that Profile reports a signed-out state. Disconnecting clears the local wallet context and stored token. It does not modify on-chain account data.

## 8.5 Console Navigation

Table 8.3 lists the seven views in the console. Start with **Overview** to check the monitoring sources, then choose the view that answers the current review question. The separate **Contact support** page is described in Section 8.8.

*Table 8.3: Console views and the questions they answer*

| View | Question | What to Check |
| --- | --- | --- |
| Overview | Is the monitoring path healthy? | Compare node readiness, feed status, model availability, summary metrics, network traffic (daily counts, observed native QIE, and confirmed bridge QIE), risk severity distribution, recent movements, and unresolved findings. |
| Transactions | Which movement needs attention? | Check the amount, asset, observed state, risk tier, and selected movement details. |
| Analytics | How has observed activity changed? | Compare the 24-hour average anomaly score, WebSocket delivery time, peak throughput, model inference time, daily transaction counts, settled bridge liquidity, and verified routes. |
| Validators | Which validator evidence is available? | Read recorded stake, voting power, activity, and available uptime. |
| QIE news | What background material is available? | Open a built-in article. Its content is explanatory and does not establish the current network state. |
| Alerts | Which reports remain open, and why? | Compare creation dates, original triggers, current assessments, and review states. Check the `alert_origin` field in the API response when the source of a report matters. |
| Profile | What can this session do? | Confirm the current wallet, authentication status, and operator permission. |

### 8.5.1 Overview and Monitoring Shortcuts

Scroll below the charts in **Overview** to reach the three panels in Figure 8.6. Each panel links to a more detailed view.

![Lower dashboard with Inspect and Resolve on open alerts, validator voting power bars, and recent transaction rows.](screenshots/figure-8-06-overview-shortcuts.png)\
*Figure 8.6: Security alerts, validator voting power, and recent transactions*

Select **Inspect** beside an alert to open that report. Use **View validators** for the complete validator list or **Full Feed** for transaction history. The **Pause feed** control applies to the displayed list.

### 8.5.2 Desktop and Mobile Navigation

Select **Collapse sidebar** to leave more room for the charts. Figure 8.7 shows the compact layout with **Dark mode** enabled and **Bridge QIE** selected.

![Dark desktop overview with an icon sidebar and Bridge QIE selected in the traffic chart.](screenshots/figure-8-07-compact-navigation.png)\
*Figure 8.7: Collapsed desktop sidebar and bridge traffic in dark mode*

Use **Expand sidebar** to restore the view names. The theme switch changes the appearance of the console. The browser can restore display preferences when local storage is available.

On a narrow screen, select **Open navigation** in the upper left corner. Figure 8.8 shows the menu over the current view.

![Open mobile navigation panel with the seven console views, theme switch, and support link.](screenshots/figure-8-08-mobile-navigation.png)\
*Figure 8.8: Navigation menu on a narrow screen*

Select a destination to close the menu and open that view. To keep the current view, select the shaded area beside the menu or press Escape.

### 8.5.3 QIE News and Article Reader

Open **QIE news** to consult the explanatory articles listed in Figure 8.9. The topic and short description help the reader choose an article.

![Four article links covering node protocol, transaction anomaly scoring, validator voting power, and verified bridge routes.](screenshots/figure-8-09-qie-news.png)\
*Figure 8.9: QIE news article list*

For example, select **Transaction anomaly scoring** for background on the factors that influence a risk assessment. Consult **Transaction details** for the evidence associated with a specific movement.

The selected article opens over the list, as shown in Figure 8.10.

![Article dialog describing the role of volume, timing, and cross-chain routing in the anomaly score.](screenshots/figure-8-10-article-reader.png)\
*Figure 8.10: Transaction anomaly scoring article in the reader*

Select **Close article** in the upper right corner or press Escape to return to the list. These articles describe the monitoring process and contain no current validator or transaction readings.

## 8.6 Investigating a Movement

Use the transaction list to select the payment of interest. The parent hash is useful for a chain lookup, but the movement ID is more precise when reviewing several transfers from one receipt.

### 8.6.1 Pause and Inspect the Feed

1. Open **Transactions** and locate the row by its time, parties, amount, and asset. The live view displays up to 15 records per page. Read the risk label alongside its color. Watch for new arrivals and changes to existing entries.
2. Select **Pause feed** if incoming rows make selection difficult. The list remains fixed while the application counts new arrivals.
3. Select the movement and wait for **Transaction details**. If the request fails, use **Retry**. A failed lookup does not establish that the movement disappeared.
4. Inspect the observed execution history, source, destination, amount, and unit. Use the copy control if the parent hash is needed for an independent lookup.
5. Inspect the risk evidence and select **Inspect alerts** to open reports for that movement. Record the relevant alert IDs before changing the search.
6. Return to the list and select **Resume feed**. The console refreshes the first page to include recent activity.

If a movement has left the first page, use the arrows or page numbers below the table. Figure 8.11 shows the last four records in a test history of 19 transfers.

![Second page of transaction history with four pending transfers and numbered page controls.](screenshots/figure-8-11-transaction-history.png)\
*Figure 8.11: Transaction history and page controls*

Compare **Status** with **Risk**. Each listed transfer is pending, even though the risk assessment is already available. Use the hash beside the row to distinguish entries with similar amounts.

For a practice investigation, return to the demo session and select **Pause feed**. In Figure 8.12, locate the pending **Cross-Chain Bridge** entry for 1,420 QIE.

![Paused demo feed with the age at pause, a new arrival count, and a pending high-risk transfer of 1,420 QIE.](screenshots/figure-8-12-paused-feed.png)\
*Figure 8.12: Paused transaction feed and arrival count*

The **Age at pause** column records the age when the list stopped updating. The arrival counter beside **Resume feed** shows how many new transactions have arrived since then. The selected entry remains available for inspection.

On a phone, the console presents each row as a card. Figure 8.13 shows the same 1,420 QIE example in the second card.

![Mobile transaction cards with hashes, risk labels, execution states, amounts, and abbreviated addresses.](screenshots/figure-8-13-mobile-transactions.png)\
*Figure 8.13: Transaction history on a narrow screen*

Use the hash and both addresses to confirm the selected transfer. Tap the entry to inspect the details. The small copy controls allow the reviewer to retain individual identifiers.

Open the 1,420 QIE entry. Figure 8.14 shows the **Transaction details** drawer for the sample transfer from Ethereum to QIE.

![Transaction drawer with a High sample score of 74.5, pending execution, an Ethereum source, and a QIE destination.](screenshots/figure-8-14-transaction-details.png)\
*Figure 8.14: Transaction details for the sample bridge transfer*

The sample score is 74.5 out of 100. The explanation identifies a burst of sender activity. The underlying measurements are unavailable in this example, so the reviewer cannot independently verify the stated multiple from these fields.

Select **Inspect alerts** at the bottom of the drawer. In Figure 8.15, the console has carried the sample transaction hash into the filter and returned a High alert.

![Alerts view with a prefilled transaction hash and one active High alert about sender activity.](screenshots/figure-8-15-related-alerts.png)\
*Figure 8.15: Alert history opened from the transaction drawer*

Compare the displayed hash, sender, recipient, and original trigger with the movement just examined. Select **View transaction** to reopen the supporting details. Use **Reset** before searching for an unrelated report.

### 8.6.2 Interpret Risk Evidence

Table 8.4 relates the displayed risk level to the implemented score ranges. Only Medium, High, and Critical are alert tiers. An unscored transaction has no numerical result. Execution status is independent of risk, so a confirmed transaction may still require investigation.

*Table 8.4: Risk labels and appropriate review actions*

| Display | Score | Interpretation and Action |
| --- | --- | --- |
| Unscored | No value | Check model readiness and revisit the movement after recovery. |
| Normal or Low | 0 to below 40 | The score is below the automatic alert threshold. |
| Medium | At least 40 and below 60 | Examine the trigger and compare the transfer with its asset history. |
| High | At least 60 and below 80 | Review the sender, route, amount, and available execution evidence promptly. |
| Critical | 80 through 100 | Prioritize investigation and follow the organization’s incident review procedure. |

Read **Historical reference** together with its sample size and calculation method. If the amount is shown as a multiple of the reference, confirm that the token contract and unit match the intended asset. An empty baseline cannot support a claim that the amount is typical.

Review the five-minute sender activity, model time in UTC, wallet watchlist, traffic sensitivity, and model version when available. A field marked **Not recorded** supplies no positive or negative evidence. If an **Original alert trigger** differs from the current explanation, preserve both in the investigation record.

Figure 8.16 shows a separate 1,420 QIE test transfer from QIE to QIE. Its amount matches the earlier demonstration, but its route, hash, and recorded evidence identify a different movement.

![Transaction drawer with a Critical score of 80, a historical reference of 11.45 QIE, and a comparison of 124.02 times the reference.](screenshots/figure-8-16-risk-evidence.png)\
*Figure 8.16: Risk evidence for a locally scored test transfer*

For the 12 earlier transfers of this asset with positive amounts, the 95th percentile was 11.45 QIE. The new amount is approximately 124 times that reference. The score of 80 places the transfer in the Critical tier. This result warrants review and does not establish fraud.

### 8.6.3 Interpret Traffic and Validator Measures

In **Overview**, use **Network traffic** to compare transaction counts with transferred amounts. The **Transactions** tab counts distinct parent transactions per UTC day. A single parent can account for several entries in the movement list. Use the same date range when comparing the two views.

Select **Network QIE** to measure observed native volume. In Figure 8.17, the total above the chart is expressed in QIE.

![Network QIE tab showing a seven-day sample total of 267,800 QIE and a line chart of daily volume.](screenshots/figure-8-17-network-volume.png)\
*Figure 8.17: Observed native QIE volume over seven days*

The example totals 267,800 QIE across seven days. Select **Bridge QIE** to restrict the chart to confirmed QIE on verified bridge and inter-blockchain communication routes, as illustrated in Figure 8.7. The vertical scale changes with the selected measure.

Open **Analytics** to compare the 24-hour average anomaly score with delivery time, peak throughput, and the daily transaction counts shown in Figure 8.18.

![Analytics view with an average anomaly score, delivery and throughput indicators, an empty inference panel, and seven daily bars.](screenshots/figure-8-18-network-analytics.png)\
*Figure 8.18: Network analytics and daily transaction counts*

The **ML inference** panel reports **No samples** in demonstration mode. An unavailable throughput value or a missing delivery estimate cannot establish that traffic stopped. Check the active source and the session connection before interpreting either field.

When the browser receives scored events, the **ML inference** panel displays session measurements. Figure 8.19 shows a local run with 13 eligible events.

![Inference panel with the latest, average, 95th percentile, and maximum times and zero target violations across 13 scored events.](screenshots/figure-8-19-inference-timing.png)\
*Figure 8.19: Model inference measurements from a local test session*

The panel retains up to 100 recent measurements and compares each with a target of less than 100 milliseconds. The example records zero violations among 13 events. This measure covers model inference. WebSocket delivery and the time a reviewer takes to open an alert are separate intervals.

Scroll down in **Analytics** to compare **Settled bridge liquidity** with **Bridge routes**. Figure 8.20 shows four verified routes in the demonstration.

![Liquidity chart and bridge route list for Ethereum, BSC, Polygon, and Avalanche with settled and observed QIE amounts.](screenshots/figure-8-20-bridge-routes.png)\
*Figure 8.20: Settled bridge liquidity and route details*

Identify the route associated with a bar and locate the same route in the list below. Compare the confirmed amount with the observed amount. A difference requires an examination of the underlying movements. Copy a contract address only when the route supplies a valid registered EVM address.

Open **Validators** to review stake, voting power, uptime, transaction counts, and alerts for each listed validator. If the source of a voting power figure matters, consult the protected validator statistics response and record whether the value came from the chain or from the stake-share fallback.

Figure 8.21 shows how the console separates participation from availability. The summary identifies five active nodes and one standby node in the demonstration.

![Six demonstration validator cards with five online nodes and one offline standby node.](screenshots/figure-8-21-validators.png)\
*Figure 8.21: Validator participation and availability*

Locate the **Demo Standby Node** card. It lists stake and voting power even though its status is **Offline**. Record the displayed status and uptime separately when documenting a period of reduced availability.

## 8.7 Alert Review and Resolution

When a notification arrives, identify the severity and the associated transaction. Use **Alerts** to retrieve the stored event and compare its original explanation with the current assessment. Sections 8.7.2 and 8.7.3 describe how to record a concern through the API and how an authorized operator can close a report.

The notification in Figure 8.22 appeared during a second local test run. It reports a transfer value approximately 6.4 times the recent reference.

![Temporary Critical alert with the original trigger, an Inspect link, and a dismissal control.](screenshots/figure-8-22-alert-notification.png)\
*Figure 8.22: Incoming Critical alert notification*

Select **Inspect** while the notification is visible. The console removes the notification after eight seconds or when the reviewer selects **Dismiss notification**. The report remains accessible through **Alerts**.

Figure 8.23 shows the report opened by **Inspect**. The heading **Alert #9** identifies the stored report in this test database.

![Read-only view of Alert 9 with an active Critical label, the original trigger, and a View transaction link.](screenshots/figure-8-23-notification-report.png)\
*Figure 8.23: Individual report opened from a notification*

Compare the explanation with the notification. Select **View transaction** to examine the associated movement or **All alerts** to return to the history. The read-only session provides no resolution control.

### 8.7.1 Find and Compare Reports

Open **Alerts**. Select severity and resolution status, enter the UTC date range, and supply a full or partial transaction hash if needed. Select **Apply**. Use **Reset** to clear criteria and selection before beginning an unrelated investigation. The standard history page contains up to 50 reports.

In the demonstration history in Figure 8.24, the Critical and High reports are active. The Medium report has already been resolved.

![Alerts workspace with severity, status, date range, and hash filters above two active reports and one resolved report.](screenshots/figure-8-24-alert-history.png)\
*Figure 8.24: Alert history with filtering controls and review states*

The severity describes the reported risk. The status describes the review decision. Choose **Unresolved** to restrict the list to open items, then narrow the results by date or hash.

Automatic reports identify the **Original trigger**. When rescoring changes the explanation, the console also displays the **Latest ML assessment**. Preserve both explanations in the investigation record. Manual reports and older reports of uncertain origin use the heading **Alert reason**.

To distinguish these reports, inspect the `alert_origin` field returned by `GET /api/v1/alerts`. Its values are `automatic`, `manual`, and `unknown`. The last value indicates insufficient evidence to classify the report. A manual report can retain a concern even when the model assigns a Low risk score.

For an exact search through the authenticated interface, use `GET /api/v1/alerts?alert_id=42` to retrieve the illustrative report numbered 42. Use `GET /api/v1/alerts?transaction_id=17` for all reports associated with the illustrative movement numbered 17. Substitute the actual IDs from the investigation. A hash search can return additional sibling movements.

For the locally scored movement in Figure 8.16, **Inspect alerts** returns the result in Figure 8.25. Compare the hash and the 124-fold amount difference with the evidence in the drawer.

![Read-Only Session indicator and one Critical alert returned by a transaction hash search.](screenshots/figure-8-25-read-only-alert-results.png)\
*Figure 8.25: Filtered results in a read-only session*

The **Read-Only Session** label explains why the reviewer can inspect the result but cannot select it for resolution. The page count applies to the current filters.

### 8.7.2 Record a Manual Concern

The console provides no manual entry form. An authenticated API client can submit a concern to `POST /api/v1/bridge/alert`. Supply the exact `transaction_hash` for the intended movement, a `severity` of Medium, High, or Critical, and a concise `reason`. Check the key carefully when several payouts share a parent. The service can create a provisional movement if the submitted key is unknown.

Record the returned `alert_id` and retrieve that report through history. Verify the message and the associated movement. Keep the reason within 500 characters to preserve it in full. The report expresses an observation by the reporter. It does not change the model score or establish that the network included a transfer.

### 8.7.3 Resolve One or More Reports

For one report, confirm that Profile grants resolution permission. Open the intended alert and select **Resolve**. Query the resolved history or reopen the exact report to confirm the final status. A closed report remains part of the audit record.

In the demo session, select **Inspect** beside the High alert on **Overview**. Figure 8.26 shows the individual report for the bridge transfer examined in Section 8.6.1.

![Demo Alert 902 with a High severity label, the sender activity trigger, and a Resolve button.](screenshots/figure-8-26-single-alert-resolution.png)\
*Figure 8.26: Individual alert with the operator resolution control*

Verify **Alert #902**, the abbreviated hash, and the sender activity explanation before selecting **Resolve**. For the batch exercise below, leave both sample reports open or start a fresh demonstration session.

For a batch, select the intended open reports individually or use **Select All Unresolved** for the displayed results. Review the selection count and the underlying movement IDs. Select **Resolve Selected** only after confirming the group. Refresh history and verify that unrelated reports remain open. A concurrent operator may already have closed some selected records.

Figure 8.27 shows the selection immediately before the operator resolves the two open demonstration reports.

![Two checked alerts under the Unresolved filter and a Resolve Selected button showing a count of two.](screenshots/figure-8-27-batch-selection.png)\
*Figure 8.27: Selection of two unresolved reports*

The selected count should equal the number of reports reviewed. Clear the checkbox beside any report that requires further investigation. Recheck the count after changing the selection.

Set **Status** to **Resolved** and apply the filter. Figure 8.28 shows the two newly closed reports alongside the previously resolved Medium report.

![Resolved filter with the Critical, High, and Medium reports retained in the history.](screenshots/figure-8-28-resolved-history.png)\
*Figure 8.28: Resolved history after the demonstration batch operation*

Match each selected report to its retained transaction identifier. In this example, the High report still displays its original score of 74.5 after closure.

Closing a review does not reverse a transaction or lower the current model score. A dismissed live notification also does not establish that the underlying report was resolved. If status is uncertain after a connection loss, retrieve the report before repeating an action.

## 8.8 Troubleshooting and Support

Table 8.5 provides diagnostic steps for common operating conditions. Start with the smallest check that can distinguish a local display issue from a provider or database problem.

*Table 8.5: Operational symptoms and diagnostic actions*

| Symptom | Check | Recommended Action |
| --- | --- | --- |
| The launcher reports a busy port. | Read the reported port and owning process information. | Identify the existing service and close the intended prior session before restarting. |
| Only service metadata appears. | Inspect the browser port. | Open the console on port 3001. Port 5000 serves backend resources. |
| The node has a height but no synchronization result. | Inspect the supported Tendermint or EVM methods. | Verify protocol selection and obtain an explicit synchronization response. |
| A pending source is unavailable. | Compare enabled readers, the gateway response, and fallback support. | Continue to distinguish block observations from early visibility. Record the affected interval. |
| A token quantity is unknown. | Check the contract identity and decimal metadata. | Wait for metadata recovery or verify the unit independently. Do not substitute native precision. |
| Transactions remain unscored. | Check `model_loaded` and the selected detector artifact. | Restore the intended compatible model and verify that recovery reduces the unscored population. |
| The dashboard receives no new visible rows. | Check the pause control, connection indicator, and current page. | Resume the list, inspect transport status, and refresh protected history. |
| Sign-in fails repeatedly. | Confirm the selected account, challenge age, and service availability. | Request a new challenge and sign the newly issued message. |
| Resolution controls are absent. | Inspect Profile and the configured operator list. | Ask the deployment administrator to verify the intended role. Reconnect after an authorized configuration change. |
| A partial hash returns unexpected reports. | Compare the movement and alert IDs for the matching records. | Use the movement drawer or an exact ID query to isolate the required record. |
| Charts are empty after first startup. | Check the initial checkpoint, current feed state, and date range. | Allow new observations to accumulate and record the earliest covered height. |

If the browser cannot find a compatible wallet, the message in Figure 8.29 appears below **Connect wallet**.

![Connect wallet control with a message that no wallet was found.](screenshots/figure-8-29-wallet-warning.png)\
*Figure 8.29: Wallet connection warning in live mode*

Check that the intended wallet extension is available to the current browser profile. Once the wallet is available, return to Section 8.4 and request a fresh sign-in challenge.

Figure 8.30 shows the warning displayed when the console cannot reach the ValiGuard API. This condition differs from the unavailable QIE provider shown in Figure 8.2.

![Warning that the ValiGuard API is offline, with a Retry button at the right.](screenshots/figure-8-30-api-offline.png)\
*Figure 8.30: Service availability warning and retry control*

Check the application service and its health endpoint. Select **Retry** after connectivity returns, then confirm the feed indicators before resuming an investigation.

Select **Contact support** to open `/contact`. Enter a reply email and a description of the operation, mode, UTC time, and observed error. Include the relevant nonsecret identifiers when appropriate. If an email destination is configured, **Open email draft** prepares a message in the local email client. Otherwise, **Copy support request** copies the text for use in the appropriate support channel. The page does not automatically send the request.

The example in Figure 8.31 identifies the selected mode, the action, the UTC time, and the help requested. The installation has no configured support mailbox.

![Support page with a reply email, a description of a paused feed, a Copy support request button, and a Back to overview link.](screenshots/figure-8-31-contact-support.png)\
*Figure 8.31: Contact support page with a sample request*

Replace the example address with an appropriate reply address. After selecting **Copy support request**, paste the text into the intended support channel and review it before sending.

If clipboard access is unavailable, select and copy the text manually. Review the request for private configuration values, wallet recovery information, session tokens, and credentials before sharing it. Use **Back to overview** to return to monitoring.

<!-- PAGE BREAK -->

**Chapter 9**

**Lessons Learnt and Future Enhancements**

**Chapter Overview**

The lessons in this chapter arise from the design decisions and measured results of the project. They lead to a set of enhancements that can be evaluated independently, beginning with the quality of the observation record and the reliability of the evidence presented to a reviewer.

<!-- PAGE BREAK -->

# Chapter 9: Lessons Learnt and Future Enhancements

An early design can treat a transaction hash as a convenient common key. The difficulties appear when two payouts share that hash, one source supplies an amount late, or a reviewer files an independent report. These cases shaped the project’s treatment of identity, uncertainty, and recovery. They also determine which improvements warrant priority.

## 9.1 Lessons from Requirements and Design

The six proposal functions depend on consistent treatment of evidence as it changes. Reassessment can change a score while the movement keeps its identity. A later drop in risk can close an alert while the original explanation remains relevant to a historical audit. These observations informed the design of the data model and tests.

### 9.1.1 Choose the Correct Unit of Analysis

Counting every observation would overstate traffic whenever a pending entry reappeared in a block. Counting only parent hashes would conceal individual token payouts. The project needs both levels. Movement-level identity supports investigation, while parent-level grouping supports network traffic measurement.

The same distinction applies to alerts. The transfer that exceeded a threshold and the alert that recorded that decision have different identities. Storing both identifiers is a design choice that supports the historical analysis specified in FR-06. It allows the interface, database queries, and tests to agree on which event a reviewer selected.

### 9.1.2 Specify the Meaning of Missing Evidence

The difference between a missing value and zero changes the interpretation of multiple views. A zero balance may be valid. An unavailable balance cannot establish an account’s holdings. A service can observe an empty pending list and still be functioning normally. A provider that does not expose pending data cannot supply that conclusion.

A useful requirement states how the system acquires a fact, how it stores an unavailable result, and what the user sees in each case. This practice also improves testing. A fixture can withhold one field while keeping all other evidence fixed, allowing an evaluator to isolate a faulty default.

### 9.1.3 Preserve the Reason for a Decision

An investigator who revisits a report after a rescore may encounter a current explanation that differs from the original concern. Retaining only the new explanation weakens the audit trail. Retaining only the first explanation prevents the reviewer from seeing what changed. The design preserves both perspectives and identifies which report the model owns.

The current implementation still has a limit. A first trigger and a current assessment cannot reconstruct every intermediate model decision. If a future requirement calls for complete historical replay, the project will need a versioned assessment history and a policy governing retention of supporting evidence.

## 9.2 Lessons from Implementation and Testing

Integration testing exposed questions that an isolated prediction test cannot answer. The same transfer may arrive in several orders. A database may refuse one of several related writes. A browser may miss a committed change. These conditions require tests of the relationships between records and the order of operations.

### 9.2.1 Design for Repeated and Reordered Input

The token rekey scenario illustrates the value of running the same fixture in more than one order. If a receipt first reveals the native payment and token events, the keys can be assigned immediately. If the token appears first, later evidence requires a key change while retaining existing links. The final record set should agree in both cases.

A further test should interrupt the second order during the write. A successful retry must preserve the earlier token record and its report. Testing only the final row count would miss a replacement that silently changed the movement ID. Identity, related records, and publication order are therefore part of the acceptance criteria.

### 9.2.2 Measure Each Delay at Its Source

A detector can evaluate a feature vector in milliseconds while a reviewer waits several seconds for a provider response. A system-level investigation must identify when the observation became available, when the worker received it, when the transaction committed, and when the browser displayed the result. A single duration cannot identify which stage delayed the warning.

The local evaluation demonstrates how the measurement boundary changes the claim. The 100 timed probes measured two library calls on prepared feature vectors. Those results support a conclusion about the saved forest in the test environment. The operator’s experience also depends on scheduling, metadata retrieval, persistence, event delivery, and rendering.

### 9.2.3 Interpret Model Results in Their Operational Context

The evaluation provides a controlled comparison of normal vectors and calibrated synthetic anomalies. It cannot establish how frequently real bridge incidents occur. An operator needs additional evidence about the volume of alerts, the time required to review them, and the proportion that lead to an actionable finding, consistent with practitioner findings on automated anomaly alert noise and interpretability (Ma et al., 2025).

A future evaluation should pair model results with independently reviewed cases. Where reviewers disagree, the disagreement should remain visible in the dataset. Automatically treating every resolved report as a false positive would confuse the completion of a task with a judgment about the original event.

## 9.3 Future Enhancements

The following research directions concern future measurement and investigation. They fall outside the six functional requirements in Table 2.3 and the acceptance scenarios in Table 5.6. Each direction identifies evidence that could inform a future decision about scope.

### 9.3.1 Coverage, Provenance, and Recovery

The first priority is to construct a reference inventory for selected QIE block intervals. An independent collection process should enumerate eligible parent hashes, expected movement keys, contract identities, and execution outcomes. Comparison with the monitoring database would reveal both completely missed transactions and partially decoded receipts.

A second improvement would record a source and observation time for each material field change. A reviewer could then distinguish an amount supplied by an explorer from an amount derived from a receipt. The same evidence would help explain disagreements between providers and identify when the first reliable quantity became available.

A persistent delivery queue could retain notifications awaiting delivery after commit. Each queued item would need a stable event identifier and a retry policy. An acceptance test should interrupt the service after the database commit but before publication, restart the service, and confirm that the intended receiver can recognize the event without creating duplicate review records.

### 9.3.2 Model Evaluation and Adaptation

The next model study should use separate periods for training, parameter selection, and final evaluation. The evaluation set should include independently reviewed normal activity, rare legitimate transfers, and documented incidents where an appropriate reference label is available. Results should be reported by asset, route, and sample size.

A monitoring process could compare recent feature distributions with a fixed reference period to detect concept drift and population changes in streaming traffic (Gama et al., 2014). An alert about a changing distribution should initiate review of the model and data quality. Automatic retraining without a reviewed evaluation set could incorporate unrepresentative activity into the reference population.

Alternative detectors could evaluate hyperplane-sloped partitions via Extended Isolation Forest (Hariri et al., 2021) or examine relationships among accounts and contracts using network embedding via the existing graph adapter boundary (Wu et al., 2022). Any replacement should use the same chronological split, data availability rules, and latency measurements as the baseline forest, reporting detection gains alongside computational cost and the effect of missing graph edges.

### 9.3.3 Investigation and Deployment Improvements

An append-only assessment history could retain each model version, feature snapshot, reason, and observation time. A separate review history could record the authorized action, its time, and a structured disposition. The design should define access rules and retention periods before collecting additional operator information.

The service could also preserve exact base-unit integers and explicit decimal metadata alongside analytical quantities. This would permit exact reconstruction of large amounts and independent checks of token scaling. Migration tests would need to distinguish original evidence from values that can only be approximated from older floating-point records.

A supervised usability study could ask operators to locate an unusual payout, identify a missing data source, and close only one of two related reports. Useful outcomes would include completion time, incorrect selections, and the proportion of users who correctly identify an unavailable measurement. Such a study would test the project’s intended benefit more directly than page-load timing alone.

## 9.4 Priorities for Further Evaluation

Table 9.1 links the proposed improvements to evidence of completion. Priority reflects the order in which one study supplies the conditions for a later study.

*Table 9.1: Proposed enhancements and measurable completion criteria*

| Priority | Enhancement | Evidence of Completion |
| --- | --- | --- |
| 1 | Independent coverage inventory | A reproducible report lists matched parents, missing parents, missing payouts, conflicting units, and the start and end heights. |
| 2 | Stage-level timing and delivery recovery | A single event can be traced from observation to display. A restart after commit preserves delivery identity. |
| 3 | Exact quantities and historical evidence | A reviewer can reconstruct base units and compare successive assessments without overwriting the initial trigger. |
| 4 | Evaluation with independently reviewed cases | Results include per-route confusion matrices, label provenance, review workload, and performance on a later time period. |
| 5 | Alternative detector comparison | Both detectors run on the same eligible evidence with comparable accuracy, latency, and resource measurements. |
| 6 | Operator usability study | The study records task completion, interpretation errors, and the accuracy of selective alert closure. |

The most useful next step is to establish what the monitor observed and when that evidence became available. A reference inventory and stage-level timing record would allow subsequent work to distinguish a missed transfer, a delayed observation, an incorrect model decision, and a review error. That distinction is necessary to decide which part of the system should change.

<!-- PAGE BREAK -->

## Appendix A: References

Belchior, R., Vasconcelos, A., Guerreiro, S., & Correia, M. (2022). A survey on blockchain interoperability: Past, present, and future trends. *ACM Computing Surveys, 54*(8), Article 168, 1–41. [https://doi.org/10.1145/3471140](https://doi.org/10.1145/3471140)

Chainalysis Team. (2022, April 14). *Hackers are stealing more cryptocurrency from DeFi platforms than ever before*. Chainalysis. [https://www.chainalysis.com/blog/2022-defi-hacks/](https://www.chainalysis.com/blog/2022-defi-hacks/)

Chandola, V., Banerjee, A., & Kumar, V. (2009). Anomaly detection: A survey. *ACM Computing Surveys, 41*(3), Article 15, 1–58. [https://doi.org/10.1145/1541880.1541882](https://doi.org/10.1145/1541880.1541882)

Duan, L., Sun, Y., Ni, W., Ding, W., Liu, J., & Wang, W. (2023). Attacks against cross-chain systems and defense approaches: A contemporary survey. *IEEE/CAA Journal of Automatica Sinica, 10*(8), 1647–1667. [https://doi.org/10.1109/JAS.2023.123642](https://doi.org/10.1109/JAS.2023.123642)

Forta. (2023, January 26). *Testing and debugging detection bots*. [https://www.forta.org/blog/testing-and-debugging-detection-bots](https://www.forta.org/blog/testing-and-debugging-detection-bots)

Gama, J., Žliobaitė, I., Bifet, A., Pechenizkiy, M., & Bouchachia, A. (2014). A survey on concept drift adaptation. *ACM Computing Surveys, 46*(4), Article 44, 1–37. [https://doi.org/10.1145/2523813](https://doi.org/10.1145/2523813)

Hariri, S., Kind, M. C., & Brunner, R. J. (2021). Extended Isolation Forest. *IEEE Transactions on Knowledge and Data Engineering, 33*(4), 1479–1489. [https://doi.org/10.1109/TKDE.2019.2947676](https://doi.org/10.1109/TKDE.2019.2947676)

Hypernative. (n.d.). *Proactive onchain security for enterprises*. Retrieved December 13, 2026, from [https://www.hypernative.io/](https://www.hypernative.io/)

International Software Testing Qualifications Board. (2024, September 15). *Certified tester foundation level syllabus* (Version 4.0.1). [https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf)

Jones, M., Bradley, J., & Sakimura, N. (2015, May). *JSON Web Token (JWT)* (RFC 7519). Internet Engineering Task Force. [https://doi.org/10.17487/RFC7519](https://doi.org/10.17487/RFC7519)

Li, X., Jiang, P., Chen, T., Luo, X., & Wen, Q. (2020). A survey on the security of blockchain systems. *Future Generation Computer Systems, 107*, 841–853. [https://doi.org/10.1016/j.future.2017.08.020](https://doi.org/10.1016/j.future.2017.08.020)

Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation forest. In *2008 Eighth IEEE International Conference on Data Mining* (pp. 413–422). IEEE. [https://doi.org/10.1109/ICDM.2008.17](https://doi.org/10.1109/ICDM.2008.17)

Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2012). Isolation-based anomaly detection. *ACM Transactions on Knowledge Discovery from Data, 6*(1), Article 3, 1–39. [https://doi.org/10.1145/2133360.2133363](https://doi.org/10.1145/2133360.2133363)

Ma, X., Li, Y., Keung, J., Yu, X., Zou, H., Yang, Z., Sarro, F., & Barr, E. T. (2025). Practitioners' expectations on log anomaly detection. *IEEE Transactions on Software Engineering, 51*(9), 2455–2471. [https://doi.org/10.1109/TSE.2025.3586700](https://doi.org/10.1109/TSE.2025.3586700)

McCabe, T. J. (1976). A complexity measure. *IEEE Transactions on Software Engineering, SE-2*(4), 308–320. [https://doi.org/10.1109/TSE.1976.233837](https://doi.org/10.1109/TSE.1976.233837)

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830. [https://www.jmlr.org/papers/v12/pedregosa11a.html](https://www.jmlr.org/papers/v12/pedregosa11a.html)

Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLOS ONE, 10*(3), Article e0118432. [https://doi.org/10.1371/journal.pone.0118432](https://doi.org/10.1371/journal.pone.0118432)

Signorini, M., Pontecorvi, M., Kanoun, W., & Di Pietro, R. (2020). BAD: A blockchain anomaly detection solution. *IEEE Access, 8*, 173481–173490. [https://doi.org/10.1109/ACCESS.2020.3025622](https://doi.org/10.1109/ACCESS.2020.3025622)

Swende, M. H., & Johnson, N. (2016, January 20). *ERC-191: Signed data standard* (Ethereum Improvement Proposal No. 191). Ethereum Improvement Proposals. [https://eips.ethereum.org/EIPS/eip-191](https://eips.ethereum.org/EIPS/eip-191)

Tenderly. (n.d.). *Simulation company for onchain operations*. Retrieved December 13, 2026, from [https://tenderly.co/](https://tenderly.co/)

ValiGuard AI Project Team. (2025). *Anomaly detection & real-time security monitoring for blockchain* [Final year project proposal]. Department of Software Engineering, The University of Lahore.

ValiGuard AI Project Team. (2026). *ValiGuard AI: Anomaly detection and real-time security monitoring for blockchain* (Revision 81522cf) [Computer software, project documentation, and evaluation data]. Department of Software Engineering, The University of Lahore.

Vogelsteller, F., & Buterin, V. (2015, November 19). *ERC-20: Token standard* (Ethereum Improvement Proposal No. 20). Ethereum Improvement Proposals. [https://eips.ethereum.org/EIPS/eip-20](https://eips.ethereum.org/EIPS/eip-20)

Wu, J., Yuan, Q., Lin, D., You, W., Chen, W., Chen, C., & Zheng, Z. (2022). Who are the phishers? Phishing scam detection on Ethereum via network embedding. *IEEE Transactions on Systems, Man, and Cybernetics: Systems, 52*(2), 1156–1166. [https://doi.org/10.1109/TSMC.2020.3016821](https://doi.org/10.1109/TSMC.2020.3016821)

Xu, J., Wang, C., & Jia, X. (2023). A survey of blockchain consensus protocols. *ACM Computing Surveys, 55*(13s), Article 278, 1–35. [https://doi.org/10.1145/3579845](https://doi.org/10.1145/3579845)

<!-- PAGE BREAK -->

## Appendix B: Index

The index lists 25 key topics in alphabetical order. Section, figure, and table numbers remain valid when pagination changes. Each functional requirement is identified by its FR code.

### A–C

- **Anomaly detection.** FR-03 and Sections 2.1.3, 4.5.3, 5.5.1, and 6.3.
- **Architecture.** Section 4.1 and Figure 4.1.
- **Automatic alerts.** FR-04 and Sections 3.4.4, 4.5.4, and 5.3.3.
- **Black box testing.** Section 5.3.
- **Class diagram.** Section 4.4 and Figure 4.5.

### D–H

- **Dashboard visualization.** FR-05 and Sections 3.4.5, 4.6.5, and 8.6.
- **Data flow diagrams.** Sections 4.3.1 and 4.3.2.
- **Entity relationships.** Sections 4.2.1 and 4.2.2.
- **Functional requirements.** Section 2.3.1 and Table 2.3.
- **Gap analysis.** Section 1.8.
- **Historical analysis and auditing.** FR-06 and Sections 3.4.6, 4.6.6, and 8.7.1.

### I–P

- **Isolation Forest.** Sections 4.5.3, 5.5.1, and 6.3.1.
- **JSON Web Token.** Sections 2.1.3 and 6.4.2.
- **Mempool.** FR-02 and Sections 2.1.3, 4.5.2, and 6.2.2.
- **Node orchestration.** FR-01 and Sections 3.4.1, 4.5.1, 6.2.1, and 8.2.3.
- **Operator permissions.** Sections 8.1 and 8.4.
- **Performance testing.** Section 5.5.

### Q–Z

- **QIE Network V3.** Sections 1.2, 2.1.2, and 6.2.
- **Risk score.** Sections 4.5.3, 4.5.4, and 8.6.2.
- **Sequence diagrams.** Section 4.6.
- **Transaction details.** Sections 4.6.5 and 8.6.1.
- **Use case testing.** Section 5.3.5.
- **Validator voting power.** Section 8.6.3.
- **White box testing.** Section 5.4.
- **Zero-value calls.** Sections 4.5.3 and 6.3.3.
