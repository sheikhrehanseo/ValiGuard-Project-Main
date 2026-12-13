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

ValiGuard AI is an off-chain monitoring system for QIE Network V3 validator operators and security analysts. It combines node setup, network observation, anomaly detection, and alert investigation. An operator can verify the monitoring endpoint, examine a movement against earlier activity in the same asset, and determine whether an alert still requires review.

The software collects pending and included transactions from available providers. It decodes supported transfers, assigns stable movement identifiers, and stores a risk assessment whenever inference succeeds. A browser console presents committed events alongside searchable history. Analysts may file independent reports through the application programming interface. An authorized operator may close one report or a selection.

The expected outcome is a shorter, more reproducible investigation. A reviewer should be able to establish what the monitor saw, which evidence was missing, why a report opened, and how the latest assessment differs. Early warning depends on the visibility of pending traffic. The available evaluation measures classification on a defined test set. Sustained mainnet coverage and delivery time require separate field measurements.

## 1.3 Purpose

The purpose of the project is to give operators enough context to decide which transfers merit investigation and to preserve the basis for that decision. Consider a payment that appears unusually large during a quiet interval. A reviewer needs the amount, its unit, the reference sample, the sender’s recent activity, and the status of the data source. A number without those details offers little guidance about what to check next.

The project also provides a reproducible way to examine the relationship between infrastructure health and monitoring quality. If a pending feed becomes unavailable, the absence of alerts offers weak evidence about current activity. Recording feed availability alongside the latest block height helps the operator distinguish an observation gap from a genuinely quiet period.

## 1.4 Objective

The primary objective is to support evidence-based review of bridge activity visible to a QIE validator. Four operational objectives make that aim measurable.

1. **Measure observation coverage.** Seek complete coverage of eligible QIE mainnet bridge transactions. Compare distinct observed parent hashes with an independent list for the same block interval. Report sources that could not supply pending or execution evidence.
2. **Assess unusual behavior.** Estimate risk on a scale from 0 to 100 using amount, sender activity, and time. Target an inference duration below 100 milliseconds per assessment and preserve enough evidence to explain each result.
3. **Support investigation.** Present node reachability, synchronization, voting power, source health, traffic, risk, and alert history together. Enable a reviewer to trace a specific payment from the live list to its saved assessment and associated reports.
4. **Make deployment repeatable.** Automate target selection, resource checks, and QIE node preparation in Python. Distinguish successful configuration, successful startup, and verified synchronization in the setup result.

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
| Starting point | A developer defines a detection bot. | A team defines assets, risks, and response policies. | An operator selects a QIE endpoint and checks its visibility. |
| Evidence examined | Scan nodes supply transactions, blocks, and alerts. | Monitoring combines network activity with broader risk signals. | Pending entries, blocks, logs, receipts, and explorer observations describe a movement. |
| Detection method | A bot evaluates its programmed conditions. | The platform combines behavioral analysis and policy checks. | An Isolation Forest evaluates six features with additional contextual rules. |
| Review unit | A bot emits a finding for a matching condition. | A monitored event may initiate a configured response. | Each alert refers to one movement and retains its own review status. |
| Operator response | Subscribers consume findings through feeds. | Configured policies can trigger automated action. | An operator inspects supporting evidence and resolves selected reports. |
| Evaluation focus | A developer can test bot behavior on selected inputs. | Teams can inspect transactions and evaluate policies. | Tests check source visibility, movement identity, score boundaries, and review history together. |

The comparison establishes a design priority for the project. A useful investigation should survive a change in how a provider describes the transaction. An alert opened before settlement must remain traceable after a receipt reveals additional token movements. This requirement influences both the database keys and the way the console retrieves related records.

## 1.8 Gap Analysis

Table 1.2 identifies gaps in a workflow assembled from separate node, explorer, and alert interfaces. Each row states a condition that an evaluator can reproduce with controlled inputs. The analysis concerns the operator’s workflow and makes no claim that a competing product lacks a particular feature.

*Table 1.2: Gaps in the investigation of QIE activity*

| Area | Existing Situation | Gap | How the Project Addresses It |
| --- | --- | --- | --- |
| Node readiness | A process starts and returns a height. | The height alone cannot establish synchronization. | The status service reports the available synchronization evidence and preserves an unknown result. |
| Early warning | A gateway may return included transactions for a pending request. | Reviewers may assume that pending activity is visible. | Independent readers check inclusion evidence and report feed availability. |
| Identity | A receipt contains multiple transfers under one hash. | A hash alone cannot identify the disputed payment. | Stable row IDs and event suffixes identify movements within the parent. |
| Asset quantities | Contracts expose different decimal precision. | Raw integers are unsuitable for comparison across tokens. | The decoder retains the asset identity and leaves unresolved quantities unknown. |
| Historical context | New evidence can change the score. | Replacing a reason obscures the original decision. | The detection retains the first qualifying trigger and the latest assessment. |
| Risk interpretation | No model result may be available. | A default zero would suggest low risk. | The system retains unscored rows and retries assessment after recovery. |
| Operational review | Several people can report the same transfer. | Closing every report by hash can discard independent concerns. | Operators resolve explicitly selected alert IDs. |
| Traffic measurement | A transfer appears in several feeds. | Totals may include duplicate observations or incompatible units. | Analytics separates distinct parents, movements, observed QIE, and settled bridge QIE. |

An important residual gap concerns external verification. The system can recognize a transfer involving a configured bridge and observe its QIE execution result. Proving that the intended beneficiary received the correct asset on another chain requires a second source of settlement evidence. The present design leaves that question open.

## 1.9 Proposed Solution

ValiGuard AI combines an independent setup utility with a monitoring service and a browser console. The utility prepares a supported host or checks an existing endpoint. The service samples enabled pending feeds independently of block processing. It uses execution results and explorer observations to enrich each record as more information becomes available.

The scoring service selects a history for the relevant asset. An Isolation Forest estimates how readily a feature vector can be isolated from the learned distribution (Liu et al., 2008). As in broader unsupervised anomaly detection workflows, combining statistical isolation scores with explicit domain context improves interpretability for operational triage (Chandola et al., 2009). The application therefore applies explicit rules for traffic intensity, unusually large amounts, and watchlist matches. A detection records the resulting score and context. Qualifying results generate an automatic alert that a reviewer can compare with later evidence.

For example, suppose a confirmed bridge transaction pays 3 QIE and transfers two different tokens. The traffic view counts one parent transaction. The review list can show three movements, each with a separate identifier. Only the 3 QIE contributes to the confirmed native bridge amount. If one token has unknown precision, the reviewer can still inspect the contract and execution state without treating the missing quantity as zero.

The application commits related records before sending updates. A reviewer who reconnects can obtain the same evidence through history queries. This division of responsibilities makes the system useful during both live observation and retrospective analysis. Chapter 2 specifies the conditions under which each result is valid.

<!-- PAGE BREAK -->

**Chapter 2**

**Software Requirement Specification**

**Chapter Overview**

The specification establishes the system boundary, names the people and services that interact with ValiGuard AI, and defines acceptance conditions for each function. It also identifies the resources, permissions, and external evidence on which the system depends.

<!-- PAGE BREAK -->

# Chapter 2: Software Requirement Specification

A monitoring service must specify what to do when a provider returns incomplete information. This chapter treats a missing quantity, an unavailable score, and an unknown synchronization state as distinct outcomes. Those distinctions carry through the use cases, design models, and test cases.

## 2.1 Introduction

The specification draws on the project’s updated Phase I documentation, implementation, and recorded evaluation artifacts (ValiGuard AI Project Team, 2026). The software requirement specification (SRS) defines the observable behavior of the monitoring service and the constraints under which that behavior can be evaluated. It uses the same terms for operator actions, recorded entities, and returned results throughout the document.

### 2.1.1 Purpose

The development team uses the requirements to define interfaces between the node client, ingestion worker, detector, database, and console. Each functional requirement identifies its input and an observable result. An evaluator can therefore inspect a response or a stored record even when a graphical indicator is unavailable.

For the BS Software Engineering final year project in the Department of Software Engineering at The University of Lahore, the specification also establishes a basis for academic evaluation. Supervisors can distinguish an implemented behavior from an acceptance target. A researcher repeating the evaluation can identify the model version, sampling assumptions, and decision thresholds that affect the results.

### 2.1.2 Scope

The system monitors the QIE side of transfers. It reads available Tendermint and Ethereum Virtual Machine (EVM) observations, decodes supported messages, reconciles evidence, and assigns risk to individual movements. A bridge registry and validator records supply operational context. The application maintains transaction history, detections, and alerts in a relational database.

The browser provides public health information and protected analytical views. Authenticated clients may submit observations or manual reports. Operator permission controls alert closure. A separate protected interface can relay a previously signed transaction on an explicit request. Monitoring and alert generation never initiate such a submission.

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
| Node orchestration | The setup utility coordinates installation, configuration, optional startup, and synchronization checks. |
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

The utility resolves a deployment target, prepares the selected environment, and reports synchronization evidence. The worker collects observations, separates individual transfers, and retains newly available execution details. The model evaluates a movement, the scoring service records a detection, and the alert policy decides whether to open or update an investigation.

A reviewer can pause a list, examine saved evidence, inspect all reports for a single movement, and compare seven days of traffic. An operator can close selected reports. The Profile view exposes session permissions, QIE news provides built-in articles, and Contact support opens a local message composer at `/contact`.

### 2.2.3 User Characteristics

A validator operator understands node configuration, endpoint selection, and the difference between synchronization and active voting. A security analyst needs to interpret token quantities, timestamps, risk tiers, and alert origins. A researcher needs the evaluation split, model version, and counting rules to reproduce an analysis. These users may share the same views while holding different permissions.

An unauthenticated visitor can check public status. A signed-in reviewer can examine protected history and submit a manual report through the API. The server checks the operator policy separately when a client requests resolution. Host access to run the setup utility is independent of wallet authentication.

### 2.2.4 Constraints

Native setup checks total processor and memory capacity and free disk space before installation. A compatible binary, usable genesis data, and suitable permissions remain essential. WSL startup expects initialized Linux files. A remote check verifies an existing endpoint without installing a local node.

Providers differ in their support for pending transactions, block results, and receipts. A positive height indicates that a provider returned a height. A separate synchronization response is necessary to establish readiness. If the checkpoint is absent, the worker begins at the current height. Initial startup therefore leaves earlier intervals outside the observed dataset.

An opaque message may have a stable hash but no known sender, recipient, or value. A token amount may remain unknown until decimal precision becomes available. The monitor cannot infer an outcome from the absence of a receipt. These constraints also limit the interpretation of coverage, alert frequency, and volume charts.

### 2.2.5 Assumptions and Dependencies

The monitor requires a writable database, a consistent time reference, and at least one reachable source for live activity. The worker can supplement RPC results with explorer and registry data. Separate checkpoints preserve completed heights for the Tendermint and EVM readers when `VALIGUARD_CHECKPOINT_PATH` is configured. Their keys distinguish databases.

Background startup can hydrate bounded histories from up to 1,000 recent stored rows in chronological order. Inference requires a loaded detector. The observation may still be recorded when the detector is unavailable. Recovery can later supply an assessment, although the available historical sample may have changed since first observation.

Live authentication requires a compatible browser wallet. The server issues a challenge and verifies an EIP-191 signature over the stored message (Swende & Johnson, 2016). A demonstration build can enable a local signer. The same verification interface determines the resulting session. A wallet login does not give the application custody of the signing key.

### 2.2.6 Apportioning of Requirements

**Phase I covers architecture and orchestration.** The initial deliverables comprise the relational schema, migrations, node setup utility, Flask resources, and wallet-enabled console. Verification at this stage concerns installation, endpoint selection, identity, permissions, and the ability to retrieve committed data.

**Phase II covers inference and live integration.** The integrated implementation includes the trained detector, concurrent pending readers, receipt and explorer reconciliation, authenticated event delivery, analytics, and investigation tools. A separate demonstration mode supports repeatable evaluation without live ingestion. The final acceptance work includes comparison with an independent block inventory and sustained timing tests under documented workloads.

## 2.3 Specific Requirements

Each functional requirement identifies a result that can be observed independently. System requirements define the operating conditions and quality criteria that apply across these functions. The same numeric suffix identifies each function in its use case, activity, sequence, collaboration, and acceptance test.

### 2.3.1 Functional Requirements

Table 2.3 defines the functional contract. A request to review a report and a request to close it use distinct permission checks. Similarly, the automated alert policy and the creation of a manual report have different triggers and postconditions. The separate identifiers allow the test suite to verify each decision independently.

*Table 2.3: Functional requirements and observable results*

| ID | Name | Description | Input | Output | Basic Workflow |
| --- | --- | --- | --- | --- | --- |
| FR-01 | Prepare the Node Host | The setup utility shall select a deployment target and check native prerequisites before installing `qied`. | Target, operating system, resources, binary source | Plan or preparation result | Resolve the target, preview it if requested, check capacity, and verify the binary. |
| FR-02 | Configure and Verify a Node | The utility shall apply target-specific configuration and check synchronization at the selected endpoint. | Moniker, chain ID, home, peers, ports, genesis, start and wait options | Deployment and synchronization report | Prepare files, start when requested, and probe the local or remote endpoint. |
| FR-03 | Report Service and Feed Health | The public service shall distinguish node reachability, height, synchronization, detector readiness, and individual source health. | Status request and provider responses | Health payload with known and unknown states | Read telemetry, inspect worker signals, and return available evidence. |
| FR-04 | Collect Network Observations | The worker shall read pending feeds independently and obtain block, execution, explorer, and registry evidence. | Enabled endpoints, checkpoints, polling interval | Source observations and progress markers | Sample providers, check inclusion, collect results, and advance completed heights. |
| FR-05 | Decode Asset Movements | The decoder shall distinguish native payments, token events, and supported Cosmos and IBC messages. | Transaction bytes, events, metadata | Movement keys, parties, routes, units, and amounts | Identify the parent, decode each transfer, check precision, and assign event keys. |
| FR-06 | Reconcile and Persist Movements | The worker shall merge material changes, preserve row identity, and commit related evidence atomically. | Movement key, outcome, existing rows | Committed record or duplicate decision | Match the row, reconcile status and metadata, stage related changes, and commit. |
| FR-07 | Extract Asset-Specific Features | The model shall select prior observations of the same asset and construct six inputs without self-comparison. | Identity, amount, sender, UTC time, bounded history | Feature vector and reference evidence | Select an extractor, filter history, calculate inputs, and update the rolling sample. |
| FR-08 | Score Movements and Recover Missing Results | The scorer shall bound risk from 0 to 100, preserve prior valid results on failure, and retry unscored rows. | Features, detector, traffic, watchlist, prior score | Score with context or an unscored record | Evaluate the detector, apply contextual rules, and retry eligible records after recovery. |
| FR-09 | Manage Automatic Alerts | The scorer shall open, revise, or close the linked automatic report while preserving independent manual reports. | Current tier and prior alert link | New, updated, closed, or unchanged report | Locate the linked alert, apply the threshold, and retain closure decisions. |
| FR-10 | Classify Risk Severity | The system shall assign a common tier to every valid score across ingestion, storage, and presentation. | Available score | Low, Medium, High, or Critical tier and flag | Compare the score with 80, 60, and 40 and return the first matching tier. |
| FR-11 | Preserve Assessment Evidence | The system shall retain the current explanation and the first qualifying trigger for later inspection. | Risk, confidence, version, features, status, alert ID | Detection and trigger evidence | Read existing evidence, preserve the trigger, and update the current assessment. |
| FR-12 | Review the Movement Feed | The console shall combine paginated history with committed updates and provide exact movement details. | Session, filters, events, page, selected ID | Current or paused list and saved evidence | Read recent rows, merge events, pause or resume, and open a selected movement. |
| FR-13 | Monitor Validator Operations | The console shall present node, transport, and model status alongside validator power, stake, and available uptime. | Health, registry, consensus data, connection state | Status indicators and validator directory | Combine source status with chain power or its labeled API fallback. |
| FR-14 | Analyze Traffic and Risk | The system shall distinguish parent traffic, movement counts, settled bridge amounts, risk distribution, and timing. | Seven daily buckets, route data, detections, event timing | Charts, route details, model metrics, and latency summaries | Group by date and unit, deduplicate parents, and summarize valid samples. |
| FR-15 | Investigate Alert History | The API and console shall support filters and exact searches that separate the trigger from the latest assessment and preserve report origins. | Session, alert or movement ID, filters, page | Matching reports and total | Validate filters, order matches, and compare original and current reasons. |
| FR-16 | Authenticate a Wallet Session | The server shall verify a signed single-use challenge and enforce session validity on protected interfaces. | Address, nonce, signature, token | Timed session and permission state | Issue a challenge, verify the signer, issue a token, and authorize requests. |
| FR-17 | Record a Manual Alert | The service shall accept authenticated reports independently of the model and support previously unseen hashes. | Hash, actionable severity, reason | Distinct manual alert and movement link | Validate the report, locate or create its parent, and commit a new alert. |
| FR-18 | Resolve Selected Alerts | The service shall restrict individual and bulk closure to authorized operators. | Operator session and selected alert IDs | Resolution state or bulk count and IDs | Verify authority, update matching records, and announce committed closures. |
| FR-19 | Assess Submitted Transactions | The API shall score submitted observations and provide a threshold decision for valid cross-chain requests. | Authenticated hash, amount, route, optional parties | Stored result, advisory decision, or explicit error | Validate inputs, reject duplicates, invoke shared scoring, and return the route-specific result. |
| FR-20 | Distribute Committed Events | The service shall deliver live updates to eligible sessions and send configured alert notifications asynchronously. | Committed data, status samples, recipients | Socket.IO events and optional webhook requests | Check session eligibility, emit events, and dispatch eligible notifications. |
| FR-21 | Retrieve Account and Validator Details | The QIE interface shall expose available account balances and restrict detailed validator queries to authenticated clients. | Address or protected validator request | Balance or validator information | Select the provider query, apply the access rule, and report available data. |
| FR-22 | Relay a Signed Transaction | The protected service shall check the format of a supplied signed EVM payload and relay it to the node. | Authenticated request and signed hexadecimal bytes | Provider response or validation error | Check the envelope, forward the signed bytes, and report the node response. |
| FR-23 | Launch an Isolated Monitoring Session | The launcher shall separate live and demonstration data and restrict simulation to demonstration mode. | Mode, database URLs, startup options | Ready services or explicit startup failure | Validate isolation, migrate the selected database, start services, and optionally start the simulator. |

The collection and scoring functions may proceed without a signed-in browser. The user-facing functions rely on the records produced by those background operations. FR-09 governs the automatic alert lifecycle, including its interaction with a separate manual report under FR-17. FR-15 retrieves evidence for review, while FR-18 governs the resulting closure decision.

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

A validator may deploy a node, investigate a movement, and close a report during the same session. Each of these actions has a different precondition and leaves different evidence. The following use cases separate these responsibilities so that an evaluator can follow a single decision from its initiating actor to its observable outcome.

## 3.1 Introduction

A use case describes a goal at the boundary of ValiGuard AI. For an interactive function, a person or API client requests an outcome. For automatic processing, an external provider supplies the initiating evidence, or a reviewer is the beneficiary of the processing. The internal worker, detector, and database appear as collaborating components in Chapter 4.

A success condition concerns the result within the system’s control. A monitoring action can succeed by reporting that synchronization is unknown. A request for a definitive validation decision cannot succeed without a score. This distinction guides the exception and recovery paths.

## 3.2 Actors

The roles below identify responsibilities. One person may act in several capacities. Having access to a deployment host does not establish a wallet session, and a signed-in session does not necessarily confer operator privileges.

- **Deployment and validator operators.** These users select targets, configure endpoints, verify readiness, interpret telemetry, and exercise authorized resolution controls.
- **Visitors and account viewers.** These users examine public status and available account information before authentication.
- **Reviewers, analysts, and auditors.** These users inspect protected movements, assess the reliability of a comparison, trace report origins, and evaluate aggregate activity. An authenticated reporter may also submit a manual concern.
- **Wallet holders and signers.** The holder initiates access. The signer returns a signature over the issued message. The server evaluates the recovered address and the applicable permission policy.
- **API clients and subscribers.** These clients submit observations, request an advisory result, relay signed bytes on explicit instruction, or receive live events. A configured webhook receiver accepts independent notifications.
- **External hosts and QIE providers.** Deployment hosts supply platform and resource information. QIE nodes, explorers, registries, and token contracts supply the observations needed for execution, normalization, and validator statistics.

## 3.3 System-Wide Use Case Diagram

Figure 3.1 groups the use cases by the goal served. The links describe responsibility and data supply. The arrangement of the groups does not prescribe an execution sequence.

```mermaid
flowchart LR
    subgraph SYS["ValiGuard AI"]
        subgraph H["Host and access"]
            direction TB
            U1(["UC-01 Prepare the Node Host"])
            U2(["UC-02 Configure and Verify a Node"])
            U3(["UC-03 Report Service and Feed Health"])
            U16(["UC-16 Authenticate a Wallet Session"])
            U21(["UC-21 Retrieve Account and Validator Details"])
            U23(["UC-23 Launch an Isolated Monitoring Session"])
            U1 ~~~ U3 ~~~ U21
            U2 ~~~ U16 ~~~ U23
        end
        subgraph I["Observation"]
            direction TB
            U4(["UC-04 Collect Network Observations"])
            U5(["UC-05 Decode Asset Movements"])
            U6(["UC-06 Reconcile and Persist Movements"])
            U4 ~~~ U6
        end
        subgraph R["Assessment"]
            direction TB
            U7(["UC-07 Extract Asset-Specific Features"])
            U8(["UC-08 Score Movements and Recover Missing Results"])
            U9(["UC-09 Manage Automatic Alerts"])
            U10(["UC-10 Classify Risk Severity"])
            U11(["UC-11 Preserve Assessment Evidence"])
            U7 ~~~ U9 ~~~ U11
            U8 ~~~ U10
        end
        subgraph V["Review"]
            direction TB
            U12(["UC-12 Review the Movement Feed"])
            U13(["UC-13 Monitor Validator Operations"])
            U14(["UC-14 Analyze Traffic and Risk"])
            U15(["UC-15 Investigate Alert History"])
            U18(["UC-18 Resolve Selected Alerts"])
            U12 ~~~ U14 ~~~ U18
            U13 ~~~ U15
        end
        subgraph K["Client services"]
            direction TB
            U17(["UC-17 Record a Manual Alert"])
            U19(["UC-19 Assess Submitted Transactions"])
            U20(["UC-20 Distribute Committed Events"])
            U22(["UC-22 Relay a Signed Transaction"])
            U17 ~~~ U20
            U19 ~~~ U22
        end
    end
    AH["Operator or visitor"] -->|uses| H
    AI["QIE providers"] -->|supply evidence| I
    AR["Analyst"] -->|examines| R
    AV["Reviewer or operator"] -->|reviews| V
    AK["API client"] -->|exchanges data| K
    Wallet["Wallet signer"] -->|signs| H
    K -->|alerts| Receiver["Webhook receiver"]
```

*Figure 3.1: System-wide use cases and external actors*

The five groups contain all 23 use cases. The host group establishes an operating environment and an identity. Observation supplies movement evidence to assessment. Reviewers use the resulting records through the console, while client services expose submissions and notifications. The operator check on UC-18 applies even when the same user can already inspect a report under UC-15.

## 3.4 Detailed Use Case Scenarios

Each scenario identifies one primary requirement. The central oval in each diagram represents that goal. Supporting ovals identify necessary or conditional work within the same boundary. The adjacent table specifies the contract, including what must remain true after an error. A beneficiary shown on an automated case need not initiate the underlying background job.

### 3.4.1 UC-01: Prepare the Node Host

Figure 3.2 shows how a host supplies evidence for target selection under FR-01. Table 3.1 distinguishes preview from installation.

```mermaid
flowchart LR
    A["Validator operator"]
    B["Deployment host"]
    subgraph VG["ValiGuard AI"]
        U(["UC-01 Prepare the Node Host"])
        P(["Check native prerequisites"])
        R(["Inspect deployment plan"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Requests setup| U
    B -->|Supplies capacity and platform| U
```

*Figure 3.2: UC-01: Prepare the Node Host*

The operator establishes whether the selected host can support a native installation before changing node configuration. A preview also exposes an unintended target choice, such as a remote endpoint selected by automatic detection.

*Table 3.1: UC-01: Prepare the Node Host*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-01 |
| Related Requirement | FR-01 |
| Use Case Name | Prepare the Node Host |
| Actors | Validator operator and deployment host |
| Description | The operator needs a reliable decision about where the node will run and whether native preparation can proceed. |
| Preconditions | The operator can invoke the CLI and identify the intended host. Native installation requires a compatible binary source. |
| Main Flow | Read the target and available runtimes. Resolve the host. For native installation, check processor count, memory, and disk space. Obtain the binary and verify that it runs. |
| Alternative Flows | A dry run returns the selected target before installation. Docker, WSL, and remote targets use their own preparation paths. |
| Exceptions | Insufficient resources, an unavailable binary, or a failed executable check stops native preparation. The operator must correct the reported condition. |
| Postconditions | The result identifies the target and preparation outcome. A preview leaves the deployment unchanged. |

### 3.4.2 UC-02: Configure and Verify a Node

The endpoint selected for FR-02 appears in Figure 3.3. Table 3.2 identifies the possible stopping points for preparation, startup, and verification.

```mermaid
flowchart LR
    A["Validator operator"]
    B["QIE endpoint"]
    subgraph VG["ValiGuard AI"]
        U(["UC-02 Configure and Verify a Node"])
        P(["Check endpoint readiness"])
        R(["Read setup report"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Selects deployment options| U
    B -->|Reports height and sync| U
```

*Figure 3.3: UC-02: Configure and Verify a Node*

A self-hosted node and a public gateway can report different heights. The verification step must address the node that the operator intended to test. A remote success cannot establish the readiness of a newly installed local instance.

*Table 3.2: UC-02: Configure and Verify a Node*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-02 |
| Related Requirement | FR-02 |
| Use Case Name | Configure and Verify a Node |
| Actors | Validator operator and QIE endpoint |
| Description | The operator configures the selected deployment and requests the degree of verification appropriate to the target. |
| Preconditions | A target has been resolved. The operator has the relevant node settings, initialized files, or remote URLs. |
| Main Flow | Apply the moniker, chain ID, home, peers, seeds, ports, and genesis as applicable. Start the selected service if requested. Check local synchronization over loopback and record the result. |
| Alternative Flows | Docker preparation generates container files. WSL uses an initialized installation. Remote verification queries the supplied endpoint. The operator may omit startup or the bounded wait. |
| Exceptions | Missing genesis data or an unsuccessful start prevents a readiness claim. If the attempts expire, the report leaves synchronization unverified. |
| Postconditions | The report distinguishes local deployment, startup, and synchronization. Validator membership remains a separate chain property. |

### 3.4.3 UC-03: Report Service and Feed Health

Figure 3.4 presents the public health boundary for FR-03. Table 3.3 explains what a visitor can conclude from a partial response.

```mermaid
flowchart LR
    A["Visitor"]
    B["QIE provider"]
    subgraph VG["ValiGuard AI"]
        U(["UC-03 Report Service and Feed Health"])
        P(["Read source availability"])
        R(["Interpret node readiness"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Requests public status| U
    B -->|Returns available telemetry| U
```

*Figure 3.4: UC-03: Report Service and Feed Health*

A visitor needs to establish which parts of the observation path are operating before signing in. The public report distinguishes a running web service from a synchronized node and from a model that is ready to score movements.

*Table 3.3: UC-03: Report Service and Feed Health*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-03 |
| Related Requirement | FR-03 |
| Use Case Name | Report Service and Feed Health |
| Actors | Visitor and QIE provider |
| Description | The visitor checks the service, node, and individual feeds without exposing protected movement history. |
| Preconditions | The Flask process is reachable. The worker may be disabled, and the provider may support only some methods. |
| Main Flow | Read `/health` and `/api/v1/qie/node/status`. Obtain the available node telemetry. Add `model_loaded` and the worker health summary. Display height and synchronization independently. |
| Alternative Flows | An EVM response may provide a height when Tendermint status is unavailable. A supported empty mempool is a successful observation. |
| Exceptions | If the provider supplies no synchronization evidence, the status remains unknown. An unreachable HTTP service prevents a fresh status report. |
| Postconditions | The visitor can identify available and missing signals without a protected session. |

### 3.4.4 UC-04: Collect Network Observations

Figure 3.5 connects FR-04 to the sources of pending and included transactions. Table 3.4 specifies the fallback when a source cannot answer.

```mermaid
flowchart LR
    A["QIE provider"]
    B["Validator operator"]
    subgraph VG["ValiGuard AI"]
        U(["UC-04 Collect Network Observations"])
        P(["Collect execution evidence"])
        R(["Check observation coverage"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Supplies chain activity| U
    B -->|Selects enabled feeds| U
```

*Figure 3.5: UC-04: Collect Network Observations*

The monitoring service must continue to collect pending activity when a block or registry request is slow. The operator uses separate health information for each source to determine whether an apparent lull could have resulted from an outage.

*Table 3.4: UC-04: Collect Network Observations*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-04 |
| Related Requirement | FR-04 |
| Use Case Name | Collect Network Observations |
| Actors | QIE provider and validator operator |
| Description | The service acquires pending observations and included transactions with the evidence available for each source. |
| Preconditions | Live ingestion is enabled. At least one endpoint is configured. A saved height may be available for each chain reader. |
| Main Flow | Sample `unconfirmed_txs` and pending EVM objects independently. Fetch numbered blocks, results, receipts, and available registry evidence. Pass observations to decoding and save progress for completed blocks. |
| Alternative Flows | If the pending block contains no eligible records, inspect the pending portion of `txpool_content`. The public gateway may also supply an explorer snapshot. |
| Exceptions | A failed provider call updates source health and schedules a retry. Incomplete blocks must remain eligible for replay. |
| Postconditions | The worker has either supplied observations with a known source or recorded why a source could not contribute. |

### 3.4.5 UC-05: Decode Asset Movements

The token contract in Figure 3.6 contributes unit information to FR-05. Table 3.5 defines the outcome when the contract cannot supply it.

```mermaid
flowchart LR
    A["QIE provider"]
    B["Token contract"]
    subgraph VG["ValiGuard AI"]
        U(["UC-05 Decode Asset Movements"])
        P(["Resolve asset precision"])
        R(["Identify individual transfers"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Supplies transaction data| U
    B -->|Provides token metadata| U
```

*Figure 3.6: UC-05: Decode Asset Movements*

A single EVM call can move native QIE and several tokens. The analyst needs an independent record of each amount. The receipt identifies the event and its contract even if the symbol or decimals cannot yet be retrieved.

*Table 3.5: UC-05: Decode Asset Movements*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-05 |
| Related Requirement | FR-05 |
| Use Case Name | Decode Asset Movements |
| Actors | QIE provider and token contract |
| Description | The monitor translates heterogeneous network evidence into individually identifiable movements. |
| Preconditions | The service has received a transaction, message, or execution receipt with enough material to establish a parent identity. |
| Main Flow | Derive the parent hash. Decode supported Cosmos and IBC messages or inspect EVM value and successful receipt logs. Associate each movement with its parties, asset, amount, and available route. |
| Alternative Flows | An opaque Tendermint entry receives a deterministic hash. An event without an index can use its transfer ordinal. |
| Exceptions | Discard removed, malformed, or mismatched logs. Preserve an unknown quantity when decimal precision is unavailable. |
| Postconditions | Each accepted movement has a distinct key and retains only the facts that can be established from the observation. |

### 3.4.6 UC-06: Reconcile and Persist Movements

For FR-06, Figure 3.7 identifies the external evidence that can change a movement. Table 3.6 sets out the rules for preserving identity during that change.

```mermaid
flowchart LR
    A["QIE provider"]
    B["Security analyst"]
    subgraph VG["ValiGuard AI"]
        U(["UC-06 Reconcile and Persist Movements"])
        P(["Merge material changes"])
        R(["Follow a movement"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Updates execution evidence| U
    B -->|Needs stable identifiers| U
```

*Figure 3.7: UC-06: Reconcile and Persist Movements*

An explorer may identify a token transfer before the node supplies the native payment that shares its hash. The system must make room for the native payment without breaking the analyst’s existing link to the token report.

*Table 3.6: UC-06: Reconcile and Persist Movements*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-06 |
| Related Requirement | FR-06 |
| Use Case Name | Reconcile and Persist Movements |
| Actors | QIE provider and security analyst |
| Description | The service reconciles evidence about the same movement and preserves its dependent records. |
| Preconditions | The database is writable. An earlier observation may already have a detection, dependent alerts, or an entry in the asset history. |
| Main Flow | Match the normalized movement. Check for new status or richer metadata. Preserve the existing ID, stage the movement and related evidence, and commit before publication. |
| Alternative Flows | Ignore an exact duplicate or a stale pending record. If the bare hash must move to the native payment, assign the token an event suffix and align its history key after commit. |
| Exceptions | A failed write rolls back the session. The worker must withhold the corresponding event and retry from recoverable evidence. |
| Postconditions | The durable identity links the movement to its original reports. A successful rekey leaves the native and token movements distinct. |

### 3.4.7 UC-07: Extract Asset-Specific Features

Figure 3.8 places the historical comparison for FR-07 within the monitoring service. Table 3.7 defines which observations can enter the comparison.

```mermaid
flowchart LR
    A["Security analyst"]
    B["QIE provider"]
    subgraph VG["ValiGuard AI"]
        U(["UC-07 Extract Asset-Specific Features"])
        P(["Select eligible history"])
        R(["Inspect reference evidence"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Needs an asset comparison| U
    B -->|Supplies parties and time| U
```

*Figure 3.8: UC-07: Extract Asset-Specific Features*

Two tokens can share a symbol while using different contracts and denominations. The comparison must select the correct history before computing an amount ratio. Otherwise, an apparently extreme change may simply reflect a change in the asset being measured.

*Table 3.7: UC-07: Extract Asset-Specific Features*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-07 |
| Related Requirement | FR-07 |
| Use Case Name | Extract Asset-Specific Features |
| Actors | Security analyst and QIE provider |
| Description | The system derives a comparable input vector and an interpretable amount reference for the movement under review. |
| Preconditions | A movement has a timestamp and an available asset identity or native fallback. History may be empty. |
| Main Flow | Select the asset extractor. Exclude the same movement and later observations. Calculate normalized value and sender deviation. Encode the UTC hour and weekday as two sine and cosine pairs. |
| Alternative Flows | With one to nine prior positive amounts, use their median for the explanation. With at least ten, use the configured percentile. An empty history records a zero sample count. |
| Exceptions | A missing amount cannot support a positive-volume ratio. A missing sender prevents a sender-specific inference from the frequency feature. |
| Postconditions | The model receives six features. The explanation identifies the available reference and sample size independently of the numerical input. |

### 3.4.8 UC-08: Score Movements and Recover Missing Results

Figure 3.9 relates FR-08 to the availability of a score. Table 3.8 distinguishes recovery of a new movement from preservation of an existing assessment.

```mermaid
flowchart LR
    A["Security analyst"]
    B["QIE provider"]
    subgraph VG["ValiGuard AI"]
        U(["UC-08 Score Movements and Recover Missing Results"])
        P(["Retry unavailable assessments"])
        R(["Read assessment status"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Requests a risk assessment| U
    B -->|Supplies movement context| U
```

*Figure 3.9: UC-08: Score Movements and Recover Missing Results*

A reviewer must be able to distinguish low risk from a failed inference. Retaining a movement during a detector outage allows the service to reassess it later while keeping its execution status available for investigation.

*Table 3.8: UC-08: Score Movements and Recover Missing Results*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-08 |
| Related Requirement | FR-08 |
| Use Case Name | Score Movements and Recover Missing Results |
| Actors | Security analyst and QIE provider |
| Description | The service obtains an advisory risk score or preserves a recoverable record of missing inference. |
| Preconditions | A normalized movement exists. A detector has been selected, although its model artifact may be unavailable. |
| Main Flow | Evaluate the feature vector. Convert the detector result to base risk. Apply the traffic adjustment and contextual rules. Bound the score, generate the reason, and return the evidence. |
| Alternative Flows | If the detector recovers, select eligible unscored movements and process them against the available historical context. |
| Exceptions | When inference fails, preserve a prior valid assessment. Leave a new movement unscored and do not fabricate a Low detection. |
| Postconditions | A successful assessment supplies a score and model context. Any remaining unscored movement is distinguishable in history. |

### 3.4.9 UC-09: Manage Automatic Alerts

The operator in Figure 3.10 reviews a decision made under FR-09. Table 3.9 defines when the system may change the linked automatic report.

```mermaid
flowchart LR
    A["Validator operator"]
    B["Security analyst"]
    subgraph VG["ValiGuard AI"]
        U(["UC-09 Manage Automatic Alerts"])
        P(["Match the automatic report"])
        R(["Inspect alert state"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Reviews automatic findings| U
    B -->|Checks the original trigger| U
```

*Figure 3.10: UC-09: Manage Automatic Alerts*

The same movement can receive a new score after settlement. The operator needs to see whether the initial automatic report remains open, has changed tier, or was already reviewed. A new score must never silently reopen an earlier decision.

*Table 3.9: UC-09: Manage Automatic Alerts*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-09 |
| Related Requirement | FR-09 |
| Use Case Name | Manage Automatic Alerts |
| Actors | Validator operator and security analyst |
| Description | The service maintains the automatic report associated with a detection throughout successive assessments. |
| Preconditions | A valid assessment exists. The detection may already identify an automatic report or retain evidence from an older record. |
| Main Flow | Find the linked report. If this is the first qualifying assessment, open an alert at 40 or above. Update an existing open report when the new assessment still qualifies. |
| Alternative Flows | A drop below 40 closes an open automatic report while retaining its last alerting tier. A resolved report stays closed. A first Low result creates only a detection. |
| Exceptions | If several older reports match the stored trigger, preserve them without choosing one arbitrarily or opening a duplicate. |
| Postconditions | At most one identifiable automatic report changes. Independent reports retain their own messages and review states. |

### 3.4.10 UC-10: Classify Risk Severity

Figure 3.11 shows the common priority decision required by FR-10. Table 3.10 defines the handling of scored and unscored records.

```mermaid
flowchart LR
    A["Security analyst"]
    B["Validator operator"]
    subgraph VG["ValiGuard AI"]
        U(["UC-10 Classify Risk Severity"])
        P(["Apply tier boundaries"])
        R(["Read the flag"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Needs comparable risk tiers| U
    B -->|Interprets priority| U
```

*Figure 3.11: UC-10: Classify Risk Severity*

A reviewer who opens the same record through the API and the console should obtain the same priority. A common rule also prevents a value exactly on a threshold from acquiring different meanings in the worker and the submission routes.

*Table 3.10: UC-10: Classify Risk Severity*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-10 |
| Related Requirement | FR-10 |
| Use Case Name | Classify Risk Severity |
| Actors | Security analyst and validator operator |
| Description | The system converts a valid numerical assessment into a canonical severity and an actionable flag. |
| Preconditions | The current assessment contains a valid score in the supported interval. Missing assessments are handled separately. |
| Main Flow | Compare the score with 80, then 60, then 40. Select Critical, High, Medium, or Low. Retain a detection for every scored tier. |
| Alternative Flows | The display may describe a Low movement as Normal. The stored and serialized tier remains Low. |
| Exceptions | If inference has no result, bypass the numeric classifier and display the unscored state. |
| Postconditions | The tier and flag agree across the model, movement, and client representation for this assessment. |

### 3.4.11 UC-11: Preserve Assessment Evidence

The audit question in FR-11 concerns which evidence survives a rescore. Figure 3.12 identifies the two perspectives, and Table 3.11 specifies the retained record.

```mermaid
flowchart LR
    A["Security auditor"]
    B["Validator operator"]
    subgraph VG["ValiGuard AI"]
        U(["UC-11 Preserve Assessment Evidence"])
        P(["Retain the first trigger"])
        R(["Retrieve saved features"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Examines an earlier decision| U
    B -->|Compares the latest reason| U
```

*Figure 3.12: UC-11: Preserve Assessment Evidence*

The current model can produce a different reason after an amount becomes known. An auditor needs the initial explanation to reconstruct why an alert was opened, even when the latest result no longer warrants escalation.

*Table 3.11: UC-11: Preserve Assessment Evidence*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-11 |
| Related Requirement | FR-11 |
| Use Case Name | Preserve Assessment Evidence |
| Actors | Security auditor and validator operator |
| Description | The service maintains both current assessment evidence and the historical cause of an automatic report. |
| Preconditions | The movement has a stable ID and a successful score. Existing detection metadata is available when the movement is rescored. |
| Main Flow | Read the previously recorded features. Save the current score, confidence, reason, version, and features. Record the first qualifying score, severity, reason, and linked alert ID when applicable. |
| Alternative Flows | A later assessment updates the current fields and rescore information. Status changes append observed evidence without inventing intermediate states. |
| Exceptions | If legacy evidence cannot identify the original report, the system preserves uncertainty. A failed rescore must leave valid evidence intact. |
| Postconditions | A subsequent exact query can distinguish the first trigger from the latest explanation without invoking the model again. |

### 3.4.12 UC-12: Review the Movement Feed

Figure 3.13 connects the reviewer’s selection to the detail lookup in FR-12. Table 3.12 describes the effect of a new event during a pause.

```mermaid
flowchart LR
    A["Signed-in reviewer"]
    B["QIE provider"]
    subgraph VG["ValiGuard AI"]
        U(["UC-12 Review the Movement Feed"])
        P(["Open movement details"])
        R(["Resume current activity"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Browses recent activity| U
    B -->|Supplies later outcomes| U
```

*Figure 3.13: UC-12: Review the Movement Feed*

A rapidly updating list can shift while a reviewer is selecting a row. Pausing the visible snapshot lets the reviewer inspect a specific payout while the underlying live collection continues to receive new and updated records.

*Table 3.12: UC-12: Review the Movement Feed*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-12 |
| Related Requirement | FR-12 |
| Use Case Name | Review the Movement Feed |
| Actors | Signed-in reviewer and QIE provider |
| Description | The reviewer locates a movement, inspects its recorded assessment, and returns to current activity. |
| Preconditions | The reviewer holds a valid session. Protected history is available even if socket delivery is interrupted. |
| Main Flow | Request 15 recent rows. Merge committed changes by movement ID. Pause the visible list, select a row, and request its exact saved evidence. Resume on the refreshed first page. |
| Alternative Flows | The reviewer may search older pages or open the reports associated with the selected movement. API refreshes can replace lost live updates. |
| Exceptions | A failed detail request produces an unavailable state. A missing detection must not trigger a new inference merely to populate the drawer. |
| Postconditions | The reviewer sees the selected record and can return to a current list without duplicating a settlement update. |

### 3.4.13 UC-13: Monitor Validator Operations

Figure 3.14 identifies the sources available for FR-13. Table 3.13 specifies how to present a missing uptime measurement or an estimated voting share.

```mermaid
flowchart LR
    A["Validator operator"]
    B["Consensus provider"]
    subgraph VG["ValiGuard AI"]
        U(["UC-13 Monitor Validator Operations"])
        P(["Read validator statistics"])
        R(["Compare operating signals"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Checks operating conditions| U
    B -->|Returns validator power| U
```

*Figure 3.14: UC-13: Monitor Validator Operations*

An operator who sees a synchronized endpoint still needs evidence that a validator participates in consensus. Recorded stake can provide an estimate of relative weight when chain power is unavailable, but the source of the estimate matters for analysis.

*Table 3.13: UC-13: Monitor Validator Operations*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-13 |
| Related Requirement | FR-13 |
| Use Case Name | Monitor Validator Operations |
| Actors | Validator operator and consensus provider |
| Description | The operator compares service health, transport, and validator telemetry in the console. |
| Preconditions | Public status is reachable. The validator directory and protected statistics require an authenticated session. |
| Main Flow | Read node height, synchronization, pending sources, receipt health, and model status. Identify the active transport. Load validator records and use available chain power. |
| Alternative Flows | When chain power is unavailable, use the supported stake-share calculation and return the source flag in the API. Keep the internal source label out of the console. |
| Exceptions | When uptime is unavailable, preserve an unknown value. Missing consensus evidence prevents a claim of active membership based solely on node synchronization. |
| Postconditions | The operator can distinguish the status of the local monitoring path from the available validator statistics. |

### 3.4.14 UC-14: Analyze Traffic and Risk

Figure 3.15 shows how FR-14 combines operational and analytical information. Table 3.14 identifies the units and populations that the analyst can compare.

```mermaid
flowchart LR
    A["Signed-in analyst"]
    B["QIE provider"]
    subgraph VG["ValiGuard AI"]
        U(["UC-14 Analyze Traffic and Risk"])
        P(["Group parent transactions"])
        R(["Inspect route and timing data"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Requests analytics| U
    B -->|Supplies registry context| U
```

*Figure 3.15: UC-14: Analyze Traffic and Risk*

A reviewer may observe more movements than transactions during the same period. The distinction helps explain why a spike in token transfers need not produce a comparable increase in settled native bridge volume.

*Table 3.14: UC-14: Analyze Traffic and Risk*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-14 |
| Related Requirement | FR-14 |
| Use Case Name | Analyze Traffic and Risk |
| Actors | Signed-in analyst and QIE provider |
| Description | The analyst compares daily activity, bridge attribution, risk distribution, validator routes, and live timing. |
| Preconditions | The caller has a valid session. The stored interval may contain days without traffic or movements without scores. |
| Main Flow | Request the daily statistics and supporting analytics. Group movement rows by date and parent. Sum eligible QIE values, summarize detections, and display route and timing information. |
| Alternative Flows | The analyst can copy a valid registered EVM contract address, inspect stored evaluation metrics, or examine the count of open anomalies. |
| Exceptions | An unavailable analytics request cannot establish zero activity. Missing or invalid timing samples do not establish a latency measurement. |
| Postconditions | The display identifies its units, time windows, denominators, and the availability of valid live samples. |

### 3.4.15 UC-15: Investigate Alert History

The search in Figure 3.16 addresses FR-15. Table 3.15 distinguishes discovery by partial hash from retrieval by exact identifier.

```mermaid
flowchart LR
    A["Signed-in reviewer"]
    B["Validator operator"]
    subgraph VG["ValiGuard AI"]
        U(["UC-15 Investigate Alert History"])
        P(["Validate report filters"])
        R(["Compare trigger and model"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Searches reports| U
    B -->|Examines review status| U
```

*Figure 3.16: UC-15: Investigate Alert History*

Searching by a partial hash can locate several payouts, whereas searching by movement ID isolates the reports for one payout. A reviewer can then determine which report reflects a model finding and which records an independent observation.

*Table 3.15: UC-15: Investigate Alert History*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-15 |
| Related Requirement | FR-15 |
| Use Case Name | Investigate Alert History |
| Actors | Signed-in reviewer and validator operator |
| Description | The reviewer reconstructs the cause, origin, and current status of a report. |
| Preconditions | The user holds a valid bearer token and has selected a search interval, filters, or an exact identifier. |
| Main Flow | Validate IDs, dates, and pagination. Filter alert creation times and other criteria. Sort by creation time and ID in descending order. Return the page and total with the current model context. |
| Alternative Flows | The reviewer may use a partial hash, inspect one alert, or display all reports on one movement. A valid query may return zero matches. |
| Exceptions | Invalid filters return HTTP 400. A failed history request must remain distinguishable from an empty result. |
| Postconditions | The reviewer sees the matching reports, their console reason headings (with exact `alert_origin` values in the API), and any difference between the trigger and the current assessment. The search changes no review state. |

### 3.4.16 UC-16: Authenticate a Wallet Session

Figure 3.17 identifies the holder and signer involved in FR-16. Table 3.16 describes how the challenge becomes a session and when verification ends without one.

```mermaid
flowchart LR
    A["Wallet holder"]
    B["Wallet signer"]
    subgraph VG["ValiGuard AI"]
        U(["UC-16 Authenticate a Wallet Session"])
        P(["Verify the challenge"])
        R(["Read session permissions"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Requests access| U
    B -->|Signs the issued message| U
```

*Figure 3.17: UC-16: Authenticate a Wallet Session*

The holder proves control of an address by signing the exact challenge supplied by the service. The application then determines whether that identity may resolve alerts. This division permits two authenticated wallets to have different review privileges.

*Table 3.16: UC-16: Authenticate a Wallet Session*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-16 |
| Related Requirement | FR-16 |
| Use Case Name | Authenticate a Wallet Session |
| Actors | Wallet holder and wallet signer |
| Description | The holder establishes a time-limited session for protected history and live events. |
| Preconditions | The authentication service is reachable, and a compatible wallet or explicitly enabled demonstration signer is available. |
| Main Flow | Request a nonce for the address. Sign the issued message. Submit the address, nonce, and signature. Consume the challenge, verify the recovered signer, and issue the token. Read the profile and join the dashboard room. |
| Alternative Flows | The user may decline the signing request. With wallet context, concurrent authorization failures share one renewal attempt, and each failed request can retry once. |
| Exceptions | Malformed input returns HTTP 400. An expired or consumed challenge or a mismatched signature returns HTTP 401. The holder must request a fresh challenge. |
| Postconditions | A valid session identifies the wallet, expiration, and operator status. No protected session is created on rejection. |

### 3.4.17 UC-17: Record a Manual Alert

An authenticated reporter initiates FR-17 independently of the detector, as shown in Figure 3.18. Table 3.17 specifies how to handle an unseen hash.

```mermaid
flowchart LR
    A["Authenticated reporter"]
    B["Security analyst"]
    subgraph VG["ValiGuard AI"]
        U(["UC-17 Record a Manual Alert"])
        P(["Attach a movement"])
        R(["Review the submitted reason"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Submits a concern| U
    B -->|Inspects the report| U
```

*Figure 3.18: UC-17: Record a Manual Alert*

A human reviewer may identify a concern that the detector has not identified. The report must preserve the reviewer’s words and priority even if the monitor later discovers the movement or changes its automated assessment.

*Table 3.17: UC-17: Record a Manual Alert*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-17 |
| Related Requirement | FR-17 |
| Use Case Name | Record a Manual Alert |
| Actors | Authenticated reporter and security analyst |
| Description | The reporter creates a separately reviewable record for a supplied transaction hash. |
| Preconditions | A valid token, a transaction hash, an actionable severity, and a reason are available. |
| Main Flow | Submit the report to `POST /api/v1/bridge/alert`. Validate the severity. Locate the associated movement, create the alert with its own identifier, commit, and announce it. |
| Alternative Flows | For an unknown hash, create a provisional parent for referential integrity. Later chain evidence establishes the actual observed lifecycle. |
| Exceptions | Low or unrecognized severity is rejected. If the database write fails, the report cannot be announced as committed. |
| Postconditions | The manual record retains its own message and resolution state independently of automated scoring. |

### 3.4.18 UC-18: Resolve Selected Alerts

Figure 3.19 shows the authority required by FR-18. Table 3.18 defines which reports a single or bulk operation can close.

```mermaid
flowchart LR
    A["Authorized operator"]
    B["Signed-in reviewer"]
    subgraph VG["ValiGuard AI"]
        U(["UC-18 Resolve Selected Alerts"])
        P(["Check operator permission"])
        R(["Refresh review status"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Selects open reports| U
    U -->|Announces closure| B
```

*Figure 3.19: UC-18: Resolve Selected Alerts*

An analyst may close one concern while another concern about the same movement remains unresolved. The operator selects alert IDs explicitly. This choice preserves the independent decisions recorded for reports that happen to share a parent.

*Table 3.18: UC-18: Resolve Selected Alerts*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-18 |
| Related Requirement | FR-18 |
| Use Case Name | Resolve Selected Alerts |
| Actors | Authorized operator and signed-in reviewer |
| Description | The operator records completion of one investigation or a selected group of investigations. |
| Preconditions | The server recognizes a valid session with operator permission. The operator has identified the relevant alert IDs. |
| Main Flow | Validate the operator and selection. Locate the target or matching open records. Record resolution times, commit the change, and publish the affected IDs. Refresh the open count. |
| Alternative Flows | A bulk request omits already closed or absent records from its resolved count. A valid selection with no open matches can change zero records. |
| Exceptions | Invalid authentication returns 401. An authenticated nonoperator receives 403. A missing individual alert returns 404. A malformed bulk selection returns 400. |
| Postconditions | Only the selected matching reports change. Their movement scores and execution states remain intact. |

### 3.4.19 UC-19: Assess Submitted Transactions

Figure 3.20 identifies the submitted evidence for FR-19. Table 3.19 explains why the two submission routes can return different status codes for the same model outage.

```mermaid
flowchart LR
    A["Authenticated API client"]
    B["Security analyst"]
    subgraph VG["ValiGuard AI"]
        U(["UC-19 Assess Submitted Transactions"])
        P(["Check hash uniqueness"])
        R(["Read an advisory decision"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Submits transaction evidence| U
    B -->|Retrieves the result| U
```

*Figure 3.20: UC-19: Assess Submitted Transactions*

A client may need a stored score or a binary review decision. The distinction becomes important during model downtime, when preserving the observation is useful but a positive validation result would be unsupported.

*Table 3.19: UC-19: Assess Submitted Transactions*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-19 |
| Related Requirement | FR-19 |
| Use Case Name | Assess Submitted Transactions |
| Actors | Authenticated API client and security analyst |
| Description | The client submits a transaction to the common persistence path and receives the result appropriate to the requested resource. |
| Preconditions | A valid session and transaction hash are available. Cross-chain validation also requires source and destination chains and a positive amount. |
| Main Flow | Validate the submission, check for an existing hash, and score the new observation. Commit its evidence. For validation, return true below 40 and false at or above 40 when a result exists. |
| Alternative Flows | The scoring route can return HTTP 200 with `model_available=false` and a null score. Validation returns HTTP 503 with `MODEL_UNAVAILABLE` after preserving the observation. |
| Exceptions | A duplicate hash returns HTTP 409. A malformed request is rejected before the service can make a supported decision. |
| Postconditions | The client can retrieve an accepted movement by ID. A validation result expresses the review policy and provides no consensus authorization. |

### 3.4.20 UC-20: Distribute Committed Events

Figure 3.21 distinguishes the subscriber and external receiver in FR-20. Table 3.20 defines the consequences of a failed commit or delivery.

```mermaid
flowchart LR
    A["Dashboard subscriber"]
    B["Webhook receiver"]
    subgraph VG["ValiGuard AI"]
        U(["UC-20 Distribute Committed Events"])
        P(["Check subscriber eligibility"])
        R(["Receive committed changes"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Opens a live session| U
    U -->|Sends alert notifications| B
```

*Figure 3.21: UC-20: Distribute Committed Events*

Live delivery is useful only if a reviewer can retrieve the same change from history. The service therefore places the commit before the notification and allows a missed live message to be recovered through a subsequent query.

*Table 3.20: UC-20: Distribute Committed Events*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-20 |
| Related Requirement | FR-20 |
| Use Case Name | Distribute Committed Events |
| Actors | Dashboard subscriber and webhook receiver |
| Description | The service sends eligible clients the changes committed by the worker and protected API routes. |
| Preconditions | The subscriber has presented a valid token to Socket.IO. A webhook URL is optional. A committed change or periodic status sample is available. |
| Main Flow | Validate room membership. Identify the applicable transaction, anomaly, alert, resolution, or status event. Remove expired sessions and emit the event. Dispatch configured alert notifications asynchronously. |
| Alternative Flows | A disconnected console can reload authoritative history. Status broadcasts carry telemetry and do not require a movement write. |
| Exceptions | A failed database transaction suppresses its notification. An expired socket loses access. A webhook timeout does not undo the committed report. |
| Postconditions | Eligible listeners can reconcile the event by its durable ID. The database remains the source of record if an external receiver fails. |

### 3.4.21 UC-21: Retrieve Account and Validator Details

The caller in Figure 3.22 chooses between account and validator information under FR-21. Table 3.21 specifies the two access policies.

```mermaid
flowchart LR
    A["Account viewer"]
    B["QIE provider"]
    subgraph VG["ValiGuard AI"]
        U(["UC-21 Retrieve Account and Validator Details"])
        P(["Select the lookup policy"])
        R(["Inspect available details"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Requests an address lookup| U
    B -->|Returns account or validator data| U
```

*Figure 3.22: UC-21: Retrieve Account and Validator Details*

An account balance answers a different question from validator membership. A successful lookup that reports zero is also different from a failed lookup whose numeric fallback happens to be zero. The caller must consider the provider outcome.

*Table 3.21: UC-21: Retrieve Account and Validator Details*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-21 |
| Related Requirement | FR-21 |
| Use Case Name | Retrieve Account and Validator Details |
| Actors | Account viewer and QIE provider |
| Description | The caller obtains the available balance or detailed validator information for an address. |
| Preconditions | An address is available. The detailed validator route additionally requires an authenticated session. |
| Main Flow | Choose the account or validator resource. Apply its access rule and query the QIE manager. Return the account denomination and success indicator or the validator details and presence indicator. |
| Alternative Flows | A successful account query may return a genuine zero. A validator lookup may report `found=false` with no details. |
| Exceptions | A missing validator address produces an input error. A provider failure must remain distinguishable from a measured balance. |
| Postconditions | The caller has the available evidence for the specified address. The lookup alters neither funds nor membership. |

### 3.4.22 UC-22: Relay a Signed Transaction

Figure 3.23 identifies which participant supplies the signed bytes for FR-22. Table 3.22 separates an invalid request from provider rejection.

```mermaid
flowchart LR
    A["Authenticated client"]
    B["QIE EVM node"]
    subgraph VG["ValiGuard AI"]
        U(["UC-22 Relay a Signed Transaction"])
        P(["Check the envelope"])
        R(["Inspect the provider result"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Supplies signed bytes| U
    B -->|Returns submission status| U
```

*Figure 3.23: UC-22: Relay a Signed Transaction*

Transaction relay is a separate client-initiated operation. An alert cannot authorize a broadcast. The caller must distinguish transport success, acceptance by a provider, and later execution evidence for a transaction.

*Table 3.22: UC-22: Relay a Signed Transaction*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-22 |
| Related Requirement | FR-22 |
| Use Case Name | Relay a Signed Transaction |
| Actors | Authenticated client and QIE EVM node |
| Description | The service forwards an already signed EVM payload and exposes the response from the configured provider. |
| Preconditions | The client has an authenticated session and a signed payload prepared outside the monitoring service. |
| Main Flow | Receive `raw_tx` through the protected broadcast resource. Check its hexadecimal prefix, minimum length, and characters. Forward the signed bytes through the node manager and return the provider result. |
| Alternative Flows | The provider may decline a syntactically acceptable submission. The client examines the enclosed result and any returned hash. |
| Exceptions | A missing session prevents relay. An invalid nonempty raw envelope is rejected before a provider call. A provider error cannot establish inclusion. |
| Postconditions | The caller receives submission evidence only. Execution and monitoring remain separate processes. |

### 3.4.23 UC-23: Launch an Isolated Monitoring Session

The deployment operator in Figure 3.24 selects the data environment for FR-23. Table 3.23 specifies the consequences of incompatible startup options.

```mermaid
flowchart LR
    A["Deployment operator"]
    B["Application host"]
    subgraph VG["ValiGuard AI"]
        U(["UC-23 Launch an Isolated Monitoring Session"])
        P(["Check database separation"])
        R(["Verify service readiness"])
        U -->|involves| P
        U -->|supports| R
    end
    A -->|Chooses the runtime mode| U
    B -->|Runs selected services| U
```

*Figure 3.24: UC-23: Launch an Isolated Monitoring Session*

The operator may need a repeatable demonstration on the same workstation used for live monitoring. The launcher must keep demonstration writes and progress markers separate so that a later live run can resume from its own state.

*Table 3.23: UC-23: Launch an Isolated Monitoring Session*

| Field | Specification |
| --- | --- |
| Use Case ID | UC-23 |
| Related Requirement | FR-23 |
| Use Case Name | Launch an Isolated Monitoring Session |
| Actors | Deployment operator and application host |
| Description | The operator starts the monitoring application with a data source and service configuration appropriate to the intended session. |
| Preconditions | Python and frontend dependencies are installed. The selected database is writable, and the required service ports are available. |
| Main Flow | Choose live or demonstration mode. Validate the database selection and options. Run migrations, start Flask, wait for its health response, and start the console. |
| Alternative Flows | Demonstration mode disables live ingestion and checkpoints. The optional simulator requires demonstration mode. The operator may suppress automatic browser launch. |
| Exceptions | Identical live and demonstration database URLs prevent demonstration startup. In live mode the launcher ignores a simulator request and continues with live ingestion. Failed migration or readiness checks prevent normal startup. |
| Postconditions | The selected environment serves the intended data, and a demonstration cannot advance the configured live checkpoint. |

<!-- PAGE BREAK -->

**Chapter 4**

**Design**

**Chapter Overview**

The design translates each requirement into a flow of data, a set of decisions, and a sequence of interactions. It explains how the system preserves movement identity, separates the first alert trigger from later assessments, and communicates incomplete evidence to its users.

<!-- PAGE BREAK -->

# Chapter 4: Design

The design centers on a stable movement record. Network providers can revise their evidence, a model can return a different assessment, and an operator can close a report. Each change has its own rules. The architecture and data model establish those rules before the behavioral diagrams show how individual components enforce them.

## 4.1 Architecture Diagram

Figure 4.1 organizes the system into six layers. The external sources supply evidence. Ingestion and orchestration acquire that evidence and manage the selected node. The intelligence layer computes features and risk. The application layer coordinates access and writes. Persistence retains the record, and presentation supports investigation.

```mermaid
flowchart TB
    subgraph Ext["External sources"]
        Net["Tendermint, EVM, explorer and Cosmos REST"]
    end
    subgraph Ops["Ingestion and orchestration"]
        Setup["Setup CLI"] -->|sync checks| Node["Node manager"]
        Node -->|observations| Worker["Pending readers and chain loop"]
    end
    subgraph Core["Application and API"]
        Score["Shared scoring service"]
        Events["Socket manager"]
        API["Flask and wallet authentication"]
        API -->|submitted movements| Score
    end
    subgraph ML["AI intelligence"]
        Model["Anomaly model"] --> Detect["Isolation Forest"]
        Model --> Features["Asset history and watchlist"]
    end
    subgraph Data["Persistence"]
        Store[("SQLAlchemy with PostgreSQL or SQLite")]
    end
    subgraph View["Presentation"]
        Web["Next.js console and movement details"]
    end
    Net -->|chain evidence| Node
    Worker -->|movements| Score
    Score -->|feature context| Model
    Score -->|atomic write| Store
    Store -->|history| API
    API -->|query results| Web
    Score -->|after commit| Events
    Events -->|updates| Web
    Score -.->|committed alert callback| Hook["Optional webhook"]
```

*Figure 4.1: Layered architecture of ValiGuard AI*

The CLI and monitoring worker share the node manager but operate independently. The worker and submission resources converge on `score_and_persist_transaction`. That function can stage a movement, a detection, and an alert inside one caller-owned database session. After commit, the application can notify authenticated subscribers and a configured webhook. A new browser session reconstructs the same investigation from the database.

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
| `severity` | SeverityLevel | Required, indexed, default `LOW` | The current score determines this tier. The tiers are LOW, MEDIUM, HIGH, and CRITICAL. |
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
| `severity` | SeverityLevel | Required, indexed, default `MEDIUM` | New anomaly reports use an actionable tier. The schema also accommodates Low. The tiers are LOW, MEDIUM, HIGH, and CRITICAL. |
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

The context diagram identifies the information exchanged across the product boundary. The Level 1 diagram decomposes those exchanges into processes and stores. Both views distinguish observed chain evidence from user requests that change the local review record.

### 4.3.1 Level 0 Context Diagram

Figure 4.3 treats ValiGuard AI as a single process. Its external interfaces carry setup options, signatures, chain evidence, analytical requests, signed submissions, review actions, and alert notifications.

```mermaid
flowchart LR
    Operator["Validator operator or auditor"]
    System(["0. ValiGuard AI"])
    Node["QIE node and network data providers"]
    Wallet["Browser wallet"]
    Operator -->|options, queries, reports and signed payloads| System
    System -->|source health, movement history and alert reasons| Operator
    System -->|optional alert notification| Receiver["Webhook receiver"]
    System -->|RPC requests or signed submissions| Node
    Node -->|pending movements, blocks, outcomes, status| System
    System -->|challenge message| Wallet
    Wallet -->|signed challenge| System
```

*Figure 4.3: Level 0 data flow diagram*

The operator and auditor receive status, recorded evidence, and review results. A wallet returns a signed message for session establishment. The QIE provider supplies execution evidence and can accept a distinct, explicitly requested submission. The webhook consumes an alert notification without becoming a source of execution status.

### 4.3.2 Level 1 Data Flow Diagram

Figure 4.4 separates authentication, node operations, acquisition, assessment, review, and distribution. A read of stored evidence can finish without invoking the detector or contacting the wallet again.

```mermaid
flowchart TB
    U["Operator or client"] -->|address| P1(["1.0 Establish session"])
    P1 -->|challenge| W["Wallet"]
    W -->|signature| P1
    P1 -->|claims| P5(["5.0 Serve queries and decisions"])
    U -->|settings| P2(["2.0 Prepare and check node"])
    P2 -->|probe| Q["QIE providers"]
    Q -->|status| P2
    P2 -->|readiness| R["Operator or client"]
    Q -->|chain observations| P3(["3.0 Normalize observations"])
    P3 <-->|heights| D1[("D1 Checkpoints")]
    P3 -->|registries| D3[("D3 Application data")]
    P3 -->|movements| P4(["4.0 Reconcile and assess"])
    D2[("D2 Detector")] -->|model| P4
    P4 <-->|asset samples| D4[("D4 Histories")]
    P4 <-->|records and scores| D3
    U -->|queries and actions| P5
    P5 -->|submitted movements| P4
    P5 <-->|submissions and results| Q
    P5 <-->|records and decisions| D3
    P5 -->|results| R
    P4 -->|accepted updates| P6(["6.0 Distribute events"])
    P5 -->|review changes| P6
    P6 -->|events| R
    P6 -->|alerts| H["Webhook receiver"]
```

*Figure 4.4: Level 1 decomposition of monitoring and review*

The operator or client appears twice to separate requests from returned evidence. Both symbols represent the same external role. The checkpoint store records progress independently of the application tables. The detector artifact is read during model initialization, while the per-asset histories change as movements arrive. Only committed movement or review changes enter the corresponding event path. The operator can compare those events with a later read of the application database.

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

The activities model decisions inside the system boundary. Each diagram follows one invocation or one work item. A finish node ends that operation even if the application continues to process other observations. Each AD identifier has the same suffix as its requirement and use case.

### 4.5.1 AD-01: Prepare the Node Host

Figure 4.6 traces the initial target decision. The resource checks apply only to the native installation branch.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read CLI options"]
    N2["Resolve target"]
    N3{"Preview only?"}
    N4["Return selected target"]
    N5{"Native target?"}
    N6["Check cores, RAM, and disk"]
    N7{"Capacity sufficient?"}
    N8["Install and verify qied"]
    N9["Report preparation result"]
    N10["Stop with resource failure"]
    N11["Pass target to runtime checks"]
    N1 --> N2 --> N3
    N3 -->|Yes| N4
    N3 -->|No| N5
    N5 -->|Yes| N6
    N5 -->|No| N11
    N6 --> N7
    N7 -->|Yes| N8
    N7 -->|No| N10
    N8 --> N9
    N4 --> T([Finish])
    N9 --> T([Finish])
    N10 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.6: AD-01: Prepare the Node Host*

An explicit target takes precedence. Automatic selection chooses local installation on Linux. On other hosts, a configured external endpoint takes priority. Otherwise, the resolver tries Docker, then WSL on Windows, and finally remote verification. A dry run identifies this choice before native resource checks or installation. The operator can therefore inspect an automatic selection without treating the preview as evidence that the binary works.

### 4.5.2 AD-02: Configure and Verify a Node

The operator can stop after preparation, after startup, or after a synchronization check. Figure 4.7 identifies the evidence available at each stopping point.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read selected target"]
    N2{"Remote endpoint?"}
    N3["Probe configured URL"]
    N4["Prepare configuration for target"]
    N5{"Preparation successful?"}
    N6["Report setup failure"]
    N7{"Start requested?"}
    N8["Report preparation only"]
    N9["Start service"]
    N10{"Start succeeded?"}
    N11{"Wait enabled?"}
    N12["Report startup only"]
    N13["Check loopback with retry limit"]
    N14["Return observed sync result"]
    N1 --> N2
    N2 -->|Yes| N3
    N2 -->|No| N4
    N3 --> N14
    N4 --> N5
    N5 -->|No| N6
    N5 -->|Yes| N7
    N7 -->|No| N8
    N7 -->|Yes| N9
    N9 --> N10
    N10 -->|No| N6
    N10 -->|Yes| N11
    N11 -->|No| N12
    N11 -->|Yes| N13
    N13 --> N14
    N6 --> T([Finish])
    N8 --> T([Finish])
    N12 --> T([Finish])
    N14 --> T([Finish])
```

*Figure 4.7: AD-02: Configure and Verify a Node*

Native preparation writes the node configuration and initializes genesis. Docker preparation generates the Dockerfile and Compose configuration. WSL startup checks for the initialized binary and node home. Local verification targets loopback even if the monitoring gateway points elsewhere. The default setup wait permits 12 attempts at five-second intervals. A remote check without waiting still performs a single probe.

### 4.5.3 AD-03: Report Service and Feed Health

A public status request queries several sources on different schedules. Figure 4.8 shows which missing responses leave synchronization unknown.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Receive public request"]
    N2{"Cached telemetry current?"}
    N3["Read cached observation"]
    N4["Probe enabled interfaces"]
    N5{"Height available?"}
    N6["Record missing height"]
    N7["Retain reported height"]
    N8{"Explicit sync evidence?"}
    N9["Record sync state"]
    N10["Mark sync unknown"]
    N11["Attach model and feed status"]
    N12["Return health response"]
    N1 --> N2
    N2 -->|Yes| N3
    N2 -->|No| N4
    N4 --> N5
    N5 -->|No| N6
    N5 -->|Yes| N7
    N6 --> N8
    N7 --> N8
    N8 -->|Yes| N9
    N8 -->|No| N10
    N9 --> N11
    N10 --> N11
    N3 --> N11
    N11 --> N12
    N12 --> T([Finish])
```

*Figure 4.8: AD-03: Report Service and Feed Health*

The service can return health information while one upstream provider is unavailable. The payload distinguishes `tendermint_mempool`, `evm_mempool`, and `evm_receipts` when the worker supplies those signals. An empty monitored mempool means the provider responded successfully. A disabled or unsupported method offers no such evidence. The cache limits repeated upstream work, so two successive browser refreshes may represent the same probe.

### 4.5.4 AD-04: Collect Network Observations

Figure 4.9 separates the two pending readers from the block-processing loop. A pending entry can arrive while the loop is waiting for a receipt.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Start enabled readers"]
    N2["Run enabled streams concurrently"]
    N3["Read unconfirmed entries"]
    N4["Read pending EVM block"]
    N5{"Eligible objects present?"}
    N6["Check pending pool fallback"]
    N7["Publish source health"]
    N8["Read blocks and receipts"]
    N9{"Evidence complete or deferral limit reached?"}
    N10["Defer height"]
    N11["Process snapshot and movements"]
    N12["Advance completed height"]
    N13["Submit eligible pending observations"]
    N1 --> N2
    N2 -->|Tendermint| N3
    N2 -->|EVM| N4
    N2 -->|Chain| N8
    N3 --> N7
    N4 --> N5
    N5 -->|No| N6
    N5 -->|Yes| N7
    N6 --> N7
    N7 --> N13
    N8 --> N9
    N9 -->|No| N10
    N9 -->|Yes| N11
    N11 --> N12
    N10 --> T([Finish])
    N12 --> T([Finish])
    N13 --> T([Finish])
```

*Figure 4.9: AD-04: Collect Network Observations*

Each stream repeats independently. A proposed height can occur on an EVM pending object. A real block hash or a block number accompanied by a transaction index establishes inclusion for filtering purposes. If the primary read yields no eligible entries, the worker inspects the pending part of `txpool_content`. Overlapping explorer pages are processed from the oldest entry in the fetched snapshot to the newest.

### 4.5.5 AD-05: Decode Asset Movements

The branches in Figure 4.10 determine whether a parent produces a native payment, a set of token transfers, a decoded message, or an opaque observation.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Derive parent identity"]
    N2{"Message family?"}
    N3["Decode supported bank and IBC messages"]
    N4["Preserve opaque identity"]
    N5["Read native value"]
    N6{"Successful receipt?"}
    N7["Keep available parent evidence"]
    N8["Validate transfer logs"]
    N9["Resolve contract and units"]
    N10{"Precision known?"}
    N11["Scale amount"]
    N12["Leave quantity unknown"]
    N13["Assign movement keys"]
    N1 --> N2
    N2 -->|Cosmos| N3
    N2 -->|Opaque| N4
    N2 -->|EVM| N5
    N5 --> N6
    N6 -->|No| N7
    N6 -->|Yes| N8
    N8 --> N9 --> N10
    N10 -->|Yes| N11
    N10 -->|No| N12
    N11 --> N13
    N12 --> N13
    N7 --> N13
    N4 --> N13
    N3 --> N13
    N13 --> T([Finish])
```

*Figure 4.10: AD-05: Decode Asset Movements*

The opaque Tendermint path derives a SHA-256 identity from raw transaction bytes. A successful EVM receipt may add several ERC-20 `Transfer` events (Vogelsteller & Buterin, 2015). The decoder checks event structure, contract, parent association, removal status, and repeated log indexes. It retrieves symbols and decimals through `eth_call` when possible. A native payment keeps its own amount even if the token metadata request fails.

**Unit conversion.** Let $r$ denote the integer quantity reported by a provider and let $d$ denote the established number of decimal places. The decoder uses equation (4.1) to obtain the display quantity $v$.

$$
v = \frac{r}{10^d} \qquad (4.1)
$$

For native QIE, the scale has 18 decimal places. For a token with six decimal places, a raw quantity of 2,500,000 represents 2.5 token units. Assigning the native scale to this token would drastically understate the quantity. The implementation uses floating-point storage for analytical values, which limits the exact reproduction of very large base-unit integers. An audit that requires full integer precision must consult the original chain evidence.

### 4.5.6 AD-06: Reconcile and Persist Movements

Before modifying a record, the worker must decide whether the incoming evidence adds information. Figure 4.11 shows how that decision protects the existing identity.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Acquire ingestion lock"]
    N2["Find movement by key"]
    N3{"New or richer evidence?"}
    N4["Ignore duplicate or stale state"]
    N5{"Bare key needed for native value?"}
    N6["Rekey existing token in session"]
    N7["Stage movement and assessment"]
    N8{"Commit successful?"}
    N9["Roll back and suppress events"]
    N10["Align renamed history entry"]
    N11["Publish committed update"]
    N12["Release lock"]
    N1 --> N2 --> N3
    N3 -->|No| N4
    N3 -->|Yes| N5
    N5 -->|Yes| N6
    N5 -->|No| N7
    N6 --> N7 --> N8
    N8 -->|No| N9
    N8 -->|Yes| N10
    N10 --> N11 --> N12
    N9 --> N12
    N4 --> N12
    N12 --> T([Finish])
```

*Figure 4.11: AD-06: Reconcile and Persist Movements*

An EVM movement uses a lowercased parent hash. Additional token movements receive `#logN` for a decimal log index or `#ttN` for an ordinal when the index is absent. Additional messages can receive `#msgN`. A token that originally occupied the bare hash can move to a suffix when a later source establishes native value. The stable primary key preserves dependent rows. The worker aligns the in-memory key only after the database accepts the change.

### 4.5.7 AD-07: Extract Asset-Specific Features

Figure 4.12 distinguishes the numerical input used for inference from the historical amount shown to the reviewer. These values can differ substantially during startup.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Select asset extractor"]
    N2["Exclude later and matching observations"]
    N3["Count prior positive amounts"]
    N4{"At least ten values?"}
    N5["Use percentile reference"]
    N6{"Any prior values?"}
    N7["Use median for explanation"]
    N8["Record empty baseline"]
    N9["Apply startup transform"]
    N10["Scale by percentile"]
    N11["Compute sender and time features"]
    N12["Store current observation once"]
    N13["Return vector and evidence"]
    N1 --> N2 --> N3 --> N4
    N4 -->|Yes| N5
    N4 -->|No| N6
    N5 --> N10
    N6 -->|Yes| N7
    N6 -->|No| N8
    N7 --> N9
    N8 --> N9
    N9 --> N11
    N10 --> N11
    N11 --> N12 --> N13
    N13 --> T([Finish])
```

*Figure 4.12: AD-07: Extract Asset-Specific Features*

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

### 4.5.8 AD-08: Score Movements and Recover Missing Results

A missing result raises two separate questions. Figure 4.13 shows when to preserve an earlier assessment and when to schedule a retry for a newly observed movement.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read movement context"]
    N2{"Detector ready?"}
    N3["Evaluate feature vector"]
    N4{"Valid result?"}
    N5["Scale risk for traffic"]
    N6["Apply amount and wallet rules"]
    N7["Bound and explain score"]
    N8{"Prior score available?"}
    N9["Preserve valid evidence"]
    N10["Store unscored movement"]
    N11{"Recovery cycle ready?"}
    N12["Retry the stored movement"]
    N13["Leave eligible for next cycle"]
    N1 --> N2
    N2 -->|Yes| N3
    N2 -->|No| N8
    N3 --> N4
    N4 -->|Yes| N5
    N4 -->|No| N8
    N5 --> N6 --> N7
    N8 -->|Yes| N9
    N8 -->|No| N10
    N10 --> N11
    N11 -->|Yes| N12
    N11 -->|No| N13
    N12 --> N2
    N7 --> T([Finish])
    N9 --> T([Finish])
    N13 --> T([Finish])
```

*Figure 4.13: AD-08: Score Movements and Recover Missing Results*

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

### 4.5.9 AD-09: Manage Automatic Alerts

The first decision in Figure 4.14 concerns ownership of the report. The score controls an update only after the service has established which report it can change.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read detection linkage"]
    N2{"Automatic report state?"}
    N3["Keep closed decision"]
    N4["Preserve ambiguous legacy reports"]
    N5{"First qualifying score?"}
    N6["Create linked report"]
    N7["Retain detection only"]
    N8{"Still actionable?"}
    N9["Update open tier"]
    N10["Close with last alerting tier"]
    N11["Commit related records"]
    N1 --> N2
    N2 -->|Resolved| N3
    N2 -->|Ambiguous| N4
    N2 -->|None| N5
    N2 -->|Open| N8
    N5 -->|Yes| N6
    N5 -->|No| N7
    N8 -->|Yes| N9
    N8 -->|No| N10
    N3 --> N11
    N4 --> N11
    N6 --> N11
    N7 --> N11
    N9 --> N11
    N10 --> N11
    N11 --> T([Finish])
```

*Figure 4.14: AD-09: Manage Automatic Alerts*

The scorer first checks the stored `automatic_alert_id`. For older records, the trigger evidence must identify one report unambiguously. A coincidentally similar manual message cannot justify replacing several possible reports. A falling score closes an identifiable open automatic report below 40. The current detection can therefore be Low while the historical report retains its last qualifying tier.

### 4.5.10 AD-10: Classify Risk Severity

Figure 4.15 traces the descending comparisons that map an available score to a tier. The first branch also protects the distinction between zero and an unavailable result.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read assessment"]
    N2{"Score present?"}
    N3["Show unscored state"]
    N4{"At least 80?"}
    N5["Critical"]
    N6{"At least 60?"}
    N7["High"]
    N8{"At least 40?"}
    N9["Medium"]
    N10["Low"]
    N11["Mark actionable"]
    N12["Clear current flag"]
    N13["Record detection"]
    N1 --> N2
    N2 -->|No| N3
    N2 -->|Yes| N4
    N4 -->|Yes| N5
    N4 -->|No| N6
    N6 -->|Yes| N7
    N6 -->|No| N8
    N8 -->|Yes| N9
    N8 -->|No| N10
    N5 --> N11
    N7 --> N11
    N9 --> N11
    N10 --> N12
    N11 --> N13
    N12 --> N13
    N3 --> T([Finish])
    N13 --> T([Finish])
```

*Figure 4.15: AD-10: Classify Risk Severity*

The descending comparisons assign a value at a boundary to the higher tier. Because the classifier serves worker and API callers, test doubles can supply fractional values immediately below a boundary even though the production wrapper emits integers. A display label such as Normal represents the Low interval. An unavailable result takes a different path and never enters the numerical scale.

### 4.5.11 AD-11: Preserve Assessment Evidence

The service updates current evidence more often than it records a trigger. Figure 4.16 identifies the fields that must survive a subsequent assessment.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read current detection"]
    N2{"Valid new assessment?"}
    N3["Retain prior assessment"]
    N4["Update current features and reason"]
    N5{"First actionable score?"}
    N6["Capture trigger fields"]
    N7["Keep existing trigger if present"]
    N8["Attach automatic ID when known"]
    N9["Merge observed status changes"]
    N10["Persist assessment evidence"]
    N1 --> N2
    N2 -->|No| N3
    N2 -->|Yes| N4
    N4 --> N5
    N5 -->|Yes| N6
    N5 -->|No| N7
    N6 --> N8
    N7 --> N8
    N8 --> N9 --> N10
    N3 --> T([Finish])
    N10 --> T([Finish])
```

*Figure 4.16: AD-11: Preserve Assessment Evidence*

The trigger captures the first qualifying reason, score, and severity. The current assessment records the latest model output, including confidence and version. The feature document can also retain a token log index, the reference sample, the traffic adjustment, a watchlist match, and a rescore count. The status history records observed changes only. These fields support comparison of two decisions without implying a complete archive of every historical feature vector.

### 4.5.12 AD-12: Review the Movement Feed

In Figure 4.17, an incoming update can change the underlying collection even while the reviewer is reading a frozen list.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Load 15 recent rows"]
    N2{"Reviewer action?"}
    N3["Capture visible snapshot"]
    N4["Merge event by movement ID"]
    N5{"Paused?"}
    N6["Count new arrivals only"]
    N7["Refresh displayed row"]
    N8["Fetch selected ID"]
    N9["Show saved evidence"]
    N10["Refresh first page"]
    N11["Display current list"]
    N1 --> N2
    N2 -->|Pause| N3
    N2 -->|Event| N4
    N2 -->|Inspect| N8
    N2 -->|Resume| N10
    N4 --> N5
    N5 -->|Yes| N6
    N5 -->|No| N7
    N8 --> N9
    N10 --> N11
    N3 --> T([Finish])
    N6 --> T([Finish])
    N7 --> T([Finish])
    N9 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.17: AD-12: Review the Movement Feed*

The snapshot anchors the visible selection while traffic continues to arrive. An update for an existing ID can change its status without becoming a second movement. The drawer asks for `transaction_id` and `limit=1` so that the selected evidence remains independent of the current page order. The copy control returns the parent blockchain hash. The alert lookup deliberately uses the more specific movement ID.

### 4.5.13 AD-13: Monitor Validator Operations

A successful status request can precede authentication. Figure 4.18 identifies the additional protected query needed to inspect validator participation.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read public status"]
    N2["Identify browser transport"]
    N3{"Valid session?"}
    N4["Show public telemetry"]
    N5["Load validators and power"]
    N6{"Chain power available?"}
    N7["Use chain values"]
    N8["Compute supported stake shares"]
    N9["Return power source flag"]
    N10["Preserve unknown uptime"]
    N11["Display validator rows"]
    N1 --> N2 --> N3
    N3 -->|No| N4
    N3 -->|Yes| N5
    N5 --> N6
    N6 -->|Yes| N7
    N6 -->|No| N8
    N7 --> N9
    N8 --> N9
    N9 --> N10 --> N11
    N4 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.18: AD-13: Monitor Validator Operations*

The console can receive live events through WebSocket or Socket.IO polling and can also refresh through ordinary API reads. A functioning transport indicates that the browser can reach the service. It says little about the latest block a provider can supply. The validator view likewise distinguishes recorded stake, reported power, and measured uptime. The API exposes the power source so an analyst can identify estimates during an export or investigation.

### 4.5.14 AD-14: Analyze Traffic and Risk

Figure 4.19 groups the measures according to their denominators and time windows. The choice of measure determines whether the service counts parents, movements, detections, or timed events.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Select analytical view"]
    N2{"Requested measure?"}
    N3["Group by day and parent"]
    N4["Count movements and sum native QIE"]
    N5["Apply settled bridge criteria"]
    N6["Count detections by tier"]
    N7["Exclude unscored rows from scored share"]
    N8["Collect timed live events"]
    N9["Keep latest 100 valid samples"]
    N10["Read validator and route data"]
    N11["Render unit-labeled results"]
    N1 --> N2
    N2 -->|Traffic| N3
    N2 -->|Risk| N6
    N2 -->|Timing| N8
    N2 -->|Routes| N10
    N3 --> N4 --> N5 --> N11
    N6 --> N7 --> N11
    N8 --> N9 --> N11
    N10 --> N11
    N11 --> T([Finish])
```

*Figure 4.19: AD-14: Analyze Traffic and Risk*

A seven-day bucket counts distinct parent hashes as `tx_count` and movement rows as `total_transactions`. The `total_volume` field concerns observed native QIE. The `bridge_volume` field additionally requires confirmation and bridge attribution through a linked bridge, a configured or registered contract party, or a normalized IBC route. The risk distribution uses detection time. It can therefore change on a different day from the original observation.

**Analytical denominators.** Let $L$ denote the number of Low records and $S$ the number of scored records in the same population. When $S$ is positive, equation (4.7) defines the low-risk share shown for that population.

$$
P_{\mathrm{low}}=100\,\frac{L}{S} \qquad (4.7)
$$

If eight of ten scored records are Low and another five observations lack a score, the low-risk share is 80 percent. The five missing assessments belong in a separate count. The recent open-anomaly measure counts distinct currently flagged movements with at least one unresolved Medium, High, or Critical anomaly report created in the preceding 24 hours. Two qualifying reports on one movement contribute one to that count.

### 4.5.15 AD-15: Investigate Alert History

An investigator may begin with a date range and later obtain the exact report ID. Figure 4.20 shows how both searches reach the same ordered history.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Read report filters"]
    N2{"IDs and page valid?"}
    N3["Return input error"]
    N4["Normalize dates to UTC"]
    N5["Apply ID and text criteria"]
    N6["Order and page results"]
    N7{"Query succeeded?"}
    N8["Report unavailable history"]
    N9{"Any matches?"}
    N10["Display empty results"]
    N11["Compare origin and reasons"]
    N1 --> N2
    N2 -->|No| N3
    N2 -->|Yes| N4
    N4 --> N5 --> N6 --> N7
    N7 -->|No| N8
    N7 -->|Yes| N9
    N9 -->|No| N10
    N9 -->|Yes| N11
    N3 --> T([Finish])
    N8 --> T([Finish])
    N10 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.20: AD-15: Investigate Alert History*

Exact `alert_id` and `transaction_id` values must be positive integers below $2^{63}$. A partial `tx_hash` match ignores case. Creation dates accept ISO 8601 values and normalize explicit offsets to UTC. A date-only upper bound includes the entire specified day. The service sorts first by descending `created_at` and then by descending `id`. Its default limit is 50, its permitted range is 1 to 100, and the offset must be nonnegative.

### 4.5.16 AD-16: Authenticate a Wallet Session

Figure 4.21 follows a sign-in attempt from address selection to room admission. Declining the wallet request ends the interaction before a session exists.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Request address"]
    N2["Issue challenge"]
    N3{"Holder approves signature?"}
    N4["Remain signed out"]
    N5["Submit address, nonce, and signature"]
    N6["Consume stored challenge"]
    N7{"Current message and matching signer?"}
    N8["Reject and require fresh challenge"]
    N9["Issue 24-hour token"]
    N10["Read session permissions"]
    N11["Join authenticated room"]
    N1 --> N2 --> N3
    N3 -->|No| N4
    N3 -->|Yes| N5
    N5 --> N6 --> N7
    N7 -->|No| N8
    N7 -->|Yes| N9
    N9 --> N10 --> N11
    N4 --> T([Finish])
    N8 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.21: AD-16: Authenticate a Wallet Session*

The nonce store accepts the address and challenge as a pair. Verification consumes that pair before signer recovery. A failed signature therefore requires a newly issued message. On success, the browser stores the bearer token locally and presents it as `auth.token` for the socket connection. The profile reports effective permissions. The resolution endpoint still makes its own authorization decision when invoked.

### 4.5.17 AD-17: Record a Manual Alert

The database requires a parent movement for every report. The missing-parent branch in Figure 4.22 allows a reporter to record a concern before the live worker encounters the hash.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Receive authenticated report"]
    N2{"Actionable severity and valid fields?"}
    N3["Reject invalid report"]
    N4["Locate movement by hash"]
    N5{"Movement exists?"}
    N6["Use existing ID"]
    N7["Create provisional parent"]
    N8["Store independent message and tier"]
    N9{"Commit succeeds?"}
    N10["Return failure without publication"]
    N11["Publish alert and return ID"]
    N1 --> N2
    N2 -->|No| N3
    N2 -->|Yes| N4
    N4 --> N5
    N5 -->|Yes| N6
    N5 -->|No| N7
    N6 --> N8
    N7 --> N8
    N8 --> N9
    N9 -->|No| N10
    N9 -->|Yes| N11
    N3 --> T([Finish])
    N10 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.22: AD-17: Record a Manual Alert*

The report route accepts Medium, High, and Critical severity. The storage field allows 500 characters. The service truncates longer reasons and substitutes a default message for empty text. A provisional parent exists to satisfy the foreign key. Its provisional state is excluded from the observed lifecycle when the worker receives the first real evidence. Reporting alone provides no confirmation that a transfer occurred.

### 4.5.18 AD-18: Resolve Selected Alerts

Figure 4.23 places the authorization decision before the distinction between single and bulk closure. Both operations require the same effective permission.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Receive closure request"]
    N2{"Valid session?"}
    N3["Return 401"]
    N4{"Operator permitted?"}
    N5["Return 403"]
    N6{"Request kind?"}
    N7["Find requested alert"]
    N8{"Found?"}
    N9["Return 404"]
    N10["Validate ID list"]
    N11["Select matching open rows"]
    N12["Commit resolution times"]
    N13["Emit changes and return result"]
    N14{"List valid?"}
    N15["Return 400"]
    N1 --> N2
    N2 -->|No| N3
    N2 -->|Yes| N4
    N4 -->|No| N5
    N4 -->|Yes| N6
    N6 -->|Single| N7
    N6 -->|Bulk| N10
    N7 --> N8
    N8 -->|No| N9
    N8 -->|Yes| N12
    N10 --> N14
    N14 -->|No| N15
    N14 -->|Yes| N11
    N11 --> N12 --> N13
    N3 --> T([Finish])
    N5 --> T([Finish])
    N9 --> T([Finish])
    N13 --> T([Finish])
    N15 --> T([Finish])
```

*Figure 4.23: AD-18: Resolve Selected Alerts*

Individual closure addresses a resource by its primary key. Bulk closure selects matching open rows in one transaction. A repeated ID in the input cannot create a second row to close. The response identifies the changed records through `resolved_ids` and `resolved_count`. A reviewer can compare those values with the intended selection before treating a batch as complete.

### 4.5.19 AD-19: Assess Submitted Transactions

The two submission resources share a persistence path. Figure 4.24 locates the later decision that changes the response when the detector is unavailable.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Receive authenticated submission"]
    N2{"Required fields valid?"}
    N3["Reject invalid data"]
    N4{"Hash already stored?"}
    N5["Return conflict"]
    N6["Score and commit observation"]
    N7{"Validation requested?"}
    N8["Return score and availability"]
    N9{"Result available?"}
    N10["Return advisory decision"]
    N11["Return 503 with movement ID"]
    N1 --> N2
    N2 -->|No| N3
    N2 -->|Yes| N4
    N4 -->|Yes| N5
    N4 -->|No| N6
    N6 --> N7
    N7 -->|No| N8
    N7 -->|Yes| N9
    N9 -->|Yes| N10
    N9 -->|No| N11
    N3 --> T([Finish])
    N5 --> T([Finish])
    N8 --> T([Finish])
    N10 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.24: AD-19: Assess Submitted Transactions*

The scoring route requires a transaction hash. Validation also requires the source chain, destination chain, and a positive amount. A duplicate submitted hash yields `DUPLICATE_TX_HASH`. This client contract differs from the worker’s responsibility to merge repeated observations. Because a validation outage can still produce a committed record, a client should check the returned ID before deciding whether any further submission is appropriate.

### 4.5.20 AD-20: Distribute Committed Events

In Figure 4.25, a status sample can enter the delivery path directly. A movement update first requires confirmation that the write succeeded.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Receive event candidate"]
    N2{"Status sample?"}
    N3{"Database commit complete?"}
    N4["Suppress failed change"]
    N5["Remove expired connections"]
    N6["Emit eligible room event"]
    N7{"Alert notification configured?"}
    N8["Dispatch asynchronous request"]
    N9["Record receiver outcome"]
    N10["Complete local delivery"]
    N1 --> N2
    N2 -->|Yes| N5
    N2 -->|No| N3
    N3 -->|No| N4
    N3 -->|Yes| N5
    N5 --> N6 --> N7
    N7 -->|Yes| N8
    N7 -->|No| N10
    N8 --> N9
    N4 --> T([Finish])
    N9 --> T([Finish])
    N10 --> T([Finish])
```

*Figure 4.25: AD-20: Distribute Committed Events*

Committed movement changes can generate `new_transaction`, and qualifying assessments can also produce `new_anomaly`. Alert creation or change uses `new_alert`, while closure uses `alert_resolved`. The status broadcaster supplies `node_status` independently. Webhook transmission has a five-second timeout and does not hold the database transaction open. A notification failure therefore requires delivery investigation without reversing the underlying review decision.

### 4.5.21 AD-21: Retrieve Account and Validator Details

Figure 4.26 separates a public balance request from an authenticated validator query. Each branch has its own indicator of whether the requested information was found.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Choose lookup"]
    N2{"Validator details?"}
    N3["Check session and address"]
    N4{"Authorized and complete?"}
    N5["Reject request"]
    N6["Query validator registry"]
    N7["Return found flag and details"]
    N8["Query account balance"]
    N9{"Provider succeeded?"}
    N10["Return measured balance and unit"]
    N11["Indicate unavailable balance"]
    N1 --> N2
    N2 -->|Yes| N3
    N2 -->|No| N8
    N3 --> N4
    N4 -->|No| N5
    N4 -->|Yes| N6
    N6 --> N7
    N8 --> N9
    N9 -->|Yes| N10
    N9 -->|No| N11
    N5 --> T([Finish])
    N7 --> T([Finish])
    N10 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.26: AD-21: Retrieve Account and Validator Details*

The public balance response includes an address, balance, denomination, and an inner success indicator. The numerical field can have a default even when the provider fails, so a consumer must inspect the indicator before displaying a number. The protected validator resource instead returns an address, `found`, and `details`. A missing address is an input error distinct from a completed lookup with no matching validator.

### 4.5.22 AD-22: Relay a Signed Transaction

A syntactically acceptable payload can still fail at the provider. Figure 4.27 keeps those outcomes distinct from a later execution result.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Receive signed EVM request"]
    N2{"Session valid?"}
    N3["Reject unauthenticated call"]
    N4["Read raw envelope"]
    N5{"Prefix and hexadecimal format valid?"}
    N6["Return format error"]
    N7["Forward signed bytes"]
    N8{"Provider accepted request?"}
    N9["Return provider failure"]
    N10["Return submission hash"]
    N11["Await separate chain evidence"]
    N1 --> N2
    N2 -->|No| N3
    N2 -->|Yes| N4
    N4 --> N5
    N5 -->|No| N6
    N5 -->|Yes| N7
    N7 --> N8
    N8 -->|No| N9
    N8 -->|Yes| N10
    N10 --> N11
    N3 --> T([Finish])
    N6 --> T([Finish])
    N9 --> T([Finish])
    N11 --> T([Finish])
```

*Figure 4.27: AD-22: Relay a Signed Transaction*

The raw EVM branch checks the prefix, minimum length, and hexadecimal content before calling the node manager. These checks cannot establish that the payload will execute. The provider may return an error inside a successful HTTP exchange. A separate structured Cosmos request path exists in the service, but this use case concerns externally signed EVM bytes. The structured path constructs a message with an empty signature list, so it cannot establish that a client signed the transaction.

### 4.5.23 AD-23: Launch an Isolated Monitoring Session

Figure 4.28 shows how the launcher selects storage and handles an unsupported simulation request before starting the application services.

```mermaid
flowchart TD
    S([Start]) --> N1
    N1["Parse launcher flags"]
    N2{"Demo mode?"}
    N3["Ignore any simulator request"]
    N4["Reject shared database URL"]
    N5["Enable live worker"]
    N6{"Distinct database URL?"}
    N7["Disable worker and checkpoints"]
    N8["Migrate selected database"]
    N9{"Migration successful?"}
    N10["Stop startup"]
    N11["Start backend and check health"]
    N12{"Healthy?"}
    N13["Start console"]
    N14["Run simulator only if requested in demo"]
    N1 --> N2
    N2 -->|No| N3
    N3 --> N5
    N2 -->|Yes| N6
    N6 -->|No| N4
    N6 -->|Yes| N7
    N5 --> N8
    N7 --> N8
    N8 --> N9
    N9 -->|No| N10
    N9 -->|Yes| N11
    N11 --> N12
    N12 -->|No| N10
    N12 -->|Yes| N13
    N13 --> N14
    N4 --> T([Finish])
    N10 --> T([Finish])
    N14 --> T([Finish])
```

*Figure 4.28: AD-23: Launch an Isolated Monitoring Session*

The launcher sets `NEXT_PUBLIC_DEMO_MODE` for the console and selects `DEMO_DATABASE_URL` before migrations. It rejects matching live and demo URL strings. Different strings can still identify the same physical database through aliases, so the operator must choose genuinely separate storage. The demo configuration clears `VALIGUARD_CHECKPOINT_PATH` and disables the worker. The optional simulator submits synthetic HTTP traffic only in that mode.

## 4.6 Sequence Diagrams

The sequence models identify the order in which participants exchange requests and results. Conditional fragments separate normal execution from failure or recovery. A loop represents repeated work within one interaction. The service labels refer to logical responsibilities, some of which share the same process.

### 4.6.1 SD-01: Prepare the Node Host

Figure 4.29 orders the host checks and binary request. The binary source receives no request during a preview.

```mermaid
sequenceDiagram
    participant A as Operator
    participant B as Setup manager
    participant C as Host runtime
    participant D as Binary source
    A->>B: Request setup or preview
    B->>C: Identify platform and available runtimes
    C-->>B: Platform and runtime capabilities
    alt Preview requested
        B-->>A: Return resolved target
    else Native installation
        B->>C: Read cores, memory, and free disk
        C-->>B: Resource measurements
        opt All minimum checks pass
            B->>D: Request compatible binary
            D-->>B: Return installation artifact
            B->>C: Install and verify executable
        end
        B-->>A: Report preparation outcome
    end
```

*Figure 4.29: SD-01: Prepare the Node Host*

The setup manager resolves the requested target before it contacts a binary source. A preview ends after resolution. In a native run, the resource result gates the binary request. This ordering lets a test verify the absence of installation calls as well as the text of a failed report.

### 4.6.2 SD-02: Configure and Verify a Node

Only the self-hosted path in Figure 4.30 can start a local service. The remote path begins with an existing endpoint.

```mermaid
sequenceDiagram
    participant A as Operator
    participant B as Setup manager
    participant C as Runtime
    participant D as Node manager
    participant E as QIE endpoint
    A->>B: Apply selected target and options
    alt Self-hosted deployment
        B->>C: Prepare target files and genesis as applicable
        opt Startup enabled
            B->>C: Start qied or container
            C-->>B: Startup result
            opt Waiting enabled and startup succeeded
                B->>D: Check loopback synchronization
                D->>E: Request local status
                E-->>D: Local progress
                D-->>B: Verified or incomplete synchronization
            end
        end
    else Remote target
        B->>D: Check configured remote URLs
        D->>E: Probe remote endpoint
        E-->>D: Remote status
        D-->>B: Remote evidence
    end
    B-->>A: Return target-specific report
```

*Figure 4.30: SD-02: Configure and Verify a Node*

The runtime participates only in a self-hosted deployment. When a bounded wait is requested, the node manager repeats the status exchange until synchronization is verified or the attempt budget is exhausted. A remote endpoint cannot supply the missing startup result of a local process.

### 4.6.3 SD-03: Report Service and Feed Health

The status API in Figure 4.31 can read current feed health without repeating a recent upstream node probe.

```mermaid
sequenceDiagram
    participant A as Browser
    participant B as Status API
    participant C as Node manager
    participant D as Worker
    participant E as Detector
    A->>B: Request node status
    alt Cache expired
        B->>C: Probe supported status interfaces
        C-->>B: Height and available sync evidence
    else Cache valid
        B->>B: Read cached telemetry
    end
    opt Worker available
        B->>D: Read feed health
        D-->>B: Mempool and receipt states
    end
    B->>E: Check loaded state
    E-->>B: Detector readiness
    B-->>A: Return combined public response
```

*Figure 4.31: SD-03: Report Service and Feed Health*

A browser request can reuse cached node information while reading a newer worker summary. The resulting object is a composite observation. A client that receives the same height twice within the cache interval has insufficient evidence to conclude that block production stopped.

### 4.6.4 SD-04: Collect Network Observations

Figure 4.32 uses parallel message groups to show which exchanges can finish while another reader waits for execution evidence.

```mermaid
sequenceDiagram
    participant A as Worker
    participant B as Pending readers
    participant C as QIE manager
    participant D as Chain loop
    participant E as Checkpoint store
    A->>B: Start enabled pending readers
    A->>D: Start block processing
    par Pending path
        B->>C: Request pending transactions
        C-->>B: Objects or unsupported method
        opt No eligible EVM objects
            B->>C: Read pending pool entries
            C-->>B: Pending candidates
        end
        B-->>A: Emit observations and health
    and Block path
        D->>E: Read completed heights
        E-->>D: Stored position if available
        D-->>C: Fetch numbered blocks and receipts
        C->>D: Execution evidence and snapshot data
        D-->>A: Submit observations for processing
        opt Height completed
            D->>E: Save completed height
        end
    end
```

*Figure 4.32: SD-04: Collect Network Observations*

A worker launch creates independent pending readers. The chain loop uses the last completed height for a given database and chain. A restart resumes at the following height. An interrupted height may be read again, which makes the movement-level duplicate check essential.

### 4.6.5 SD-05: Decode Asset Movements

The loop in Figure 4.33 repeats the metadata decision for each eligible transfer event. Failure to identify one token’s precision leaves other amounts usable.

```mermaid
sequenceDiagram
    participant A as Worker
    participant B as Decoder
    participant C as Receipt data
    participant D as Token metadata
    A->>B: Decode parent and supplied evidence
    alt Supported Cosmos or IBC message
        B->>B: Derive parties, denominations, and message keys
    else EVM execution
        B->>C: Inspect outcome and event list
        C-->>B: Receipt fields
        opt Successful receipt
            loop Each eligible transfer log
                B->>D: Read decimals and symbol
                D-->>B: Available metadata
                B->>B: Retain units or mark quantity unknown
            end
        end
        B->>B: Preserve independent native payment
    end
    B-->>A: Return normalized movements
```

*Figure 4.33: SD-05: Decode Asset Movements*

The decoder evaluates the receipt outcome before expanding token logs. The inner loop operates on eligible transfer events, so repeated or removed entries do not generate additional movements. Missing precision affects only the relevant quantity. Other transfers from the same parent remain usable.

### 4.6.6 SD-06: Reconcile and Persist Movements

Figure 4.34 places the durable commit between the proposed key change and the visible update. A rejected write ends before external publication.

```mermaid
sequenceDiagram
    participant A as Worker
    participant B as Database session
    participant C as Scorer
    participant D as Asset history
    participant E as Event service
    A->>B: Find movement and lock local processing path
    B-->>A: Existing identity and status
    alt Duplicate or stale observation
        A->>A: Skip unchanged record
    else Material evidence
        opt Native payment needs bare key
            A->>B: Reassign token key on existing row
        end
        A->>C: Stage movement and assessment
        C-->>B: Write related detection and alert
        A->>B: Commit session
        alt Commit accepted
            B-->>A: Durable IDs
            opt Key changed
                A->>D: Rename existing history key
            end
            A->>E: Publish committed movement
        else Commit rejected
            B-->>A: Roll back and report failure
        end
    end
```

*Figure 4.34: SD-06: Reconcile and Persist Movements*

The worker invokes the scorer inside its own session. This lets the key change, any new native payment, and dependent evidence succeed together. A rollback prevents the event callback and the post-commit history rename. The sequence concerns ordering inside one worker and does not imply a distributed lock.

### 4.6.7 SD-07: Extract Asset-Specific Features

The extractor in Figure 4.35 obtains the reference sample before updating the current movement. This ordering matters when the same hash arrives twice.

```mermaid
sequenceDiagram
    participant A as Scorer
    participant B as Anomaly model
    participant C as Asset extractor
    participant D as History
    A->>B: Supply hash, time, value, and parties
    B->>B: Select extractor by asset key
    B->>C: Request prior positive values
    C->>D: Exclude matching hash and later times
    D-->>C: Eligible sample
    C-->>B: Prior values and count
    B->>C: Compare amount and extract inputs
    C->>C: Calculate sender cadence and time pairs
    C->>D: Upsert the current observation
    C-->>B: Six values and comparison evidence
    B-->>A: Return evidence with model result
```

*Figure 4.35: SD-07: Extract Asset-Specific Features*

Snapshotting the prior amounts prevents the transfer from increasing its own reference value. The frequency calculation removes an earlier representation of the same hash, then counts the current observation once in the recent sender window. The two operations serve different statistical purposes.

### 4.6.8 SD-08: Score Movements and Recover Missing Results

A stored movement can outlive an unsuccessful attempt to score it. Figure 4.36 follows the initial call and a possible recovery pass.

```mermaid
sequenceDiagram
    participant A as Scorer
    participant B as Anomaly model
    participant C as Watchlist
    participant D as Detector
    participant E as Repository
    A->>B: Request movement assessment
    B->>C: Match sender and receiver
    C-->>B: Match evidence if present
    B->>D: Predict from six inputs
    alt Detector succeeds
        D-->>B: Prediction and decision value
        B->>B: Scale risk and apply contextual rules
        B-->>A: Score, confidence, version, and timing
        A->>E: Stage assessment
    else Detector unavailable
        D-->>B: No usable prediction
        B-->>A: Report missing inference
        A->>E: Retain existing score or persist null
        opt Later recovery with loaded detector
            A->>E: Select eligible unscored rows
            E-->>A: Recovery batch
            A->>B: Score stored movement again
        end
    end
```

*Figure 4.36: SD-08: Score Movements and Recover Missing Results*

The original request can finish with a retained observation and no detection. A later recovery cycle revisits the stored row through the same evaluator. The client must distinguish the original observation time, execution outcome, and time at which a score became available.

### 4.6.9 SD-09: Manage Automatic Alerts

Figure 4.37 illustrates how the scoring operation uses a stored link or legacy evidence before changing an alert.

```mermaid
sequenceDiagram
    participant A as Scorer
    participant B as Link resolver
    participant C as Session
    participant D as Event service
    A->>B: Locate owned automatic report
    B->>C: Read linked ID or legacy candidates
    C-->>B: Matching records
    B-->>A: Ownership and closure state
    alt First qualifying result
        A->>C: Insert alert and retain its ID
    else Open report remains actionable
        A->>C: Update current tier and message
    else Open report falls below threshold
        A->>C: Set closure time and preserve tier
    else Closed or ambiguous ownership
        A->>A: Leave existing reports intact
    end
    C-->>A: Return committed outcome through caller
    opt Change committed
        A->>D: Announce alert state through caller
    end
```

*Figure 4.37: SD-09: Manage Automatic Alerts*

The sequence shows the scoring operation together with its caller’s commit callback. A report can be updated only when its ownership is established. If the alert has been resolved, the scorer can still refresh the detection without creating another automatic investigation.

### 4.6.10 SD-10: Classify Risk Severity

The scorer in Figure 4.38 queries a shared policy for the tier and its membership in the alerting set.

```mermaid
sequenceDiagram
    participant A as Scorer
    participant B as Severity policy
    participant C as Detection
    participant D as Movement
    A->>B: Submit available score
    alt Score at least 80
        B-->>A: Critical
    else Score at least 60
        B-->>A: High
    else Score at least 40
        B-->>A: Medium
    else Lower score
        B-->>A: Low
    end
    A->>C: Store current tier and score
    A->>B: Check alerting membership
    B-->>A: Boolean priority flag
    A->>D: Update score and flag
```

*Figure 4.38: SD-10: Classify Risk Severity*

The caller first obtains the severity string and then checks whether that tier belongs to the actionable set. This sequence keeps the stored classification consistent with the flag used for filtering. It starts only after inference has produced a valid numerical result.

### 4.6.11 SD-11: Preserve Assessment Evidence

A stable alert identifier becomes available during creation of the first qualifying report. Figure 4.39 places that exchange before the application saves the reference.

```mermaid
sequenceDiagram
    participant A as Scorer
    participant B as Detection
    participant C as Alert record
    participant D as Session
    A->>B: Read previous feature document
    B-->>A: Existing trigger and observed states
    A->>B: Replace current assessment fields
    opt First qualifying assessment
        A->>C: Obtain automatic alert ID
        C-->>A: Stable alert identifier
        A->>B: Save original score, tier, and reason
    end
    A->>B: Merge applicable status and model evidence
    B->>D: Stage feature document
    A->>D: Commit through owning caller
    D-->>A: Confirm stored evidence
```

*Figure 4.39: SD-11: Preserve Assessment Evidence*

The service needs the alert identifier before it can record the application-level link. Subsequent assessments reuse that link. They update the model fields and may add observed execution changes, but the original trigger retains the reason that justified opening the alert.

### 4.6.12 SD-12: Review the Movement Feed

Figure 4.40 follows a reviewer who selects a movement while a new event arrives. The detail request uses the ID from the frozen view.

```mermaid
sequenceDiagram
    participant A as Reviewer
    participant B as Console
    participant C as History API
    participant D as Event client
    participant E as Detail drawer
    A->>B: Open Transactions
    B->>C: Query recent page with limit 15
    C-->>B: Movement rows and total
    A->>B: Pause visible list
    D-->>B: Deliver new movement or update
    B->>B: Merge underlying data and retain snapshot
    A->>B: Select visible movement
    B->>E: Open by stable ID
    E-->>C: Request exact transaction ID
    C->>E: Saved features and model version
    E-->>A: Display recorded assessment
    A->>B: Resume monitoring
    B->>C: Refresh first page
    C-->>B: Current rows
```

*Figure 4.40: SD-12: Review the Movement Feed*

The console preserves the visible list independently of the current collection. A detail request still reads durable evidence by ID and can therefore reveal a later assessment than the frozen row. Resuming refreshes the list so that the operator can reconcile the two views.

### 4.6.13 SD-13: Monitor Validator Operations

The two request paths in Figure 4.41 allow a browser to display public health before it finishes loading the validator directory.

```mermaid
sequenceDiagram
    participant A as Operator
    participant B as Console
    participant C as Status API
    participant D as Analytics API
    participant E as Chain provider
    A->>B: Open validator view
    par Operational context
        B->>C: Request public telemetry
        C-->>B: Node, feed, and detector states
    and Validator context
        B->>D: Request validator statistics
        D->>E: Query consensus power
        alt Power returned
            E-->>D: Validator power map
        else Power unavailable
            D->>D: Derive supported stake shares
        end
        D-->>B: Return rows and power source
    end
    B->>B: Combine connection and telemetry labels
    B-->>A: Display validator directory
```

*Figure 4.41: SD-13: Monitor Validator Operations*

A delay in the protected statistics request need not suppress the latest public node status. The console adds the browser transport state to the received telemetry. Power provenance travels with the analytical response, even though the internal source name is omitted from the visible directory.

### 4.6.14 SD-14: Analyze Traffic and Risk

Figure 4.42 separates historical queries from the arrival of a live timing sample. The latter may occur well after the charts first appear.

```mermaid
sequenceDiagram
    participant A as Analyst
    participant B as Analytics view
    participant C as Flask API
    participant D as Database
    participant E as Timing panel
    A->>B: Select Analytics
    B->>C: Request seven daily buckets
    C->>D: Read movement and detection groups
    D-->>C: Parent keys, amounts, and tiers
    C->>C: Apply attribution and unit rules
    C-->>B: Distinct counts and volumes
    B->>C: Request routes and stored evaluation
    C-->>B: Route data and saved metrics
    opt Valid live inference sample
        B->>E: Append sample to bounded window
        E-->>B: Updated latency summary
    end
    B-->>A: Present separate charts and units
```

*Figure 4.42: SD-14: Analyze Traffic and Risk*

The API returns aggregates computed over stored records. The timing panel uses valid events observed in the current browser session. A reviewer can therefore retrieve a week of historical activity immediately after login and still have no evidence about the current inference latency.

### 4.6.15 SD-15: Investigate Alert History

The invalid-query branch in Figure 4.43 returns before the database counts the matching records.

```mermaid
sequenceDiagram
    participant A as Reviewer
    participant B as Alert view
    participant C as Alert API
    participant D as Database
    A->>B: Apply filters or exact ID
    B->>C: Send authenticated history query
    C->>C: Validate bounds and UTC interval
    alt Invalid selection
        C-->>B: Return HTTP 400
        B-->>A: Explain invalid selection
    else Valid selection
        C->>D: Count matches and read ordered page
        D-->>C: Reports with movement and detection
        C->>C: Resolve origin and trigger
        C-->>B: Return total and matching records
        B-->>A: Display report and latest reason
    end
```

*Figure 4.43: SD-15: Investigate Alert History*

For an exact movement query, several reports may be valid results. The service determines the origin of each record and returns the original reason separately from the latest assessment. The console can display an empty page as a completed search because the request itself succeeded.

### 4.6.16 SD-16: Authenticate a Wallet Session

Figure 4.44 places challenge consumption before signer verification and token issuance. A failed proof cannot reuse the original challenge.

```mermaid
sequenceDiagram
    participant A as Console
    participant B as Wallet
    participant C as Auth API
    participant D as Nonce store
    participant E as Socket service
    A->>C: Request challenge for address
    C->>D: Issue address-bound nonce
    D-->>C: Message and expiry
    C-->>A: Return challenge
    A->>B: Sign the exact message
    B-->>A: EIP-191 signature
    A->>C: Submit address, nonce, and signature
    C->>D: Consume address and nonce
    D-->>C: Stored message or missing challenge
    alt Current challenge and matching signer
        C-->>A: Token and operator flag
        A->>C: Request current session profile
        C-->>A: Address and expiration
        A->>E: Connect with token
        E-->>A: Join dashboard room
    else Invalid or expired proof
        C-->>A: Reject and require new challenge
    end
```

*Figure 4.44: SD-16: Authenticate a Wallet Session*

The browser requests a challenge from `POST /api/v1/auth/request-nonce` and submits the signature to `POST /api/v1/auth/verify`. It reads `GET /api/v1/auth/me` to confirm the resulting identity and permissions. A later authentication rejection or socket disconnect can prompt a session check before reconnection.

### 4.6.17 SD-17: Record a Manual Alert

A report can arrive before the corresponding hash appears in a chain feed. Figure 4.45 identifies the additional write required in that situation.

```mermaid
sequenceDiagram
    participant A as Reporter
    participant B as Report API
    participant C as Database session
    participant D as Socket service
    participant E as Webhook
    A->>B: Submit hash, severity, and reason
    B->>B: Validate request and normalize tier
    B->>C: Find parent movement
    alt Parent absent
        B->>C: Insert provisional parent and obtain ID
    else Parent present
        C-->>B: Return ID and available detection
    end
    B->>C: Insert separate manual report
    B->>C: Commit related records
    C-->>B: Durable report ID
    B->>D: Emit manual report
    opt Receiver configured
        B->>E: Dispatch asynchronous alert
    end
    B-->>A: Return report ID
```

*Figure 4.45: SD-17: Record a Manual Alert*

The service creates a provisional movement and an alert in one session if the parent is missing. A subsequent report for that hash reuses the parent while receiving its own ID. The API emits the submitted trigger separately from any available model reason.

### 4.6.18 SD-18: Resolve Selected Alerts

The bulk path can produce several resolution events from a single database transaction. Figure 4.46 places each event after commit.

```mermaid
sequenceDiagram
    participant A as Operator
    participant B as Alert API
    participant C as Access policy
    participant D as Database
    participant E as Socket service
    A->>B: Request individual or bulk closure
    B->>C: Verify token and operator status
    alt Access denied
        C-->>B: No effective permission
        B-->>A: Return 401 or 403
    else Access permitted
        C-->>B: Operator confirmed
        B->>D: Select individual or matching open rows
        D-->>B: Selected reports
        opt Records eligible for closure
            B->>D: Commit resolution times
            D-->>B: Updated report IDs
            loop Each committed closure
                B->>E: Emit resolved alert ID
            end
        end
        B-->>A: Return individual result or batch summary
    end
```

*Figure 4.46: SD-18: Resolve Selected Alerts*

An individual request uses `PATCH /api/v1/alerts/{alert_id}/resolve`. Bulk requests use `POST` or `PATCH` at `/api/v1/alerts/resolve-bulk` with `alert_ids`. The returned bulk count refers to rows changed in that operation. An operator who repeats the same successful batch can receive zero new closures.

### 4.6.19 SD-19: Assess Submitted Transactions

Figure 4.47 identifies the submission outcome in which the record is durable but the validation decision remains unavailable.

```mermaid
sequenceDiagram
    participant A as API client
    participant B as Submission API
    participant C as Scoring service
    participant D as Session
    participant E as Event callback
    A->>B: Supply hash and route-specific data
    B->>D: Check stored identity
    alt Existing hash
        B-->>A: Return HTTP 409
    else New submission
        B->>C: Evaluate and stage movement
        C->>D: Store available assessment and alert
        C-->>B: Return score or unavailable result
        B->>D: Commit observation
        D-->>B: Return saved IDs
        B->>E: Publish applicable events
        alt Validation without a score
            B-->>A: Return HTTP 503 and saved ID
        else Scoring or completed validation
            B-->>A: Return HTTP 200 and result
        end
    end
```

*Figure 4.47: SD-19: Assess Submitted Transactions*

The two submission resources share scoring behavior. If the worker is active and uses the same database manager, the score route can pass the payload through the worker’s normalization path. Validation evaluates the threshold only when a usable score exists. This prevents an unavailable detector from authorizing a favorable decision.

### 4.6.20 SD-20: Distribute Committed Events

The renewal exchange in Figure 4.48 restores a subscription after interruption. The console then requests the current state of the records.

```mermaid
sequenceDiagram
    participant A as Commit callback
    participant B as Socket manager
    participant C as Session registry
    participant D as Console
    participant E as Webhook receiver
    A->>B: Supply durable movement or alert
    B->>C: Inspect active room members
    C-->>B: Session expirations
    opt Expired sessions exist
        B->>C: Remove expired connections
    end
    B->>D: Send appropriate event and ID
    D->>D: Merge by movement or alert ID
    opt Configured alert receiver
        A->>E: Start asynchronous notification
    end
    opt Reconnection after interruption
        D-->>B: Present current token
        B->>D: Restore eligible subscription
        D->>D: Request current history
    end
```

*Figure 4.48: SD-20: Distribute Committed Events*

Before sending to the protected room, the manager checks for expired sessions. The callback can separately dispatch an HTTP notification. Reconnection restores eligibility for future events. The browser requests current records to account for any interval during which no messages arrived.

### 4.6.21 SD-21: Retrieve Account and Validator Details

In Figure 4.49, the service returns a presence indicator for validator details and a separate success indicator for account balances.

```mermaid
sequenceDiagram
    participant A as Client
    participant B as QIE API
    participant C as Access policy
    participant D as Node manager
    participant E as Provider
    A->>B: Request balance or validator details
    alt Validator resource
        B->>C: Check bearer session
        C-->>B: Authorized session or rejection
        opt Authorized address supplied
            B->>D: Query validator address
            D->>E: Read validator record
            E-->>D: Registry response
            D-->>B: Presence and details
        end
    else Public balance resource
        B->>D: Query balance for address
        D->>E: Request account units
        E-->>D: Amount or unavailable response
        D-->>B: Balance, denomination, and success
    end
    B-->>A: Return resource-specific response
```

*Figure 4.49: SD-21: Retrieve Account and Validator Details*

The public account route uses an address in the path. The protected validator route uses the `address` query parameter. The client checks the inner result before presenting a balance and inspects the validator presence flag before treating details as evidence of registration.

### 4.6.22 SD-22: Relay a Signed Transaction

A provider may decline a submission after the web service has accepted its format. Figure 4.50 traces the return of that outcome to the client.

```mermaid
sequenceDiagram
    participant A as Client
    participant B as Broadcast API
    participant C as Access policy
    participant D as Node manager
    participant E as EVM provider
    A->>B: Send pre-signed transaction envelope
    B->>C: Check session
    C-->>B: Authorization result
    alt Rejected session or invalid envelope
        B-->>A: Return access or format error
    else Eligible signed envelope
        B->>D: Forward raw transaction
        D->>E: Submit signed bytes
        E-->>D: Hash or provider rejection
        D-->>B: Return provider outcome
        B-->>A: Return submission response
    end
```

*Figure 4.50: SD-22: Relay a Signed Transaction*

The protected route forwards the signed payload through `QIENodeManager.broadcast_transaction`. The client inspects the nested result for a submission hash or error. Only a later observation can establish execution. The controlled test uses a provider double so that no transaction is submitted to a network.

### 4.6.23 SD-23: Launch an Isolated Monitoring Session

The deployment sequence in Figure 4.51 fixes the database choice before migration and waits for a healthy API before starting the console.

```mermaid
sequenceDiagram
    participant A as Operator
    participant B as Launcher
    participant C as Alembic
    participant D as Flask
    participant E as Next.js
    A->>B: Choose runtime flags
    B->>B: Select runtime and verify isolation
    alt Identical live and demo database URLs in demo mode
        B-->>A: Explain rejected configuration
    else Valid configuration
        B->>C: Upgrade selected database
        C-->>B: Migration outcome
        opt Migration succeeds
            B->>D: Start API with mode environment
            loop Until ready or startup fails
                B->>D: Request health
                D-->>B: Readiness response
            end
            opt Service healthy
                B->>E: Start console with selected mode
                E-->>B: Console address
                B-->>A: Present application address
            end
        end
    end
```

*Figure 4.51: SD-23: Launch an Isolated Monitoring Session*

The worker reads its execution mode from the environment supplied to the backend. The console receives the corresponding public mode flag. A healthy backend allows the launcher to start the frontend. The optional browser action has no bearing on the selected database or the ingestion policy.

## 4.7 Collaboration Diagrams

The collaboration models group messages around the objects that exchange them. Numbers show the order of a representative interaction. Conditional messages apply only when the associated activity permits them. Each model emphasizes ownership of a decision, a resource, or an observable result.

### 4.7.1 CD-01: Prepare the Node Host

Figure 4.52 identifies the setup manager as the component that decides whether to request a native binary.

```mermaid
flowchart TB
    A["Operator"]
    B["Setup manager"]
    C["Host runtime"]
    D["Binary source"]
    A -->|1. select target| B
    B -->|2. inspect host| C
    B -->|3. obtain native binary| D
    B -->|4. verify executable| C
    B -->|5. report outcome| A
```

*Figure 4.52: CD-01: Prepare the Node Host*

The host runtime supplies resource facts and runs the selected binary. The binary source supplies an artifact only for an eligible installation. Neither collaborator determines whether an external monitoring endpoint should be treated as a deployment target.

### 4.7.2 CD-02: Configure and Verify a Node

The runtime prepares local files, while the node manager checks a selected endpoint. Figure 4.53 locates the coordination of both tasks in the setup manager.

```mermaid
flowchart TB
    A["Operator"]
    B["Setup manager"]
    C["Runtime"]
    D["Node manager"]
    E["QIE endpoint"]
    A -->|1. supply configuration| B
    B -->|2. prepare and start| C
    B -->|3. choose verification URL| D
    D -->|4. request sync evidence| E
    D -->|5. return status| B
    B -->|6. present report| A
```

*Figure 4.53: CD-02: Configure and Verify a Node*

The setup manager translates operator intent into deployment choices. The node manager understands provider responses. This division permits the same health interpretation for a remote check and a local check while keeping endpoint selection explicit.

### 4.7.3 CD-03: Report Service and Feed Health

The three measurements requested in Figure 4.54 describe node operation, source availability, and detector readiness.

```mermaid
flowchart TB
    A["Browser"]
    B["Status API"]
    C["Node manager"]
    D["Worker"]
    E["Detector"]
    A -->|1. request public status| B
    B -->|2. refresh stale telemetry| C
    B -->|3. read source states| D
    B -->|4. read model readiness| E
    B -->|5. return available facts| A
```

*Figure 4.54: CD-03: Report Service and Feed Health*

The node manager describes the endpoint, the worker describes the observation paths, and the detector reports its readiness. Preserving those separate contributions prevents a successful model load from masking a missing provider response.

### 4.7.4 CD-04: Collect Network Observations

Only the chain loop writes the completed height in Figure 4.55. The pending reader contributes observations independently of that progress decision.

```mermaid
flowchart TB
    A["Worker"]
    B["Pending readers"]
    C["QIE manager"]
    D["Chain loop"]
    E["Checkpoint store"]
    A -->|1. start pending readers| B
    B -->|2. read pending sources| C
    A -->|3. schedule chain pass| D
    D -->|4. load progress| E
    D -->|5. fetch block evidence| C
    D -->|6. deliver observations| A
    D -->|7. save completion| E
```

*Figure 4.55: CD-04: Collect Network Observations*

A successful pending read cannot confirm that the associated block has been processed. Only completion of the height permits the chain loop to advance its marker. Both paths can submit evidence for the same parent without sharing a progress counter.

### 4.7.5 CD-05: Decode Asset Movements

Figure 4.56 identifies the two sources of information required to distinguish an event and interpret its amount.

```mermaid
flowchart TB
    A["Worker"]
    B["Decoder"]
    C["Receipt data"]
    D["Token metadata"]
    A -->|1. submit parent| B
    B -->|2. read outcome and logs| C
    B -->|3. resolve contract units| D
    C -->|4. supply event indexes| B
    B -->|5. return movement set| A
```

*Figure 4.56: CD-05: Decode Asset Movements*

Log position disambiguates separate payouts. The contract supplies the unit interpretation. The worker receives a set of movements with individual keys and can reconcile them independently even when the token contract returns incomplete metadata.

### 4.7.6 CD-06: Reconcile and Persist Movements

The worker controls the commit in Figure 4.57. Its collaborators supply the staged assessment and the post-commit actions.

```mermaid
flowchart TB
    A["Worker"]
    B["Database session"]
    C["Scorer"]
    D["Asset history"]
    E["Event service"]
    A -->|1. match movement| B
    A -->|2. request assessment| C
    C -->|3. stage dependent rows| B
    A -->|4. commit unit of work| B
    A -->|5. align renamed key| D
    A -->|6. deliver accepted change| E
```

*Figure 4.57: CD-06: Reconcile and Persist Movements*

The scorer can stage several dependent objects without issuing an independent commit. The history and event services depend on the caller for the accepted identity. A client can therefore use a received ID for a subsequent exact lookup.

### 4.7.7 CD-07: Extract Asset-Specific Features

Figure 4.58 assigns historical eligibility checks to the extractor responsible for the selected asset.

```mermaid
flowchart TB
    A["Scorer"]
    B["Anomaly model"]
    C["Asset extractor"]
    D["History"]
    A -->|1. submit context| B
    B -->|2. choose asset history| C
    C -->|3. read eligible sample| D
    B -->|4. compute vector| C
    C -->|5. replace current entry| D
    C -->|6. return evidence| B
```

*Figure 4.58: CD-07: Extract Asset-Specific Features*

The model supplies the asset identity and the movement timestamp. The extractor applies those constraints consistently to the rolling sample and exposes the comparison method. Altering the underlying history for one contract must not change the comparison for another contract with the same symbol.

### 4.7.8 CD-08: Score Movements and Recover Missing Results

The watchlist and the statistical detector contribute different forms of evidence to the model in Figure 4.59.

```mermaid
flowchart TB
    A["Scorer"]
    B["Anomaly model"]
    C["Watchlist"]
    D["Detector"]
    E["Repository"]
    A -->|1. request score| B
    B -->|2. inspect parties| C
    B -->|3. request prediction| D
    D -->|4. return model evidence| B
    B -->|5. produce bounded result| A
    A -->|6. stage or recover row| E
```

*Figure 4.59: CD-08: Score Movements and Recover Missing Results*

The detector evaluates the vector, whereas the watchlist contributes evidence about the parties. The wrapper combines these inputs. The repository supplies previously unscored records to a later pass without requiring an additional chain event.

### 4.7.9 CD-09: Manage Automatic Alerts

Figure 4.60 illustrates how the link resolver limits a rescore to the report owned by the detector.

```mermaid
flowchart TB
    A["Scorer"]
    B["Link resolver"]
    C["Session"]
    D["Event service"]
    A -->|1. request ownership| B
    B -->|2. read candidates| C
    B -->|3. identify eligible report| A
    A -->|4. stage alert decision| C
    C -->|5. confirm commit through caller| A
    A -->|6. publish applicable change| D
```

*Figure 4.60: CD-09: Manage Automatic Alerts*

The resolver uses stored evidence to determine which report the detector owns. The session retains all reports on the movement. The event service receives the ID of the report whose state changed, allowing the console to update only that investigation.

### 4.7.10 CD-10: Classify Risk Severity

Both the detection tier and the current flag depend on the same classification policy in Figure 4.61.

```mermaid
flowchart TB
    A["Scorer"]
    B["Severity policy"]
    C["Detection"]
    D["Movement"]
    A -->|1. classify score| B
    B -->|2. return tier| A
    A -->|3. record severity| C
    A -->|4. check membership| B
    A -->|5. store current flag| D
```

*Figure 4.61: CD-10: Classify Risk Severity*

The policy object represents the functions in `backend/core/severity.py`. The scorer translates the returned tier into its persistence representation. The detection retains the classification, while the movement flag supports queries that do not require a full evidence record.

### 4.7.11 CD-11: Preserve Assessment Evidence

The message carrying the alert identifier in Figure 4.62 allows the scorer to preserve a link from the detection to its original report.

```mermaid
flowchart TB
    A["Scorer"]
    B["Detection"]
    C["Alert record"]
    D["Session"]
    A -->|1. read earlier evidence| B
    A -->|2. obtain linked ID| C
    A -->|3. preserve first trigger| B
    B -->|4. retain current features| D
    A -->|5. finish caller session| D
```

*Figure 4.62: CD-11: Preserve Assessment Evidence*

The durable relationship from an alert to a movement is a database foreign key. The reverse identification of the automatic alert resides in JSON. The application must therefore validate that identifier against the movement before relying on it.

### 4.7.12 CD-12: Review the Movement Feed

The drawer in Figure 4.63 receives a stable identifier even if a recent event changes the position of the selected row.

```mermaid
flowchart TB
    A["Reviewer"]
    B["Console"]
    C["History API"]
    D["Event client"]
    E["Detail drawer"]
    A -->|1. pause or inspect| B
    B -->|2. request recent rows| C
    D -->|3. merge live changes| B
    B -->|4. supply selected ID| E
    E -->|5. fetch exact evidence| C
    E -->|6. present stored result| A
```

*Figure 4.63: CD-12: Review the Movement Feed*

An incoming event may reorder the live collection. The drawer receives an identity from the selected record and queries the API independently. A delayed response can then be associated with the requested movement without searching the latest visible page.

### 4.7.13 CD-13: Monitor Validator Operations

Figure 4.64 locates the choice between observed voting power and an estimated stake share in the analytics service.

```mermaid
flowchart TB
    A["Operator"]
    B["Console"]
    C["Status API"]
    D["Analytics API"]
    E["Chain provider"]
    A -->|1. request directory| B
    B -->|2. read operational status| C
    B -->|3. request validator rows| D
    D -->|4. obtain voting power| E
    D -->|5. return power source| B
    B -->|6. display available statistics| A
```

*Figure 4.64: CD-13: Monitor Validator Operations*

The chain provider is the preferred source for voting power. The analytics service can derive a stake share from the registry when needed. The console uses the resulting values while preserving unknown uptime as a missing observation.

### 4.7.14 CD-14: Analyze Traffic and Risk

The division of work in Figure 4.65 allows stored traffic measures and session timing to appear together without sharing a denominator.

```mermaid
flowchart TB
    A["Analyst"]
    B["Analytics view"]
    C["Flask API"]
    D["Database"]
    E["Timing panel"]
    A -->|1. request measures| B
    B -->|2. fetch daily data| C
    C -->|3. group stored records| D
    C -->|4. return distinct totals| B
    B -->|5. summarize timed events| E
    B -->|6. label charts| A
```

*Figure 4.65: CD-14: Analyze Traffic and Risk*

The server can identify sibling movements and assign bridge attribution across the stored interval. The browser can measure only the events it receives. Combining the charts in one view does not give them a common sample population.

### 4.7.15 CD-15: Investigate Alert History

Figure 4.66 shows which service can inspect both the alert and the associated assessment before identifying the report origin.

```mermaid
flowchart TB
    A["Reviewer"]
    B["Alert view"]
    C["Alert API"]
    D["Database"]
    A -->|1. select criteria| B
    B -->|2. submit query| C
    C -->|3. count and page| D
    D -->|4. supply related evidence| C
    C -->|5. return origins and reasons| B
    B -->|6. display comparison| A
```

*Figure 4.66: CD-15: Investigate Alert History*

The API combines the alert message, movement, and detection to distinguish `automatic`, `manual`, and `unknown` origins. The compatibility fields `reason` and `initial_reason` carry the trigger in an alert response. The latest assessment appears separately in `model_reason`.

### 4.7.16 CD-16: Authenticate a Wallet Session

The signer and the nonce store in Figure 4.67 establish control of the address and freshness of the challenge, respectively.

```mermaid
flowchart TB
    A["Console"]
    B["Wallet"]
    C["Auth API"]
    D["Nonce store"]
    E["Socket service"]
    A -->|1. request message| C
    C -->|2. bind nonce| D
    A -->|3. sign challenge| B
    A -->|4. submit proof| C
    C -->|5. consume nonce| D
    C -->|6. issue session| A
    A -->|7. join room| E
```

*Figure 4.67: CD-16: Authenticate a Wallet Session*

The wallet demonstrates control of an address. The nonce store establishes which message the service issued and whether it is still available for verification. The socket service evaluates the resulting token independently before joining the protected room.

### 4.7.17 CD-17: Record a Manual Alert

Figure 4.68 shows the minimal collaboration required to register a manual concern. No request to a detector is necessary.

```mermaid
flowchart TB
    A["Reporter"]
    B["Report API"]
    C["Database session"]
    D["Socket service"]
    E["Webhook"]
    A -->|1. submit report| B
    B -->|2. locate parent| C
    B -->|3. insert independent alert| C
    C -->|4. return committed ID| B
    B -->|5. notify subscribers| D
    B -->|6. notify configured receiver| E
    B -->|7. acknowledge report| A
```

*Figure 4.68: CD-17: Record a Manual Alert*

The report API needs storage to establish identity and the notification services to distribute the change. It can accept a concern before the model has assessed the movement. Later scoring must respect the manual origin of the stored message.

### 4.7.18 CD-18: Resolve Selected Alerts

The alert resource in Figure 4.69 consults the access policy before handing a selection to the database.

```mermaid
flowchart TB
    A["Operator"]
    B["Alert API"]
    C["Access policy"]
    D["Database"]
    E["Socket service"]
    A -->|1. supply selection| B
    B -->|2. check authority| C
    B -->|3. locate eligible rows| D
    B -->|4. commit closures| D
    B -->|5. announce each ID| E
    B -->|6. return outcome| A
```

*Figure 4.69: CD-18: Resolve Selected Alerts*

The console may hide controls for restricted sessions, but the API enforces the permission on every closure request. The event service receives the affected alert IDs. It does not need to recompute the score or reinterpret the movement to remove a closed report.

### 4.7.19 CD-19: Assess Submitted Transactions

Figure 4.70 assigns the interpretation of the requested operation to the submission API and the calculation of risk to the shared scorer.

```mermaid
flowchart TB
    A["API client"]
    B["Submission API"]
    C["Scoring service"]
    D["Session"]
    E["Event callback"]
    A -->|1. send evidence| B
    B -->|2. check uniqueness| D
    B -->|3. request assessment| C
    C -->|4. stage records| D
    B -->|5. commit observation| D
    B -->|6. publish result| E
    B -->|7. return route outcome| A
```

*Figure 4.70: CD-19: Assess Submitted Transactions*

The scoring service supplies a result without deciding the HTTP response. The endpoint interprets the result according to the requested operation. This separation accounts for the different responses to missing inference without introducing two severity policies.

### 4.7.20 CD-20: Distribute Committed Events

The callback in Figure 4.71 distributes an accepted change to the dashboard and, when configured, to an external receiver.

```mermaid
flowchart TB
    A["Commit callback"]
    B["Socket manager"]
    C["Session registry"]
    D["Console"]
    E["Webhook receiver"]
    A -->|1. deliver committed data| B
    B -->|2. check room eligibility| C
    B -->|3. emit event| D
    A -->|4. send optional notification| E
    D -->|5. renew subscription| B
```

*Figure 4.71: CD-20: Distribute Committed Events*

A webhook receiver need not participate in a dashboard session. A delayed receiver does not determine whether a browser can inspect a committed alert. The browser merges reports by alert ID, preserving independent messages that share a movement ID.

### 4.7.21 CD-21: Retrieve Account and Validator Details

Figure 4.72 identifies the participant that checks access to a validator lookup and the participant that supplies the requested chain data.

```mermaid
flowchart TB
    A["Client"]
    B["QIE API"]
    C["Access policy"]
    D["Node manager"]
    E["Provider"]
    A -->|1. specify address| B
    B -->|2. authorize protected lookup| C
    B -->|3. select query| D
    D -->|4. request chain data| E
    D -->|5. normalize outcome| B
    B -->|6. return lookup result| A
```

*Figure 4.72: CD-21: Retrieve Account and Validator Details*

The session identifies the caller who may make the protected request. These identities have different purposes. A signed-in wallet can request information about a validator address without establishing that it owns or controls that validator.

### 4.7.22 CD-22: Relay a Signed Transaction

The client in Figure 4.73 supplies a complete signed payload. The server’s role begins with checking the request envelope.

```mermaid
flowchart TB
    A["Client"]
    B["Broadcast API"]
    C["Access policy"]
    D["Node manager"]
    E["EVM provider"]
    A -->|1. supply envelope| B
    B -->|2. verify access| C
    B -->|3. request relay| D
    D -->|4. forward payload| E
    D -->|5. report node result| B
    B -->|6. return status| A
```

*Figure 4.73: CD-22: Relay a Signed Transaction*

The client supplies the complete signed object. The access policy controls use of the relay, and the provider evaluates the transaction. Neither the scoring model nor the alert service participates in this collaboration.

### 4.7.23 CD-23: Launch an Isolated Monitoring Session

Figure 4.74 connects the deployment operator’s mode selection to the database migration and startup of both application services.

```mermaid
flowchart TB
    A["Operator"]
    B["Launcher"]
    C["Alembic"]
    D["Flask"]
    E["Next.js"]
    A -->|1. choose mode| B
    B -->|2. upgrade selected schema| C
    B -->|3. start service| D
    B -->|4. verify health| D
    B -->|5. start console| E
    B -->|6. report application URL| A
```

*Figure 4.74: CD-23: Launch an Isolated Monitoring Session*

Alembic acts on the database selected for the current mode. Flask uses that same selection for application records. The frontend receives a display mode rather than a database credential. Consequently, a sample badge alone cannot prove that storage is isolated.

## 4.8 State Transition Diagrams

The state models distinguish changes in the monitored transaction from changes in the monitoring infrastructure. An execution result, a completed review, and a synchronized node describe separate facts. No one of these states implies either of the others.

### 4.8.1 Transaction and Review Lifecycles

Figure 4.75 separates execution, automated review, and manual reporting. The three regions describe independent state machines associated with a movement. A manual report has a lifecycle only after a user submits it.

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
    state "Automatic review" as Review {
        [*] --> NoAlert
        NoAlert --> Open : Score at least 40
        Open --> Closed : Resolved or below 40
        Closed --> Closed : Rescore
    }
    state "Manual review" as Manual {
        [*] --> Reported : New report
        Reported --> Reviewed : Operator closes
    }
```

*Figure 4.75: Execution and independent review lifecycles*

An observation can enter as pending, confirmed, or failed. An explicit later failure can correct an inclusion-based confirmation. A repeated pending entry cannot demote a settled movement. An automatic report can close after a lower assessment or an operator decision. A manual report remains independent of both the execution state and the rescore.

A sibling token movement inherits no assumed pending transition from its parent or another payout. The history endpoint uses `status_history` when available and falls back to the current observed state otherwise. A chronological view must therefore distinguish a single recorded confirmation from a complete account of the time spent pending.

### 4.8.2 Validator Node Lifecycle

Figure 4.76 distinguishes preparation, startup, verification, and runtime observation. A dry run ends before any deployment. A remote verification begins at the endpoint check.

```mermaid
stateDiagram-v2
    [*] --> Preview : Dry run
    Preview --> [*]
    [*] --> Preparing : Self-hosted
    Preparing --> Ready : Configured
    Preparing --> Unsuccessful : Setup error
    Ready --> [*] : No start requested
    Ready --> Started : Start succeeds
    Ready --> Unsuccessful : Start fails
    Started --> [*] : No wait
    Started --> Checking : Wait
    [*] --> Checking : Remote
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

*Figure 4.76: Node preparation and synchronization states*

Tendermint supplies height and `catching_up`. The EVM fallback reads `eth_blockNumber` and `eth_syncing`. A height without synchronization evidence leads to an unknown state. A bounded wait can finish without verified synchronization. The operator may repeat the check later. The lifecycle ends at operational readiness and makes no assertion about delegated stake or active membership.

## 4.9 Component Diagram

Figure 4.77 identifies the interfaces between the browser, Flask resources, ingestion worker, intelligence components, relational storage, and optional receiver. The diagram places page-specific components beside the services that supply their information.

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
    API -->|submission| Score["Shared scorer"]
    CLI["Setup CLI"] --> Node["QIE node manager"]
    Node -->|chain data| Worker["Ingestion worker"]
    Worker --> Score
    Score --> Model["Model and extractor"]
    Model --> Artifact[("Fitted forest")]
    Score --> ORM
    ORM --> DB[("Application tables")]
    Worker -->|after commit| Callback["Event callbacks"]
    API -->|after commit| Callback
    Callback -->|alert| Hook["Webhook"]
    Callback --> Socket["Socket manager"]
    Socket -->|eligible events| Feed
```

*Figure 4.77: Runtime components and service interfaces*

The browser combines server queries with event-driven refreshes. The transaction drawer retrieves exact evidence, the list controls the visible snapshot, and the inference panel summarizes timed events. All three depend on the application’s interpretation of movement identity. The worker and protected submission routes use the same model and database abstractions.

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

Figure 4.78 places the application processes, persistent stores, and external interfaces on their respective hosts. It includes both a direct development connection and a proxied deployment.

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

*Figure 4.78: Application deployment and external connections*

The browser runs on the operator’s device. The application host serves Next.js on port 3001 and Flask with Socket.IO on port 5000. The in-process worker shares detector state and database access with the application. The QIE node may run on the same host or behind a remote endpoint. A database service and an optional webhook receiver have distinct connectivity requirements.

The launcher waits for `/health` before starting the console. The Flask paths `/`, `/dashboard`, and `/dashboard.html` provide service metadata and the dashboard URL. Browser requests use same-origin paths. Next.js rewrites `/api/*`, `/health`, and `/socket.io/` through `VALIGUARD_BACKEND_URL`, then `NEXT_PUBLIC_API_URL`, with `http://127.0.0.1:5000` as the fallback.

The development Nginx configuration listens on port 80. The production configuration redirects HTTP traffic to TLS on port 443 and routes UI, API, and Socket.IO requests to their services. Local QIE defaults include peer traffic on 26656, Tendermint RPC on 26657, EVM RPC on 8545, Cosmos REST on 1317, and gRPC on 9090. These defaults describe the configured topology. A deployment must document the endpoints it actually uses.

The worker’s histories and lock belong to its process. A deployment that starts several application processes with live ingestion enabled can introduce overlapping readers. A production rollout should designate the intended ingestion owner and verify replay behavior before increasing the process count. Database uniqueness limits duplicate keys, but process-local histories alone cannot coordinate scoring across workers.

## 4.11 Requirements Traceability

Table 4.9 provides the correspondence between each functional requirement, its behavioral models, and its use case test. A change to a threshold or its exception path can be followed across the row without relying on figure numbers, which identify placement within this chapter.

*Table 4.9: Functional requirements, behavioral models, and acceptance tests*

| Function | Requirement | Use Case | Activity | Sequence | Collaboration | Test |
| --- | --- | --- | --- | --- | --- | --- |
| Prepare the Node Host | FR-01 | UC-01 | AD-01 | SD-01 | CD-01 | UT-01 |
| Configure and Verify a Node | FR-02 | UC-02 | AD-02 | SD-02 | CD-02 | UT-02 |
| Report Service and Feed Health | FR-03 | UC-03 | AD-03 | SD-03 | CD-03 | UT-03 |
| Collect Network Observations | FR-04 | UC-04 | AD-04 | SD-04 | CD-04 | UT-04 |
| Decode Asset Movements | FR-05 | UC-05 | AD-05 | SD-05 | CD-05 | UT-05 |
| Reconcile and Persist Movements | FR-06 | UC-06 | AD-06 | SD-06 | CD-06 | UT-06 |
| Extract Asset-Specific Features | FR-07 | UC-07 | AD-07 | SD-07 | CD-07 | UT-07 |
| Score Movements and Recover Missing Results | FR-08 | UC-08 | AD-08 | SD-08 | CD-08 | UT-08 |
| Manage Automatic Alerts | FR-09 | UC-09 | AD-09 | SD-09 | CD-09 | UT-09 |
| Classify Risk Severity | FR-10 | UC-10 | AD-10 | SD-10 | CD-10 | UT-10 |
| Preserve Assessment Evidence | FR-11 | UC-11 | AD-11 | SD-11 | CD-11 | UT-11 |
| Review the Movement Feed | FR-12 | UC-12 | AD-12 | SD-12 | CD-12 | UT-12 |
| Monitor Validator Operations | FR-13 | UC-13 | AD-13 | SD-13 | CD-13 | UT-13 |
| Analyze Traffic and Risk | FR-14 | UC-14 | AD-14 | SD-14 | CD-14 | UT-14 |
| Investigate Alert History | FR-15 | UC-15 | AD-15 | SD-15 | CD-15 | UT-15 |
| Authenticate a Wallet Session | FR-16 | UC-16 | AD-16 | SD-16 | CD-16 | UT-16 |
| Record a Manual Alert | FR-17 | UC-17 | AD-17 | SD-17 | CD-17 | UT-17 |
| Resolve Selected Alerts | FR-18 | UC-18 | AD-18 | SD-18 | CD-18 | UT-18 |
| Assess Submitted Transactions | FR-19 | UC-19 | AD-19 | SD-19 | CD-19 | UT-19 |
| Distribute Committed Events | FR-20 | UC-20 | AD-20 | SD-20 | CD-20 | UT-20 |
| Retrieve Account and Validator Details | FR-21 | UC-21 | AD-21 | SD-21 | CD-21 | UT-21 |
| Relay a Signed Transaction | FR-22 | UC-22 | AD-22 | SD-22 | CD-22 | UT-22 |
| Launch an Isolated Monitoring Session | FR-23 | UC-23 | AD-23 | SD-23 | CD-23 | UT-23 |

<!-- PAGE BREAK -->

**Chapter 5**

**Testing**

**Chapter Overview**

The evaluation examines the integrity of stored movements, the behavior of the anomaly detector, and the reliability of the operator’s review tools. It separates the results obtained from executable tests and a saved evaluation dataset from the deployment tests that require a controlled deployment environment.

<!-- PAGE BREAK -->

# Chapter 5: Testing

An alert must carry the correct severity, identify the intended movement, preserve the evidence that justified review, reach an eligible recipient after commit, and retain its own resolution state. This chapter evaluates these properties at the function, interface, and system levels.

## 5.1 SQA Introduction

Software quality assurance (SQA) combines prevention, verification, and evaluation. In ValiGuard AI, preventive measures include a shared severity policy, explicit migration history, and distinct demonstration storage. Verification compares actual responses and committed records with expected outcomes. Evaluation examines how much evidence those results provide about deployment conditions.

The black box techniques follow equivalence partitioning, boundary value analysis, decision tables, and state transitions. The structural tests examine statements, decisions, and paths in a defined function (International Software Testing Qualifications Board, 2024). The combination addresses a common problem in monitoring software. A response can appear correct even though an additional report was created or a later update erased its original reason.

The highest-priority failures are misidentification of an asset movement, presentation of an unscored record as Low, loss of a report during reconciliation, unauthorized closure, and publication of an uncommitted change. Each can affect an operator’s judgment even when the application remains responsive.

## 5.2 Test Case Specifications

The test specification defines the initial data, stimulus, expected response, and independent evidence used to judge a case. Tables of expected outcomes are acceptance specifications. Section 5.8 identifies the executed suites and their results. An individual acceptance case is not counted as executed merely because a related module passed its automated tests.

### 5.2.1 Environment and Test Data

Table 5.1 defines the principal fixtures. Each write test uses an isolated database or a transaction that the test can discard. Time-sensitive fixtures use fixed UTC timestamps so that a change of local time zone does not change the outcome.

*Table 5.1: Controlled fixtures and independent checks*

| Fixture | Initial Condition | Independent Check |
| --- | --- | --- |
| F-01 | A node double returns different local and remote heights, with optional synchronization flags. | The call record identifies the queried endpoint and the number of attempts. |
| F-02 | A parent contains a 3 QIE payment and two token transfers with distinct event indexes. | Compare parent count, movement IDs, asset units, and the links from each report. |
| F-03 | A fixed-score detector returns a selected value, a reason, or no usable result. | Read the movement, detection, report count, and emitted IDs after commit. |
| F-04 | A signed-in reviewer and an authorized operator have separate test identities. | Compare the response codes and database state before and after each request. |
| F-05 | A clock-controlled feed provides new rows, repeated IDs, and a delayed receipt. | Compare the frozen snapshot, current collection, and refreshed first page. |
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
| EP-05 | A manual severity is High, Low, or an unrecognized string. | High creates a report. Low and the unrecognized string fail validation. |
| EP-06 | A closure request uses no session, an ordinary session, or an authorized session. | The first two requests return 401 and 403. Only the authorized request can change an open report. |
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
| ST-05 | A manual report is followed by the first real observation of its parent. | The report survives. The provisional status does not create a fictitious pending interval. |
| ST-06 | A synchronized node loses the method that supplied its sync flag. | After refresh, the report preserves uncertainty if the remaining evidence establishes only height. |
| ST-07 | A valid socket session expires before the next broadcast. | The server removes the session before delivering protected telemetry. |
| ST-08 | A block is interrupted after a partial write and then replayed. | Previously accepted identities remain stable. The completed checkpoint advances only after processing. |

### 5.3.5 Use Case Testing

Table 5.6 supplies one acceptance scenario per use case. Each UT identifier denotes a use case test. The corresponding preconditions and exception contracts appear in Section 3.4. The test actions below provide concrete stimuli and the observations needed to determine a verdict.

*Table 5.6: Acceptance tests for all functional use cases*

| Test ID | Use Case | Input and Action | Expected Outcome |
| --- | --- | --- | --- |
| UT-01 | UC-01 | Preview a local deployment, then emulate a host with one core and a host meeting all three minima. | The preview writes no files. The first host fails the resource check. The second reaches binary preparation. |
| UT-02 | UC-02 | Provide different heights for loopback and remote clients. Perform a local wait, then a remote check with waiting disabled. | The local result uses loopback. The remote result reflects one probe of the configured gateway. |
| UT-03 | UC-03 | Return a height without a sync flag, a supported empty pending response, and a failed receipt request. | The height remains visible. Sync is unknown, the pending source is available, and the receipt problem is reported separately. |
| UT-04 | UC-04 | Delay the block reader and supply a mined EVM object followed by a genuine pending entry in the pool fallback. | The pending reader continues, rejects the mined entry, and forwards the genuine pending object. |
| UT-05 | UC-05 | Decode one native payment and two distinct valid token logs. Repeat one indexed log and withhold precision for the other. | Three movements remain. The duplicate is suppressed, and the unresolved token has no invented quantity. |
| UT-06 | UC-06 | Store a token under a bare hash, attach an alert, then supply native value and a late pending observation. | The token keeps its ID and alert. The native movement has a separate ID. The late observation cannot regress the settled state. |
| UT-07 | UC-07 | Use nine earlier positive amounts, a future amount, a prior version of the same hash, and a different contract with the same symbol. | Only nine amounts contribute to the median. The vector contains six values. |
| UT-08 | UC-08 | Disable the detector for a new hash and an already scored hash. Restore it and invoke recovery. | The existing score survives, the new row initially has a null score, and recovery assesses that row without duplicating it. |
| UT-09 | UC-09 | Apply scores of 62, 83, 31, and 90 to one movement with a separate manual report. | The automatic alert changes from High to Critical and closes at 31. It remains closed at 90. The manual report is unchanged. |
| UT-10 | UC-10 | Supply 39.9, 40, 59.9, 60, 79.9, 80, and an unavailable result through controlled model responses. | The tiers are Low, Medium, Medium, High, High, and Critical. The unavailable result has no tier. |
| UT-11 | UC-11 | Create a Medium result with one reason, then rescore it as High with a different reason and read the saved detection. | The current fields show High. The initial tier, reason, and linked report ID remain available. |
| UT-12 | UC-12 | Pause a page, inject a new movement and a changed status for an existing ID, then resume. | The paused rows stay fixed, new arrivals are indicated, and the resumed list contains one current row for the existing ID. |
| UT-13 | UC-13 | Remove chain power from a fixture with positive total stake and leave one validator uptime unknown. | The API identifies the fallback, stake shares reflect the fixture, and the missing uptime is not displayed as zero. |
| UT-14 | UC-14 | Use one confirmed bridge parent with 3 QIE and two token payouts, plus an unrelated pending 2 QIE transfer on the same day. | The daily bucket shows two parents, four movements, 5 observed QIE, and 3 confirmed bridge QIE. |
| UT-15 | UC-15 | Create two reports for one movement and a third for its sibling. Compare a parent-hash search with an exact movement query. | The hash locates all three reports. The exact query returns only the first two, with independent alert IDs. |
| UT-16 | UC-16 | Issue a challenge and verify the matching signature. Repeat the same verification and inspect the active profile. | The first attempt issues a session. Reuse fails, and the profile reports the original address and permission state. |
| UT-17 | UC-17 | Submit two High reports with different reasons for an unseen hash and then ingest the first real observation. | Both reports survive on the same movement. The provisional parent contributes no invented execution transition. |
| UT-18 | UC-18 | Select one open report twice in a batch with a closed ID and a missing ID. Leave another open report on the same movement unselected. | The response counts one closure. The other open report remains open, and the score is unchanged. |
| UT-19 | UC-19 | Use distinct hashes to compare the two submission routes during a detector outage. Submit the first hash again. | The scoring request returns 200 with no score. Validation returns 503 with a saved movement. The repeated hash returns 409. |
| UT-20 | UC-20 | Observe one committed alert, one rolled-back write, and one expired subscriber with a delayed test receiver. | The valid subscriber sees the committed alert only. The expired subscriber is removed, and the receiver delay does not undo storage. |
| UT-21 | UC-21 | Compare a successful zero balance with an unsuccessful query. Request validator details without a session and then with a valid session. | The balance outcomes remain distinct. The protected request requires authentication and returns the provider presence indicator when authorized. |
| UT-22 | UC-22 | Use a mock provider with a format-valid fixture and a second request containing nonhexadecimal characters. Simulate provider rejection. | Only the format-valid request reaches the mock. The provider failure remains visible, and no confirmed movement is inferred. |
| UT-23 | UC-23 | Compare a live configuration with a distinct demo URL, an equal URL, and a simulation request without demo mode. | Only the isolated demonstration permits simulation. Matching URLs prevent demonstration startup. A live run ignores the simulator request. |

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

System testing follows an investigation across module boundaries. A controlled replay should include the authenticated API, database, background processing path, and browser. Table 5.12 identifies the observation that determines whether each complete workflow satisfies its contract.

*Table 5.12: End-to-end system acceptance scenarios*

| Test ID | Integrated Workflow | Required Evidence |
| --- | --- | --- |
| SY-01 | Start in demonstration mode, verify the mode badge, sign in, and inspect a seeded record. | The selected database differs from live storage. No live checkpoint advances. The console identifies sample data. |
| SY-02 | Replay a pending native payment, then its successful receipt with two token logs. Open the movement drawer and analytics. | One parent produces three distinct movements. Only native QIE contributes to the applicable QIE measures. |
| SY-03 | Open an automatic report, submit a manual concern, change the model result, and resolve only the manual report. | Exact history preserves two report IDs, the original automatic trigger, the updated model reason, and separate resolution states. |
| SY-04 | Expire the session during a paused feed, renew it, and resume. | The old subscriber receives no protected data. The renewed session retrieves the latest page and preserves movement identity. |
| SY-05 | Restart after a partial block and replay overlapping explorer data. | The final records match an uninterrupted run by identity, units, execution evidence, and report ownership. |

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

The node integration must support an operator who runs a local client and an analyst who can reach only a remote gateway. It separates deployment choices from protocol interpretation and isolates the collection of time-sensitive pending records from longer block-processing tasks.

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

The analytical pipeline combines an unsupervised detector with application rules that estimate priority. The distinction matters when interpreting a classification error. An unexpected alert may result from a feature, a learned decision, a traffic multiplier, or a watchlist match.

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

The persistence design makes an interaction reproducible after the browser disconnects. It uses a transaction boundary to coordinate changes, a stable identifier for later queries, and a distinct event channel for prompt notification.

### 6.4.1 Transaction Management and Migration

SQLAlchemy groups the movement and its related changes within a session. The caller commits the session after scoring. When a new native payment displaces a token from the bare hash, the application changes the token key without replacing its row. Both the original report link and the detection’s foreign key survive the change.

Alembic upgrades an existing schema through named revisions. The asset migration illustrates why migration testing needs populated fixtures. A migration that succeeds against an empty database may still assign a native symbol to an old token record with unknown units. The project’s selective backfill allows an uncertain legacy observation to remain uncertain.

### 6.4.2 Authentication and Event Delivery

The browser signs the issued message through ethers. The server checks the single-use challenge, verifies the recovered address, and issues a signed JWT. A JWT represents claims that a receiving service can validate (Jones et al., 2015). ValiGuard AI uses the claims to establish the session, then evaluates operator privileges separately for protected review actions.

The client uses ordinary HTTP requests to reconstruct authoritative state and Socket.IO to learn about changes. A stable alert ID supports independent dismissal and resolution of reports on the same movement. On reconnection, a history refresh restores current data even when the client missed an event during the interruption.

### 6.4.3 Console and Visualization

The React components maintain the active view, selected record, display preferences, and current connection state. A separate transaction drawer requests evidence on demand. This avoids sending the full feature document for every row merely to populate a scrolling list. It also makes the time of the selected detail request explicit.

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

The central question of this project is whether a validator can follow an unusual transfer from its first available observation to a documented review decision. The implementation answers that question through linked evidence. The strength of the answer depends on provider visibility, asset identification, and the scope of the tests.

## 7.1 Summary of the Project

ValiGuard AI integrates node orchestration, network observation, anomaly assessment, and alert investigation for QIE Network V3. Its data model assigns a stable identity to each movement. A reviewer can inspect the parent transaction while retaining the parties, unit, execution state, and assessment of a particular payout.

The monitoring service reconciles evidence as it arrives. A movement can be pending, confirmed, or failed and may temporarily lack a score. The system can update a successful assessment when richer information arrives. An automatic report retains its first qualifying trigger, and a manual report preserves an independent account of the concern.

The console brings these records together with source health and validator statistics. An operator can check the availability of a pending feed, pause the visible list, inspect the evidence for a movement, and determine which reports remain open. The same identity is available for later retrieval after a browser disconnects.

## 7.2 Assessment of Objectives

Table 7.1 compares the four objectives from Chapter 1 with the evidence available at the end of the evaluation. An implemented mechanism and a demonstrated field outcome answer different questions, so each row also identifies the remaining verification work.

*Table 7.1: Objective assessment and remaining evidence*

| Objective | Evidence Available | Conclusion and Remaining Work |
| --- | --- | --- |
| Observe eligible QIE bridge activity | Separate pending readers, block and receipt processing, replay tests, and source health reporting support reconciliation. | The observation mechanism is implemented. A complete independent inventory for a fixed mainnet interval is still needed to measure coverage. |
| Estimate risk within the target time | The saved forest reproduced the reference confusion matrix. Each of the 100 local detector probes completed below 100 ms. | The limited detector experiment met its timing target. Full live inference, alert delivery, and performance under congestion remain unverified. |
| Support a unified investigation | The console and API connect movement details, source health, analytics, alerts, and resolution outcomes through stable identifiers. | Automated checks support the tested transformations and review rules. A supervised user study is needed to measure investigation time and interpretation errors. |
| Automate setup and verification | The CLI supports explicit target selection, preview, resource validation, and bounded synchronization checks. | Deployment logic is present. A matrix of clean host installations and observed synchronization outcomes would establish operational portability. |

## 7.3 Interpretation of Results

The direct model reproduction identified all 1,500 supplied synthetic anomalies and classified 71 of 6,000 held-out normal examples as anomalous. The composition of that dataset matters. Synthetic anomalies represent one fifth of the evaluation population. A deployment with a much lower prevalence can produce a different proportion of correct alerts even if the underlying detection and false positive rates remain stable.

An illustrative calculation shows the effect. Suppose 10,000 observations contain ten genuinely anomalous cases. If an illustrative detector finds all ten and incorrectly flags 1.18% of the other 9,990 observations, a reviewer would receive approximately 118 false positives alongside the ten true positives. Only about 8% of the resulting findings would be true positives. This example illustrates the sensitivity of precision and precision-recall trade-offs to low real-world incident prevalence (Saito & Rehmsmeier, 2015), a factor that also shapes practitioner threshold tuning and alert-fatigue management (Ma et al., 2025). The actual prevalence of incidents in QIE traffic remains unknown.

The application adds contextual rules after the forest prediction. A watchlist match can elevate a movement independently of the statistical decision. Automatic closure can later reduce the number of open reports. For that reason, the number of predicted anomalies, the number of currently flagged movements, and the number of unresolved reports need not agree.

## 7.4 Limitations

The monitor sees the QIE evidence made available by its providers. It cannot observe every private submission or establish complete mempool visibility from an empty response. A fresh worker begins near the current chain height when it has no checkpoint. A historical chart may consequently represent only part of its earliest displayed day.

Some asset quantities depend on metadata that a provider may not supply. A missing precision value prevents safe conversion. A confirmed native transfer involving a known bridge establishes a local movement, but the intended recipient’s outcome on another network requires separate evidence. The design preserves these boundaries in its units and status labels.

The evaluation uses calibrated synthetic anomalies and a particular selection of normal examples. It does not establish the model’s ability to recognize every future incident. The automated regression results also exclude independent validation of production topology, sustained traffic, and operator effectiveness. The system’s confidence field has not been calibrated as a probability of financial loss.

## 7.5 Conclusion

The project demonstrates that an off-chain monitoring application can preserve a traceable link between an observed QIE movement, an explanation of its assessed priority, and an independent review decision. The strongest evidence concerns movement identity, state reconciliation, deterministic severity rules, and reproduction of the saved detector evaluation.

The practical contribution is the ability to answer a specific investigation question. An operator can identify the payment that generated a report, examine the evidence available at that time, compare the current assessment, and close only the selected report. Establishing complete field coverage or a reduction in actual losses would require further evidence beyond this implementation and its controlled evaluation.

<!-- PAGE BREAK -->

**Chapter 8**

**User Manual**

**Chapter Overview**

This manual guides operators, reviewers, and evaluators through installation, mode selection, sign-in, investigation, and recovery. It explains how to confirm that the intended data source is active before interpreting an alert or changing its review state.

<!-- PAGE BREAK -->

# Chapter 8: User Manual

Start by identifying whether the session is intended for demonstration or live monitoring. The distinction affects the database, the source of the visible activity, and the meaning of an apparent resolution. During an investigation, preserve the movement and alert identifiers before changing filters or closing a report.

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

### 8.2.3 Preview or Verify the Node Target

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

On a prepared Linux host, use the native Python path and select `local`. Supply the approved genesis source through configuration or the `--genesis-url` option when required. WSL startup expects existing initialized files. Omit `--no-start` when startup is intended. Omit `--no-wait-sync` to request the bounded synchronization wait. Confirm that a self-hosted check addresses the local node. A complete setup report alone does not establish validator registration.

## 8.3 Starting and Stopping the Application

The launcher checks dependencies, verifies the port configuration, applies database migrations, and starts the services in order. Its health check precedes startup of the console. Review the selected database before running a migration against an existing installation.

### 8.3.1 Demonstration Mode

For a practice session, start the demonstration environment from the repository root.

```powershell
.\venv\Scripts\python.exe start_project.py --demo --no-browser
```

Open `http://127.0.0.1:3001` and confirm the **Demo data** indicator. The console uses sample activity. The live worker and checkpoint writes are disabled. Some demonstration interactions update the sample view locally. They do not establish that a live database record changed.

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

Check the node height and synchronization status. Inspect the status of each enabled feed and the model. A live-mode badge establishes the selected application mode. It cannot confirm that every provider method is available. A new installation without a checkpoint begins with current observations, so historical charts may be incomplete.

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

A session normally expires after 24 hours. If the stored session remains valid for the selected address, the console can reuse it. Otherwise, it requests a new proof. To disconnect, select the connected wallet control and verify that Profile reports a signed-out state. Disconnecting clears the local wallet context and stored token. It does not modify on-chain account data.

## 8.5 Console Navigation

The sidebar provides the views in Table 8.3. Begin with the operational overview before interpreting a quiet list or a sudden change in alert volume.

*Table 8.3: Console views and the questions they answer*

| View | Question | What to Check |
| --- | --- | --- |
| Overview | Is the monitoring path healthy? | Compare node readiness, feed status, model availability, summary metrics, network traffic (daily counts, observed native QIE, and confirmed bridge QIE), risk severity distribution, recent movements, and unresolved findings. |
| Transactions | Which movement needs attention? | Check the amount, asset, observed state, risk tier, and selected movement details. |
| Analytics | How has observed activity changed? | Compare 24h average anomaly score, WebSocket delivery, peak throughput, live inference latency, 7-day daily transaction counts, settled bridge liquidity, saved evaluation metrics, and verified bridge routes. |
| Validators | Which validator evidence is available? | Read recorded stake, voting power, activity, and available uptime. |
| QIE news | What background material is available? | Open a built-in article. Its content is explanatory and does not establish the current network state. |
| Alerts | Which reports remain open, and why? | Compare creation dates, reason headings (`Original trigger` vs. `Alert reason`; exact `alert_origin` in API output), latest assessments, and resolution states. |
| Profile | What can this session do? | Confirm the current wallet, authentication status, and operator permission. |

At desktop widths, select **Collapse sidebar** to display the compact rail and **Expand sidebar** to restore the labels. Use the theme control to change the display. On narrow screens, open the menu and select a destination. The drawer also closes when the user selects the backdrop or presses Escape. Preference restoration depends on browser storage availability.

## 8.6 Investigating a Movement

Use the transaction list to select the payment of interest. The parent hash is useful for a chain lookup, but the movement ID is more precise when reviewing several transfers from one receipt.

### 8.6.1 Pause and Inspect the Feed

1. Open **Transactions** and locate the row by its time, parties, amount, and asset. The live view loads 15 records per page.
2. Select **Pause feed** if incoming rows make selection difficult. The list remains fixed while the application counts new arrivals.
3. Select the movement and wait for **Transaction details**. If the request fails, use **Retry**. A failed lookup does not establish that the movement disappeared.
4. Inspect the observed execution history, source, destination, amount, and unit. Use the copy control if the parent hash is needed for an independent lookup.
5. Inspect the risk evidence and select **Inspect alerts** to open reports for that movement. Record the relevant alert IDs before changing the search.
6. Return to the list and select **Resume feed**. The console refreshes the first page to include recent activity.

### 8.6.2 Interpret Risk Evidence

Table 8.4 translates the score into review priorities. A score is independent of execution status. Even a confirmed transaction may require investigation, and a failed transfer may retain an earlier report.

*Table 8.4: Risk labels and appropriate review actions*

| Display | Score | Interpretation and Action |
| --- | --- | --- |
| Unscored | No value | Check model readiness and revisit the movement after recovery. |
| Normal or Low | Below 40 | A scored record exists. Check for an independent manual report if there is an external concern. |
| Medium | At least 40 and below 60 | Examine the trigger and compare the transfer with its asset history. |
| High | At least 60 and below 80 | Review the sender, route, amount, and available execution evidence promptly. |
| Critical | 80 through 100 | Prioritize investigation and follow the organization’s incident review procedure. |

Read **Historical reference** together with its sample size and calculation method. If the amount is shown as a multiple of the reference, confirm that the token contract and unit match the intended asset. An empty baseline cannot support a claim that the amount is typical.

Review the five-minute sender activity, model time in UTC, wallet watchlist, traffic sensitivity, and model version when available. A field marked **Not recorded** supplies no positive or negative evidence. If an **Original alert trigger** differs from the current explanation, preserve both in the investigation record.

### 8.6.3 Interpret Traffic and Validator Measures

Open **Overview** to inspect **Network traffic** (switching between **Transactions**, **Network QIE** observed native volume, and **Bridge QIE** confirmed bridge volume) and **Risk distribution** for daily severity counts. Open **Analytics** to review **Daily transactions · Last 7 days** (distinct parent counts), **Settled bridge liquidity** (confirmed QIE across verified routes), **Bridge routes** (observed QIE and settled QIE per route), and **Live model latency**. Compare the daily counts with the movement list for the same interval, as a single parent may explain multiple rows. Copy a contract address from **Bridge routes** only when the route supplies a valid registered EVM address.

Review the timing sample count before drawing conclusions about performance. A newly connected browser may have few eligible events. Demo mode provides no live measurement. Open **Validators** to inspect listed validator activity and available uptime. If the source of a voting-power figure matters, consult the protected validator statistics response and record whether the value came from the chain or the stake-share fallback.

## 8.7 Alert Review and Resolution

A report is an independent review record. Before resolving it, verify its ID, origin, movement, and reason. An alert’s disappearance from a filtered list can result from an updated status or filter. Use history to confirm the outcome.

### 8.7.1 Find and Compare Reports

Open **Alerts**. Select severity and resolution status, enter the UTC date range, and supply a full or partial transaction hash if needed. Select **Apply**. Use **Reset** to clear criteria and selection before beginning an unrelated investigation. The standard history page contains up to 50 reports.

Compare the displayed reason heading with the original trigger and current model reason. Automatic reports show an **Original trigger** heading alongside **Latest ML assessment** when rescoring changed the explanation, whereas manual and legacy/unclassified reports display an **Alert reason** heading without distinguishing those two origins visually in the console. To compare exact **automatic**, **manual**, and **unknown** `alert_origin` values, inspect the `GET /api/v1/alerts` API response. Read the trigger first, then examine the current model reason when it differs. An `unknown` origin indicates insufficient evidence to classify the report. A manual report can retain a concern even if the model considers the movement Low.

For an exact search through the authenticated interface, use `GET /api/v1/alerts?alert_id=42` to retrieve the illustrative report numbered 42. Use `GET /api/v1/alerts?transaction_id=17` for all reports associated with the illustrative movement numbered 17. Substitute the actual IDs from the investigation. A hash search can return additional sibling movements.

### 8.7.2 Record a Manual Concern

An authenticated API client can submit a manual concern to `POST /api/v1/bridge/alert`. Supply the exact `transaction_hash` used for the intended movement, a `severity` of Medium, High, or Critical, and a concise `reason`. Check the intended key carefully when several payouts share a parent. The report resource can create a provisional movement if the submitted key is unknown.

Record the returned `alert_id` and retrieve that report through history. Verify the message and the associated movement. Keep the reason within 500 characters to preserve it in full. The report expresses an observation by the reporter. It does not change the model score or establish that the network included a transfer.

### 8.7.3 Resolve One or More Reports

For one report, confirm that Profile grants resolution permission. Open the intended alert and select **Resolve**. Query the resolved history or reopen the exact report to confirm the final status. A closed report remains part of the audit record.

For a batch, select the intended open reports individually or use **Select All Unresolved** for the displayed results. Review the selection count and the underlying movement IDs. Select **Resolve Selected** only after confirming the group. Refresh history and verify that unrelated reports remain open. A concurrent operator may already have closed some selected records.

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

Select **Contact support** to open `/contact`. Enter a reply email and a description of the operation, mode, UTC time, and observed error. Include the relevant nonsecret identifiers when appropriate. If an email destination is configured, **Open email draft** prepares a message in the local email client. Otherwise, **Copy support request** copies the text for use in the appropriate support channel. The page does not automatically send the request.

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

The most consequential requirements describe what must stay unchanged while new information arrives. An assessment may change without changing the identity of the movement. A review may close without changing execution. An unavailable source may reduce confidence in coverage without changing a previously confirmed outcome.

### 9.1.1 Choose the Correct Unit of Analysis

Counting every observation would overstate traffic whenever a pending entry reappeared in a block. Counting only parent hashes would conceal individual token payouts. The project needs both levels. Movement-level identity supports investigation, while parent-level grouping supports network traffic measurement.

The same distinction applies to alerts. A reviewer can submit a valid concern about an event that already has an automatic report. Treating the movement ID as an alert ID would make it difficult to close one concern without affecting the other. Stable identifiers are therefore a functional requirement with consequences for the user interface, database, and tests.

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

The proposed enhancements are ordered by their contribution to reliable measurement and investigation. Each proposal includes a way to judge progress. None of the proposed capabilities is assumed in the evaluation reported in Chapter 5.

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

ValiGuard AI Project Team. (2026). *ValiGuard AI: Anomaly detection and real-time security monitoring for blockchain* (Revision 81522cf) [Computer software, project documentation, and evaluation data]. Department of Software Engineering, The University of Lahore.

Vogelsteller, F., & Buterin, V. (2015, November 19). *ERC-20: Token standard* (Ethereum Improvement Proposal No. 20). Ethereum Improvement Proposals. [https://eips.ethereum.org/EIPS/eip-20](https://eips.ethereum.org/EIPS/eip-20)

Wu, J., Yuan, Q., Lin, D., You, W., Chen, W., Chen, C., & Zheng, Z. (2022). Who are the phishers? Phishing scam detection on Ethereum via network embedding. *IEEE Transactions on Systems, Man, and Cybernetics: Systems, 52*(2), 1156–1166. [https://doi.org/10.1109/TSMC.2020.3016821](https://doi.org/10.1109/TSMC.2020.3016821)

Xu, J., Wang, C., & Jia, X. (2023). A survey of blockchain consensus protocols. *ACM Computing Surveys, 55*(13s), Article 278, 1–35. [https://doi.org/10.1145/3579845](https://doi.org/10.1145/3579845)

<!-- PAGE BREAK -->

## Appendix B: Index

The index uses numbered sections as locators so that references remain valid when diagrams are resized or the document is repaginated. A locator prefixed by a requirement or use case code identifies a specific contract in addition to its section.

### A–C

- **Account balance.** Sections 3.4.21, 4.5.21, and 8.4.
- **Activity diagrams.** Section 4.5 and Table 4.9.
- **Alert history.** FR-15, Sections 3.4.15, 4.5.15, and 8.7.1.
- **Alert origin.** Sections 4.2.2, 4.7.15, and 8.7.1.
- **Alert resolution.** UC-18, Sections 4.5.18, 4.6.18, and 8.7.3.
- **Analytics.** Sections 4.5.14, 4.6.14, and 8.6.3.
- **Anomaly detection.** Sections 2.1.3, 4.5.8, 5.5.1, and 6.3.
- **Application programming interface.** Sections 2.2.1, 4.9, and 6.4.2.
- **Architecture.** Section 4.1 and Figure 4.1.
- **Asset identity.** Sections 3.4.5, 4.5.5, 4.5.7, and 6.3.1.
- **Authentication.** FR-16, Sections 4.6.16, 6.4.2, and 8.4.
- **Automatic alerts.** Sections 3.4.9, 4.5.9, and 5.3.3.
- **Baseline, asset-specific.** Sections 2.1.3, 4.5.7, and 8.6.2.
- **Black box testing.** Section 5.3.
- **Block checkpoints.** Sections 2.2.5, 4.3.2, 6.2.3, and 8.3.3.
- **Boundary value analysis.** Section 5.3.2 and Table 5.3.
- **Bridge attribution.** Sections 1.9, 4.5.14, and 8.6.3.
- **Broadcast, signed transaction.** FR-22 and Sections 4.5.22 and 4.6.22.
- **Class diagram.** Section 4.4 and Figure 4.5.
- **Collaboration diagrams.** Section 4.7.
- **Competitive analysis.** Sections 1.6 and 1.7.
- **Component diagram.** Section 4.9 and Figure 4.77.
- **Configuration.** Sections 4.10, 8.2.2, and 8.2.3.
- **Confusion matrix.** Section 5.5.1 and Table 5.8.
- **Coverage, network observations.** Sections 1.4, 5.5.3, and 9.3.1.
- **Coverage, structural testing.** Sections 5.4.2–5.4.4.
- **Cyclomatic complexity.** Section 5.4.1.

### D–H

- **Data dictionary.** Section 4.2.2 and Tables 4.1–4.7.
- **Data flow diagrams.** Sections 4.3.1 and 4.3.2.
- **Database migration.** Sections 4.2.3, 6.4.1, and 8.3.
- **Decision table testing.** Section 5.3.3.
- **Demonstration mode.** UC-23 and Sections 4.5.23 and 8.3.1.
- **Deployment diagram.** Section 4.10 and Figure 4.78.
- **Detector adapter.** Sections 2.3.2, 4.4, and 6.3.2.
- **EIP-191 signing.** Sections 2.2.5, 4.6.16, and 8.4.
- **Entity relationships.** Sections 4.2.1 and 4.2.2.
- **Equivalence partitions.** Section 5.3.1.
- **ERC-20 transfers.** Sections 4.5.5 and 6.2.2.
- **Evaluation dataset.** Sections 5.5.1, 6.3.2, and 7.3.
- **EVM receipts.** Sections 4.3.2, 4.5.4, and 4.5.5.
- **Execution status.** Sections 4.8.1, 5.3.4, and 8.6.1.
- **False positives.** Sections 2.1.3, 5.5.1, and 7.3.
- **Feature extraction.** Sections 4.5.7, 4.6.7, and 6.3.1.
- **Feed health.** FR-03 and Sections 4.5.3 and 8.8.
- **Functional requirements.** Section 2.3.1 and Table 2.3.
- **Gap analysis.** Section 1.8.
- **Hardware requirements.** SR-01 and Section 2.3.2.
- **Historical reference.** Sections 4.5.7 and 8.6.2.

### I–P

- **IBC messages.** Sections 2.1.2, 4.5.5, and 4.5.6.
- **Inference latency.** Sections 2.3.2, 5.5.2, and 9.2.2.
- **Installation.** Sections 8.2.1 and 8.2.3.
- **Isolation Forest.** Sections 4.5.8, 5.5.1, and 6.3.1.
- **JSON Web Token.** Sections 2.3.2, 4.5.16, and 6.4.2.
- **Manual reports.** FR-17 and Sections 4.6.17 and 8.7.2.
- **Mempool.** Sections 2.1.3, 4.5.4, and 6.2.2.
- **Model recovery.** Sections 3.4.8, 4.5.8, and 5.6.
- **Movement identity.** Sections 1.5, 4.2.2, 4.5.6, and 9.1.1.
- **Network traffic.** Sections 4.5.14 and 8.6.3.
- **Node orchestration.** Sections 3.4.1, 3.4.2, 6.2.1, and 8.2.3.
- **Non-functional requirements.** Section 2.3.2 and Table 2.5.
- **Operator permissions.** Sections 4.7.18, 8.1, and 8.4.
- **Original trigger.** Sections 4.5.11, 8.6.2, and 9.1.3.
- **Parent transaction.** Sections 1.4, 2.1.3, and 4.5.14.
- **Path coverage.** Section 5.4.4.
- **Paused feed.** Sections 4.5.12, 4.6.12, and 8.6.1.
- **Performance testing.** Section 5.5.
- **PostgreSQL.** Sections 2.3.2, 4.10, and 6.4.1.
- **Precision and recall.** Sections 5.5.1 and 7.3.
- **Profile.** Sections 8.4 and 8.5.

### Q–Z

- **QIE Network V3.** Sections 1.2, 2.1.2, and 6.2.
- **QIE news.** Sections 2.2.2 and 8.5.
- **Rate limits.** Sections 2.3.2 and 5.5.3.
- **Regression testing.** Section 5.8.
- **Requirements traceability.** Sections 4.11 and 5.3.5.
- **Risk score.** Sections 4.5.8, 4.5.10, and 8.6.2.
- **Sequence diagrams.** Section 4.6.
- **Severity thresholds.** Sections 4.5.10, 5.3.2, and 5.4.
- **Socket.IO.** Sections 4.5.20, 4.9, and 6.4.2.
- **Software quality assurance.** Sections 5.1 and 5.2.
- **State transitions.** Sections 4.8 and 5.3.4.
- **Stress testing.** Section 5.6.
- **Support requests.** Section 8.8.
- **Synchronization.** Sections 4.5.2, 4.8.2, and 8.2.3.
- **System testing.** Section 5.7.
- **Tendermint.** Sections 2.1.3, 4.3.2, and 6.2.1.
- **Token precision.** Sections 4.5.5, 5.3.1, and 8.8.
- **Transaction details.** Sections 4.6.12 and 8.6.1.
- **Troubleshooting.** Section 8.8.
- **Unscored movements.** Sections 4.5.8, 5.3.1, and 8.6.2.
- **Use case testing.** Section 5.3.5.
- **Validator voting power.** Sections 4.5.13, 4.7.13, and 8.6.3.
- **Wallet watchlist.** Sections 4.5.8, 6.3.3, and 8.6.2.
- **Webhook delivery.** Sections 4.5.20 and 4.7.20.
- **White box testing.** Section 5.4.
- **WSL.** Sections 2.2.4 and 8.2.3.
