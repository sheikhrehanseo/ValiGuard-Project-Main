# ValiGuard-AI: Unsupervised Behavioral Screening and Alert-Budgeted Transaction Triage at Blockchain Validator Nodes

**Sheikh Rehan**¹˒²˒\* *(Add FYP Supervisor and eligible co-authors with ORCID IDs prior to submission)*  
¹ Department of Software Engineering, The University of Lahore, Lahore, Pakistan  
² Tech Orbito (`sheikh.rehan@techorbito.com`)  

> **Submission Preparation Note (Remove Before Journal Submission):** This complete revised manuscript restructures [ValiGuard-AI_Manuscript.docx](ValiGuard-AI_Manuscript.docx) to align with the December 2, 2026 repository implementation and incorporates empirical same-dataset baselines, 10-seed stealth stress tests, real ERC-20 token archive replay, feature/policy/`history_size` ablations, exact $2^6$-subset Shapley attribution checks, cross-chain alert-budget curves, failure analysis, and measured local service telemetry. Prior to submission, fill in the two external author/experiment items listed in Section VIII.

---

## Abstract

Blockchain validator nodes routinely verify cryptographic signatures and syntactic validity while lacking real-time evidence on whether a transaction's transfer amount, sender cadence, or timing warrants security triage. Cross-chain monitors reconstruct paired source–destination records or execution traces, yet validator-facing feeds often encounter pending or unlinked transfers before counterpart records or attack labels exist. We present **ValiGuard-AI**, an advisory, non-atomic transaction screening and node-telemetry system deployed alongside QIE validator feeds. ValiGuard-AI maintains causal, hash-deduplicated rolling baselines per asset contract to extract a compact six-dimensional behavioral vector—positive-only normalized value, sender self-baseline burst deviation, and cyclical hour/weekday coordinates—and combines a tuned Isolation Forest with an explicit rule layer enforcing zero-value contract suppression, extreme-value escalation, watchlist matching, and a four-tier severity scale (`Low`, `Medium`, `High`, `Critical`). On a chronological evaluation over 30,000 unflagged QIE mainnet observations (24,000 train, 6,000 held-out presumed normal) paired with 1,500 calibrated anomalies, ValiGuard-AI outperforms seven same-dataset statistical, rule-based, density, margin, and reconstruction baselines, achieving `95.48%` precision (`96.28%` when unified at production `history_size=1000`), `97.69%` F1 (`98.10%` at `1000`), `0.9989` AUROC, and `0.9937` AUPRC while limiting false alarms to `11.83` alerts per 1,000 presumed-normal transfers (`9.67` at `1000`). Stress-testing against zero-value skew and stealthy low-value probes across 10 seeds quantifies the exact limits of single-chain behavioral isolation: false-positive density rises to `16.58%` within the `374` true positive-value holdout subset, and recall drops to `43.66% ± 1.40%` (AUPRC `0.8426`) on stealthy low-magnitude probes. Replaying 57,221 archived real QIE mainnet transactions—including 1,779 decoded ERC-20 token transfers—and historical Nomad (`4,649` payouts) and Ronin (`22,832` payouts) bridge histories shows that production `High+` tiering cuts Nomad background warnings by `93.1%` (`968` to `67`, `1.49%` rate) while preserving `75/167` (`44.91%`) incident detections, and cuts Ronin background warnings by `85.6%` (`3,721` to `535`) while retaining `2/2` incidents. Isolated end-to-end benchmarking (`N=500`) yields `5.127 ms` mean (`8.067 ms` p95) for model scoring and `9.060 ms` mean (`14.472 ms` p95, `110.3` TPS) including transactional SQLite WAL persistence and payload serialization, with `+0.7 MiB` process memory growth.

**Index Terms:** anomaly detection, alert budgeting, blockchain monitoring, cross-chain bridges, Isolation Forest, transaction screening, validator nodes.

---

## I. Introduction

Cross-chain bridges and multi-chain validators transfer assets across independent ledgers where consensus finality on a receiving chain does not guarantee economic authorization on the originating chain [1]–[4]. A properly signed payout emitted by a compromised bridge contract, spoofed oracle message, or drained custody account passes cryptographic and EVM execution checks seamlessly. Moreover, pending transaction streams expose time-sensitive adversarial activity prior to block confirmation [5]. While validator operators continuously track synchronization status, peer count, and block height, conventional node telemetry gives no behavioral signal indicating whether an individual transfer represents an abnormal asset outflow or a sudden deviation from a sender's prior cadence.

Existing blockchain anomaly detectors bridge part of this gap using labeled forensic graphs [6], address-level neighborhood embeddings [7], symbolic protocol invariants [8], or cross-domain execution trace reconstruction [4], [9], [10]. Although paired source–destination monitors such as XChainWatcher [4] and graph models such as BridgeGuard [9] and BridgeShield [10] achieve strong detection performance when complete execution traces and counterparty events exist, those dependencies introduce latency and coverage gaps on a live validator feed. A validator node observing mempool or newly confirmed local transactions must triage events **before** source-chain counterparts reconcile, **without** token-specific exploit labels, and under strict human review budgets [11], [12].

Fixed heuristic rules do not generalize across heterogeneous on-chain traffic. A static unit threshold triggers persistently on low-denomination tokens while ignoring high-value drains on high-precision wrapped assets; similarly, a global transaction-rate limit penalizes benign smart contracts that dispatch routine batch heartbeats. Conversely, naive unsupervised clustering trained on raw mainnet traffic is confronted with severe label scarcity [13] and dominated by routine zero-value contract invocations—which account for `97.20%` (`23,327/24,000`) of our QIE training stream—masking true false-alarm density among value-bearing transfers.

### A. Threat Model and Advisory Scope

We consider an **external or key-compromise adversary** targeting validator-observed transfers and custody/bridge payout accounts. Following standard anomaly taxonomies separating point, contextual, and collective outliers [14], the adversary can:
1. Initiate abrupt high-magnitude asset outflows (`value_spike`, point outlier) from an existing or newly created address using valid signatures;
2. Trigger automated draining or sweeping outside a network's typical active hours (`odd_hours`, contextual outlier);
3. Execute rapid sequential payout bursts (`freq_burst`, collective outlier) within short sub-5-minute intervals; or
4. Attempt **evasion via low-value probes** (`stealth` sweeps kept below historical extreme quantiles) or newly funded sender addresses (`cold-start` evasion).

**Trust Boundaries and Non-Goals:** ValiGuard-AI trusts the local/configured RPC and Explorer endpoints only for syntactically valid block/mempool observations and explicitly treats node telemetry separately from behavioral transaction risk. Crucially, ValiGuard-AI is designed strictly as an **advisory operator-triage layer**: it holds zero consensus voting power, never halts block production, and never automatically freezes user transactions. Because an authorized whale migration and an unauthorized bridge withdrawal can occupy identical regions of a six-feature space [15], human investigation and cross-chain corroboration remain mandatory prior to incident response.

### B. Research Questions and Contributions

To rigorously establish both detection utility and deployment feasibility, this study investigates four empirical research questions:
- **RQ1 (Baseline Competitiveness):** How does ValiGuard-AI's six-feature Isolation Forest compare against same-dataset statistical heuristics and unsupervised density, margin, and reconstruction baselines on chronological QIE traffic?
- **RQ2 (Feature, Policy, Skewness & Attribution Sensitivity):** How severely does mainnet zero-value skewness distort total-stream false-positive rates, how does performance change under stealthy low-value attacks and real ERC-20 token traffic, and what are the isolated effects of each feature group, production override rule, rolling `history_size`, and exact Shapley driver?
- **RQ3 (Cross-Chain Transferability & Alert Budgets):** When transferred zero-shot to historical Nomad and Ronin payouts, what exploit recall is achievable under fixed daily operator alert budgets (`Top-k%` and `Medium+/High+/Critical` tiers), and what structural properties cause missed detections?
- **RQ4 (Runtime Cost):** What end-to-end latency, tail (`p95`/`p99`) overhead, throughput, and memory footprint does the full scoring-plus-persistence pipeline impose alongside validator telemetry?

This paper makes four verified contributions:
1. **End-to-End Advisory Architecture (`ValiGuard-AI`):** A validator-facing monitoring stack combining multi-interface QIE/EVM/Cosmos ingestion, protobuf/ERC-20 decoding, pluggable detector registry (`BaseAnomalyDetector`), EIP-191 Web3 wallet authentication, idempotent transaction->detection->alert lifecycle management, and real-time Socket.IO telemetry.
2. **Causal, Value-Separated Behavioral Pipeline:** A hash-deduplicated per-asset feature extractor enforcing positive-only value scaling, sender self-baseline frequency deviation, and explicit zero-value contract suppression separated from undecoded (`value=None`) raw entries.
3. **Comprehensive Empirical Evaluation & Audit:** A reproducible same-dataset comparison across eight detectors (`AUROC`, `AUPRC`, `Alerts/1k`), a 10-seed stealthy stress benchmark, a 57,221-row real QIE + ERC-20 archive replay, feature/policy/`history_size` ablations, and exact $2^6$ interventional Shapley audit checks exposing reason-text edge cases.
4. **Cross-Chain Budget Curves & Root-Cause Failure Taxonomy:** Operating-point recall-vs.-workload analysis on historical Nomad and Ronin payouts, paired with a quantitative root-cause characterization of all 21 missed Nomad incident hashes and 71 QIE holdout false positives.

---

## II. Related Work and Research Gap Synthesis

Prior work relevant to validator-level transaction triage spans three research streams: (1) unsupervised anomaly detection and imbalanced evaluation theory, (2) address- and transaction-level forensic blockchain classification, and (3) cross-chain interoperability security and multi-stage bridge monitors.

### A. Unsupervised Outliers, Extensions, and Imbalanced Screening

Liu et al. [15] introduced **Isolation Forest (iForest)**, proving that anomalies isolate closer to tree roots under random axis-aligned partitioning without $O(n^2)$ pairwise distance matrices. Hariri et al. [16] subsequently demonstrated that axis-parallel splits in standard iForest can create rectangular bias artifacts in sparse regions and proposed hyperplane splits (*Extended Isolation Forest*), an architectural trade-off directly relevant to low-magnitude off-hours evasion. Density-based **Local Outlier Factor (LOF)** [17] compares local reachability density against $k$-nearest neighbors, whereas **One-Class SVM** [18] learns a maximum-margin hypersphere enclosing nominal support, and deep reconstruction autoencoders [19] flag elevated input-to-output residuals; we evaluate all three paradigms directly against iForest on identical QIE vectors in Section V.

Under severe class imbalance, Davis and Goadrich [20] proved that Precision–Recall (PR) dominance diverges from ROC dominance, and Saito and Rehmsmeier [11] established why ROC curves conceal high false-alarm burdens when positives are rare—reinforcing Axelsson's classical **base-rate fallacy** analysis of intrusion-detection alert queues [21].

### B. Single-Chain Graph, Sequence, and Forensic Classification

On Bitcoin UTXO graphs, Weber et al. [6] benchmarked tabular ensembles and Graph Convolutional Networks (GCNs) on the 203,769-transaction Elliptic dataset under a temporal partition (`95.60%` precision, `67.00%` recall, `78.80%` F1 for all-feature Random Forest). Recognizing that supervised forensic labels are seldom complete in production, Lorenz et al. [13] specifically studied **label scarcity** on Elliptic and demonstrated how unsupervised anomaly detectors complement active labeling when labeled illicit patterns are sparse.

On account-based smart-contract ledgers, T. Chen et al. [22] systematically characterized Ethereum money-flow, contract-creation, and contract-invocation topologies. Building on transaction graph structure, Wu et al. [7] proposed `trans2vec`, fusing amount- and time-biased random walks with a One-Class SVM to classify phishing addresses (`92.70%` precision, `89.30%` recall, `90.80%` F1 at 64 dimensions). Subsequent models incorporated temporal edge aggregation (`TTAGN` [23]) and pre-trained sequential transformers (`BERT4ETH` [24]) to mitigate transaction repetitiveness and skewness. However, account-level graph embeddings and multi-hop sequence encoders classify **addresses** only after aggregating historical neighborhoods rather than triaging individual pending or newly mined asset payouts on a single validator node.

### C. Cross-Chain Interoperability Security and Multi-Stage Monitors

Zamyatin et al. [1] formalized cross-chain communication protocols and proved fundamental impossibility bounds on trustless cross-ledger verification without external trust or synchronization assumptions, while Belchior et al. [2] synthesized interoperability architectures across heterogeneous blockchains. Systematizations of DeFi and bridge failures by Zhou et al. [12] (181 incidents, 103 non-atomic), M. Zhang et al. [3] (12 attack vectors, 10 empirical categories), and Lee et al. [25] (*SoK: Not Quite Water Under the Bridge*) establish that compromised validators, flawed signature verification, and destination-chain minting bugs repeatedly bypass local syntactic validity checks—as exemplified by the Ronin and Nomad exploits.

Automated detectors such as `Xscope` [8] encoded symbolic protocol security properties across four bridges, while `XChainWatcher` [4] expressed cross-chain Datalog consistency invariants over ~81,000 paired Nomad and Ronin transactions, identifying known attacks plus 37 unauthorized transfers. More recently, `BridgeGuard` [9] (`94.00%` target-chain attack recall, `91.96%` F1; `66.00%` source-chain recall) and `BridgeShield` [10] (`95.00%` precision, `93.14%` recall, `93.78%` F1 on destination attack graphs) showed strong detection accuracy when execution traces and heterogeneous source–relay–destination graphs are available. Yet both systems presuppose trace-level graph construction and cross-domain linkage unavailable during single-node pending or unlinked local ingestion.

### D. Gap Synthesis

Table I contrasts prior literature structurally across all three domains. Rather than replacing paired cross-chain verifiers [4], [9], [10], ValiGuard-AI addresses the **pre-corroboration, label-free node screening gap**: providing sub-15 ms per-transaction triage across both native transfers and ERC-20 events while explicitly measuring alert-budget workload under extreme zero-value skew.

**Table I. Structural Comparison of Prior Anomaly, Blockchain Forensics, and Bridge Security Literature**

| Study | Domain & Unit | Supervision & Inputs Required | Online Node Screening Fit | Primary Gap Addressed by ValiGuard-AI |
| --- | --- | --- | --- | --- |
| Chandola et al. [14] | General anomaly survey | Taxonomy (point, contextual, collective) | Conceptual foundation | Operationalizes all 3 types via $(u, f, \theta, \phi)$ features |
| Liu et al. [15] | Generic tabular vectors | Unsupervised; subsample tree partitions | High ($O(T \log \psi)$ per sample) | Lacks blockchain zero-value, hash-upsert & cold-start rules |
| Hariri et al. [16] | Generic tabular vectors | Hyperplane iForest extension | High (linear in trees) | Explains axis-parallel bias on stealth odd-hours slices |
| Breunig [17]; Schölkopf [18]; Pang [19] | Tabular / deep outlier detection | LOF density, OCSVM margin, neural AE | Benchmarked in Table II | LOF fails on bursts (`0%` recall); OCSVM incurs 4.8x more FPs |
| Axelsson [21]; Davis [20]; Saito [11] | Imbalanced evaluation theory | Base-rate PPV, PR vs. ROC, AUPRC | Evaluation framework | Motivates AUPRC & positive-subset alert-budget reporting |
| Weber et al. [6]; Lorenz et al. [13] | Bitcoin tx (Elliptic) | Supervised / label-scarce AML graph | Offline / batch forensics | Supervised UTXO labels unavailable on validator feeds |
| Chen [22]; Wu [7]; Li [23]; Hu [24] | Ethereum accounts | Graph walks, temporal GNN, Transformers | Delayed (needs multi-tx graph) | Scores addresses post-aggregation, not individual arriving txs |
| Daian et al. [5] | DEX / pending mempool | Mempool ordering & arbitrage observation | Real-time mempool context | Focuses on MEV ordering rather than custodian drain risk |
| Zamyatin [1]; Belchior [2]; Lee [25] | Interop & bridge SoKs | Trust models & hack taxonomies (Nomad/Ronin) | Architectural context | Establishes why single-chain payout screening matters |
| J. Zhang et al. [8] | Bridge execution trace | Symbolic protocol invariants (4 bridges) | Medium (needs decoded traces) | Misses behavioral anomalies outside encoded rule specs |
| Zhou [12]; M. Zhang [3] | DeFi & bridge threat SoKs | 181 DeFi attacks; 12 vectors / 10 classes | Post-mortem taxonomy | Leaves runtime scoring, E2E latency & alert volume unmeasured |
| Augusto et al. [4] | Paired cross-chain cctx | Datalog + paired source/dest decoders | Post-linkage corroboration | Cannot score unlinked payouts before counterparty arrival |
| Wu et al. [9]; Lin et al. [10] | Bridge execution graphs | Global/heterogeneous trace graphs + labels | Delayed (post-exec traces) | Needs multi-stage linked graphs absent at validator ingress |
| **ValiGuard-AI (Ours)** | **Single-ledger pending/confirmed tx** | **Label-free 6D per-asset causal state + rules** | **Online (`5.1 ms` score / `9.1 ms` E2E)** | **Benchmarks baselines, skew, ERC-20, budgets & Shapley** |

---

## III. ValiGuard-AI Architecture and Scoring Methodology

### A. System Architecture, Multi-Source Ingestion, and Controls

Figure 1 illustrates ValiGuard-AI's end-to-end runtime pipeline. Rather than relying solely on raw block RPC polling, the Python ingestion worker (`backend/ingestion/worker.py` and `backend/qie_node_manager.py`) aggregates live network state across four complementary feeds:
1. **EVM JSON-RPC & Tendermint RPC:** Polls pending/confirmed EVM transactions, block telemetry, and Tendermint consensus health;
2. **QIE Explorer REST v2 (`/transactions`, `/transactions?filter=pending`, `/token-transfers`):** Captures pending/confirmed native transactions plus decoded ERC-20 token movements, assigning deterministic secondary keys (`<tx_hash>#log<idx>` or `<tx_hash>#tt<n>`) so multi-transfer transaction hashes retain per-asset isolation while keeping the primary record keyed on `<tx_hash>`;
3. **Cosmos REST (`/cosmos/staking/v1beta1/validators`, `/ibc/core/channel/v1/channels`):** Synchronizes active/inactive validator sets, stake shares, and IBC channel states; and
4. **Lightweight Payload Decoders:** Inspects ERC-20 calldata (`_decode_erc20_calldata`) and Cosmos protobuf `Any`/Coin payloads (`_decode_proto_cosmos_any`) while safely leaving undecodable Tendermint mempool entries in nullable **raw-entry mode** (`sender=NULL`, `value=NULL`) so missing amounts are never silently coerced to `0.0`.

```mermaid
flowchart TB
    subgraph Feeds["Blockchain & Telemetry Feeds"]
        RPC["Tendermint & EVM JSON-RPC"]
        EXP["QIE Explorer REST v2\n(/transactions, pending, /token-transfers)"]
        COS["Cosmos REST\n(Validators & IBC Channels)"]
    end

    subgraph Ingestion["Ingestion & Normalization Worker"]
        DEC["ERC-20 Calldata & Protobuf Decoders\n(Nullable Raw-Entry Guard)"]
        HEALTH["Validator Sync & Node Health"]
    end

    subgraph ML["Per-Asset Behavioral Scoring Engine"]
        HIST["Asset-Partitioned FeatureExtractor\n(24h Causal Deques, H=1000/2000, Hash Upsert)"]
        DET["BaseAnomalyDetector Registry\n(IsolationForestDetector | GraphDetectorAdapter)"]
        POLICY["Production Policy Layer\n(Traffic Scaling, v<=0 Cap, Outlier >=80, Watchlist >=85)"]
    end

    subgraph StoreAPI["Persistence, Auth & Real-Time Delivery"]
        DB[("SQLAlchemy Store\nBridges, Txs, Detections, Alerts, Validators")]
        AUTH["EIP-191 Nonce + HS256 JWT + Operator Allowlist"]
        API["Flask REST API & Socket.IO\n(emitted_at_ms Telemetry)"]
        UI["Next.js Validator & Triage Console"]
    end

    RPC --> DEC
    EXP --> DEC
    RPC --> HEALTH
    COS --> HEALTH
    DEC --> HIST
    HIST --> DET
    DET --> POLICY
    POLICY -->|"Idempotent Upsert & Alert Lifecycle"| DB
    HEALTH --> DB
    AUTH --> API
    DB --> API
    HEALTH --> API
    API -->|"Authenticated Rooms & REST"| UI
```
*Fig. 1. ValiGuard-AI architecture at a QIE validator node, spanning multi-source RPC/Explorer/Cosmos ingestion, per-asset causal feature extraction, swappable detector inference, policy overrides, idempotent persistence, and EIP-191/JWT-protected dashboard delivery.*

**Persistence, Re-Scoring Idempotency & Access Control:** Transactional scoring (`score_and_persist_transaction` in `backend/core/scoring.py`) enforces one `AnomalyDetection` row and at most one `Alert` row per logical transaction hash. When a previously scored `PENDING` transaction transitions to `CONFIRMED`, its scores and severity (`low: 0`, `medium: 40`, `high: 60`, `critical: 80`) update idempotently while preserving `initial_reason` and `alert_trigger_reason` inside `features_used` JSON metadata. If re-scoring drops an unresolved alert below `40`, the alert auto-resolves while retaining its last alerting severity; if the ML detector is unavailable (`model_unavailable`), records persist with `anomaly_score=NULL` for recovery via `rescore_unscored_transactions`. Operational endpoints (bulk alert resolution, scoring mutations, private Socket.IO rooms) enforce **EIP-191 `personal_sign` nonce challenge–response verification** issuing 24-hour HS256 JWTs gated by an operator wallet allowlist (`VALIGUARD_OPERATOR_WALLETS`).

### B. Causal Per-Asset Feature Construction

To handle heterogeneous tokens and rapid zero-value contract traffic without future-data leakage, `FeatureExtractor` (`backend/ml/feature_extraction.py`) maintains isolated rolling FIFO buffers of size $H$ per asset key (`native:QIE` or lowercased `asset_address`), deduplicating updates by `tx_hash`. When evaluating a transaction $tx = (h_{\mathrm{tx}}, v, s, t)$:

1. **Positive-Only Value Normalization ($u$):** All queries filter strictly by causality ($t_i \le t$ and $h_i \neq h_{\mathrm{tx}}$). Missing (`None`) or non-positive ($v \le 0$) amounts map to $u = 0$. Positive amounts ($v > 0$) bypass zero-value history using a dedicated `_positive_value_history` deque so routine 0-QIE calls never collapse the monetary scale:
   $$u = \begin{cases} 0, & v \text{ is } \mathrm{None} \text{ or } v \le 0, \\ \min\left(\dfrac{\ln(1 + v)}{20}, 1\right), & |\mathcal{V}^+_{\le t}| < 10 \text{ (cold start)}, \\ \min\left(\dfrac{v}{q_{95}(\mathcal{V}^+_{\le t})}, 2\right), & |\mathcal{V}^+_{\le t}| \ge 10 \text{ and } q_{95} > 0. \end{cases}$$

2. **Piecewise Sender Self-Baseline Frequency Deviation ($f$):** Let $\mathcal{W}_{\le t}$ denote entries from known senders within $[t - 24\,\mathrm{h}, t]$ excluding $h_{\mathrm{tx}}$, and $n_5(s, t) = 1 + |\{i \in \mathcal{W}_{\le t} : s_i = s,\, t_i \ge t - 5\,\mathrm{min}\}|$. Let $n_{\mathrm{prior}}(s, t)$ count earlier entries by $s$ strictly before $t - 5\,\mathrm{min}$, spanning $\Delta m = (t - 5\,\mathrm{min} - \min_{j \in \mathcal{W}_{\le t}} t_j)$ minutes. To avoid penalizing naturally active batch contracts, $f$ normalizes against the sender's **own** prior cadence while explicitly encoding cold-start / missing-sender branches:
   $$f = \begin{cases} 0, & s \in \{\mathrm{None}, \texttt{"unknown"}\} \text{ or } |\mathcal{H}| < 5 \text{ or } |\mathcal{W}_{\le t}| = 0, \\ -1, & s \text{ unseen in } \mathcal{W}_{\le t}, \\ \operatorname{clip}\left(\dfrac{n_5(s, t)}{e(s, t)} - 1,\; -1,\; 10\right), & \text{otherwise}, \end{cases}$$
   where expected 5-minute activity is $e(s,t) = \max\left(\dfrac{n_{\mathrm{prior}}(s,t)}{\Delta m / 5},\, 1\right)$ when $n_{\mathrm{prior}} > 0 \land \Delta m \ge 5$, and $1.0$ otherwise.

3. **Cyclical Calendar Encoding:** Using fractional UTC hour $h = \mathrm{hour}(t) + \mathrm{minute}(t)/60$ (minute resolution) and weekday $d \in \{0,\dots,6\}$ (Monday = 0), temporal wrap-around continuity is preserved via $\theta = 2\pi h/24$ and $\phi = 2\pi d/7$:
   $$\mathbf{x} = \big(u,\; f,\; \sin\theta,\; \cos\theta,\; \sin\phi,\; \cos\phi\big) \in \mathbb{R}^6.$$

> **Code–Artifact Parameter Audit:** In the December 2, 2026 codebase, [train_model.py](../../backend/ml/train_model.py#L600) initializes `FeatureExtractor(history_size=2000)` whereas [feature_extraction.py](../../backend/ml/feature_extraction.py#L47) and runtime [anomaly_model.py](../../backend/ml/anomaly_model.py#L95) default to `history_size=1000`. Additionally, `save_training_dataset_csv` rounds exported `value` to 2 decimals (`round(tx.value, 2)`), collapsing 36 genuine holdout micro-transfers ($0 < v < 0.005$ QIE) to `0.00`. Throughout Section V, we report exact results for **both** `history_size=2000` (frozen artifact) and `1000` (runtime default) using unrounded database values.

### C. Pluggable Inference, Post-Model Policy Rules, and Algorithm

Detector inference is decoupled behind `BaseAnomalyDetector` (`backend/ml/base_detector.py`), allowing configuration-level switching (`VALIGUARD_ML_DETECTOR`) between `IsolationForestDetector` and future `GraphDetectorAdapter` GNN backends. Following Liu et al. [15] (executed via `scikit-learn` [26]), the Isolation Forest computes an expected isolation depth $\mathbb{E}[h(\mathbf{x})]$ across $T$ trees grown on $\psi$-sized subsamples using axis-aligned splits [16], mapping normalized path depth relative to average BST path length $c(\psi)$ via scikit-learn's offset-shifted decision score $d(\mathbf{x}) \in \mathbb{R}$ (with $d(\mathbf{x}) < 0$ flagging statistical outliers).

In production, `AnomalyModel.score()` (`backend/ml/anomaly_model.py`) applies calibrated post-processing rules rather than surfacing raw binary labels alone:
- **Risk Mapping & Dynamic Traffic Sensitivity:** $d(\mathbf{x}) \ge 0$ maps linearly onto `[0, 35]` (`Low`), while $d(\mathbf{x}) < 0$ maps onto `[40, 100]` (`Medium`–`Critical`), modulated by bounded network-rate sensitivity $\sigma \in [0.90, 1.15]$ (with an upper guard capping unflagged ML inliers at `39` so traffic bursts never fabricate false `Medium` alerts).
- **Zero-Value Contract Suppression:** When `value` is explicitly observed (`not None`) and $v \le 0.0$ (and non-watchlisted), risk is capped at `<= 25` (`Low`, `prediction="normal"`), suppressing repetitive 0-QIE system calls while preserving `value=None` raw entries for full ML scoring.
- **Deterministic Safeguards & Explanations:** Extreme single-transfer magnitude checks (`v >= 100` with $u \ge 2.0$ or $v \ge 10 \cdot \max(\mathcal{V}^+_{\le t})$ when $|\mathcal{V}^+| \ge 5$) floor risk at `80` (`Critical`), and `WalletWatchlist` sender/receiver hits floor risk at `85` (`Critical`, confidence `>= 90`). `_generate_reason` synthesizes up to three audit clauses using spike ratios, `math.atan2(sin\theta, cos\theta)` hour recovery, and `f` thresholds.

```text
Algorithm 1: ValiGuard-AI Causal Transaction Screening & Lifecycle Update
Input: tx = (hash, value, sender, receiver, ts, asset_key), AnomalyModel M, DB session S
1.  W <- M.watchlist.match(sender, receiver)
2.  E <- M.asset_extractors.get_or_create(asset_key)
3.  V_prior <- E.get_prior_values(hash, as_of=ts, positive_only=True)
4.  rho <- E.compute_traffic_rate_ratio(ts); sigma <- clamp_sensitivity(rho) in [0.90, 1.15]
5.  x <- E.extract_features(tx)          // O(H) causal filter + in-place hash upsert
6.  (pred, d) <- M.detector.predict_raw(x) // O(T log psi) single decision_function call
7.  r <- round(map_score_0_100(d) * sigma)
8.  if pred == 1: r <- min(r, 39)
9.  if (value is not None) and (value <= 0) and (W is None):
10.     r <- min(r, 25); pred <- 1       // explicit 0-value contract suppression
11. else if is_value_outlier(value, x[0], V_prior):
12.     r <- max(r, 80)                  // Critical volume safeguard
13. if W is not None: r <- max(r, 85)    // Watchlist Critical override
14. tier <- severity_from_score(r)       // 0/40/60/80 boundaries
15. persist_idempotent(S, tx, x, r, tier, reason(x, W, d))
```

**Complexity:** Each asset maintains bounded deques of length $H$ (`1000` or `2000`), yielding **$O(H)$ memory** and **$O(H \log H)$ worst-case / $O(H)$ scan** per extraction (dominated by causal filtering and positive-percentile lookup), plus **$O(T \log \psi)$ inference** (`200 * 9 = 1,800` node comparisons).

---

## IV. Experimental Setup and Evaluation Protocol

### A. Datasets and Provenance Audit

```mermaid
flowchart LR
    DB["qie_training.db\n30,000 Explorer v2 Native QIE\n(Nov 14-30, 2026)"]
    DB --> TR["Chronological Train (80%)\n24,000 Txs\n(97.20% zero-value)"]
    DB --> HO["Chronological Holdout (20%)\n6,000 Presumed-Normal Txs\n(5,626 zero | 374 >0)"]

    TR --> TUNE["Internal Grid Split\n19,200 Fit + 4,800 Val\n+ 1,200 Val Anom (seed 456)"]
    TUNE --> FIT["Frozen Dec 2 Forest\n200 trees, psi=512, c=0.005"]

    HO --> CAL["10-Seed Calibrated &\nStealth Stress Suites\n(1,500 pos each)"]
    FIT --> BENCH["Branch 1: QIE Same-Dataset\nBaselines, Ablations & Shapley"]
    CAL --> BENCH

    ARC["qie.jsonl Archive\n57,221 Real QIE + 1,779 ERC-20\n(Oct 14 - Nov 10, 2026)"] -->|"Zero-Shot Chronological"| REPLAY
    XCH["XChainWatcher Cross-Chain\nNomad (4,649; 167 inc)\nRonin (22,832; 2 inc)"] -->|"Per-Asset Zero-Shot"| REPLAY["Branch 2: Alert Budgets,\nERC-20 & Error Profiles"]
    FIT --> REPLAY
```
*Fig. 2. Chronological training, validation, same-dataset baseline comparison, stealth stress testing, real multi-asset ERC-20 replay, and zero-shot cross-chain incident evaluation pipeline.*

We evaluate across four verified local data sources without modifying training splits or model weights:
1. **QIE Mainnet Native Cohort (`qie_history/qie_training.db`):** 30,000 unflagged native `QIE` transactions (`29,851` `CONFIRMED`, `149` `FAILED`) collected via QIE Explorer REST v2 spanning `2026-11-14 13:27:57` to `2026-11-30 16:46:01` UTC, deterministically ordered by `(timestamp, id)`. The first 24,000 form the training window (`23,327` zeros = `97.20%`; `673` positive transfers with median `0.4001` QIE, $q_{95}=564.0$ QIE). The final 6,000 form the holdout (`2026-11-27 15:57:01` to `2026-11-30 16:46:01` UTC), comprising `5,626` true zeros (`93.77%`), `36` positive micro-transfers `< 0.005` QIE, and `338` transfers `>= 0.005` QIE (`374` total positives = `6.23%`, median `2.0`, $q_{95}=666.0$, max `10,010.0`). Unflagged local rows are denoted **presumed normal** rather than confirmed benign.
2. **Archived QIE Multi-Asset + ERC-20 Feed (`exports/real-model-iteration/qie.jsonl`):** 57,221 real mainnet records (`2026-10-14T00:00:05Z` to `2026-11-10T23:59:57Z`) containing `46,949` zero-value native calls, `8,493` positive-value native transfers, and `1,779` decoded ERC-20 token transfers (`WQIE`, `BROQ`, `QUSDC`, `wUSDC.eth`, `wUSDT.eth`, `WUSDC`, `QIEDEX-LP`, `WETH`, `WBNB`, `QIEdex`). This cohort directly tests alert behavior across multi-asset tokens.
3. **Cross-Chain Incident Replays (`exports/real-model-iteration/nomad.jsonl`, `ronin.jsonl`):** Derived from XChainWatcher [4] (commit `4cc1ff17...`): Nomad holds `4,649` unique payout hashes (`167` incident-labeled across `12` asset contracts); Ronin holds `22,832` unique payout hashes (`2` incident-labeled). Each bridge asset maintains an independent zero-shot `FeatureExtractor` initialized from scratch without retraining. *(Legacy November 4–10 policy aggregates in `results.json` belong to deprecated checkpoints `502c7d15...`/`d5bd25a5...` and are intentionally excluded.)*

### B. Tuning, Same-Dataset Baselines, and Hard Stress Protocols

Within the 24,000-row training split, a 60-configuration grid (`contamination` $\in \{0.005, 0.01, 0.015, 0.02, 0.03\}$, $T \in \{150, 200\}$, $\psi \in \{256, 512, \text{auto}\}$, `max_features` $\in \{0.8, 1.0\}$) tuned on `19,200` fit + `4,800` validation + `1,200` seed-`456` anomalies selected `T=200, psi=512, contamination=0.005, max_features=1.0, random_state=42`, refitted across all `24,000` training rows (`isolation_forest_20261202_124314.joblib`, SHA-256 `d7a61cfd27...`).

To establish **RQ1** rigorously on the *exact same* 24,000-train / 6,000+1,500 test vectors (at both `hsz=2000` and `hsz=1000`, using `scikit-learn 1.3.2` [26]), we benchmark **ValiGuard-AI IF** against seven same-corpus baselines:
1. **Any Positive Heuristic (`v > 0`):** Flags any positive QIE amount;
2. **Percentile/Burst Rule (`u >= 1.5 or f >= 2.0`):** Deterministic threshold heuristic mirroring audit-clause cutoffs;
3. **Statistical Z-Score (`max_i |z_i| >= 3.0`):** Train-split standardization threshold;
4. **One-Class SVM (`RBF, nu=0.005`):** Margin-based novelty boundary [18] on standardized features;
5. **Local Outlier Factor (`LOF, k=20, novelty=True, c=0.005`):** Local density baseline [17] on standardized features;
6. **PCA Reconstruction (`k=3`, 99.5th train residual cutoff):** Linear subspace reconstruction error; and
7. **MLP Autoencoder (`6-16-3-16-6`, 99.5th train residual cutoff):** Nonlinear neural reconstruction baseline [19].

To prevent circular validation on easily separated extreme transfers (where `1,062/1,500` standard generator anomalies saturate $u \ge 2.0$ and minimum value is `333.5` QIE), **RQ2** adds: (i) a **Positive-Value-Only** holdout filter removing all `5,626` trivial zeros, and (ii) a **10-Seed Hard Stealth Suite (`seeds 101–110`)** allocating 25% probability each to moderate daytime transfers (`0.4q–1.2q`, known senders), low-value off-hours sweeps (`1–50` QIE, UTC `{0–4, 23}`), low-value 8-tx bursts (`1–50` QIE @ 15s), and unseen-sender daytime probes (`25–150` QIE).

### C. Metrics, Exact 6D Shapley Audit, and Hardware Testbed

Following [11], [20], we report confusion counts, Precision, Recall, F1, FPR, **Alerts per 1,000 presumed-normal transfers**, **AUROC**, and **AUPRC** (`average_precision_score` on continuous `-decision_function(x)`). For `d=6` explainability validation grounded in interventional tree-Shapley theory [27], we compute exact interventional Shapley attributions across all $2^6 = 64$ feature subsets relative to a 100-sample holdout background (`exact_shapley_6d`). All latency and memory microbenchmarks executed on `Windows 11` (`10.0.26300`), `Python 3.12.7`, `scikit-learn 1.3.2` [26], `Intel64 Family 6 Model 126 Stepping 5` (8 logical cores), and `15.77 GiB` RAM, committing full `score_and_persist_transaction` + JSON payload serialization over `N=500` real chronological holdout events into an isolated SQLite WAL database.

---

## V. Results, Ablations, and Error Analysis

### A. Same-Dataset Baseline Comparison (RQ1)

Table II presents the head-to-head comparison across all eight detectors on the exact 6,000-normal + 1,500-anomaly QIE holdout. Unlike cross-paper tables comparing disparate chains, every row here operates on identical vectors.

**Table II. Same-Dataset Baseline Comparison on QIE Chronological Holdout (`N = 7,500`: `6,000` Presumed Normal + `1,500` Calibrated Anomalies)**

| Method (`history_size = 2000` unless noted) | TP | FP | FN | Precision (%) | Recall (%) | F1 (%) | FPR (%) | Alerts / 1k Normals | AUROC | AUPRC | 1-Call Probe (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ValiGuard-AI IF (Frozen Dec 2, `hsz=2000`)** | 1,500 | **71** | 0 | **95.48** | **100.00** | **97.69** | **1.18** | **11.83** | **0.9989** | **0.9937** | 3.344 |
| ValiGuard-AI IF (Frozen Dec 2 @ `hsz=1000`) | 1,500 | 73 | 0 | 95.36 | 100.00 | 97.62 | 1.22 | 12.17 | 0.9987 | 0.9927 | — |
| **ValiGuard-AI IF (Retrained @ `hsz=1000`)** | 1,500 | **58** | 0 | **96.28** | **100.00** | **98.10** | **0.97** | **9.67** | **0.9989** | **0.9939** | 2.990 |
| PCA Reconstruction (`k=3`, $p_{99.5}$ thr) | 1,500 | 106 | 0 | 93.40 | 100.00 | 96.59 | 1.77 | 17.67 | 0.9989 | 0.9930 | 0.075 |
| Statistical Z-Score ($\max \lvert z_i \rvert \ge 3.0$) | 1,500 | 252 | 0 | 85.62 | 100.00 | 92.25 | 4.20 | 42.00 | 0.9988 | 0.9914 | 0.004 |
| One-Class SVM (RBF, $\nu=0.005$) | 1,500 | 344 | 0 | 81.34 | 100.00 | 89.71 | 5.73 | 57.33 | 0.9981 | 0.9891 | 0.174 |
| Heuristic: Any Positive Amount ($v > 0$) | 1,500 | 374 | 0 | 80.04 | 100.00 | 88.92 | 6.23 | 62.33 | 0.9989 | 0.9922 | 0.001 |
| Rule: Percentile/Burst ($u \ge 1.5 \lor f \ge 2.0$) | 1,442 | 1,169 | 58 | 55.23 | 96.13 | 70.15 | 19.48 | 194.83 | 0.9828 | 0.8926 | 0.001 |
| MLP Autoencoder (`6-16-3-16-6`, $p_{99.5}$ thr) | 813 | 161 | 687 | 83.47 | 54.20 | 65.72 | 2.68 | 26.83 | 0.9722 | 0.8222 | 0.091 |
| Local Outlier Factor (`k=20`, $c=0.005$) | 0 | 217 | 1,500 | 0.00 | 0.00 | 0.00 | 3.62 | 36.17 | 0.8392 | 0.3916 | 0.358 |

*Note:* At `hsz=1000`, `MLP Autoencoder` (`p99.5` thr) reaches `92.70%` precision / `92.27%` recall (`0.9561` AUPRC, `109` FPs) while `PCA Reconstruction` records `109` FPs (`0.9931` AUPRC) and `One-Class SVM` records `348` FPs (`0.9883` AUPRC).

**Key Findings:** ValiGuard-AI achieves the **highest precision, highest F1, highest AUPRC, and lowest false-alarm load** across every competing method at both window sizes. Compared against baselines achieving 100% recall on this calibrated set, the frozen `hsz=2000` forest reduces false positives by **81.0%** vs. the `v > 0` heuristic (`374 -> 71`), **79.4%** vs. One-Class SVM (`344 -> 71`) [18], **71.8%** vs. statistical Z-score (`252 -> 71`), and **33.0%** vs. PCA reconstruction (`106 -> 71`). Notably, Local Outlier Factor [17] fails completely (`0.00%` recall, `0.3916` AUPRC): because repeated bursts and high-magnitude synthetic anomalies form locally dense clusters of size $\ge 8$ in standardized feature space, local $k$-NN density mistakes clustered attacks for normal neighborhoods, whereas global axis-aligned isolation still partitions them near the root [15]. Unifying training and runtime window size at `hsz=1000` (`Retrained @ hsz=1000`) further cuts holdout false positives to `58` (`9.67` alerts per 1,000; `96.28%` precision).

### B. Zero-Value Skewness, Stealth Stress Tests, and Multi-Asset ERC-20 Replay (RQ2)

While Table II demonstrates strong separation against calibrated spikes, evaluating only on raw zero-heavy QIE mixtures conceals operational realities. Using unrounded database amounts, `374` of the `6,000` holdout transactions carried positive QIE values (`36` micro-transfers `< 0.005` QIE had `0` flags, and `338` transfers `>= 0.005` QIE had `62` flags). When restricting the negative set strictly to these `374` positive-value transfers, holdout FPR increases from `1.18%` to **`16.58%`** (`62/374`, or `165.78` alerts per 1,000 positive transfers, AUROC `0.9819`, AUPRC `0.9937`).

Table III quantifies stability across 10 random seeds (`101–110`) comparing the standard calibrated generator against the **Hard Stealth Stress Suite**.

**Table III. 10-Seed Stability, Scenario Breakdown, and Stealth Stress Sensitivity (Frozen Dec 2 IF, `hsz = 2000`)**

| Evaluation Suite / Scenario | Precision (%) | Recall (%) | F1 (%) | FPR (%) | AUROC | AUPRC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calibrated Suite (10 seeds, mean $\pm$ SD) | `95.48 ± 0.00` | `100.00 ± 0.00` | `97.69 ± 0.00` | `1.18 ± 0.00` | `0.9989 ± 0.0000` | `0.9937 ± 0.0001` |
| — Calibrated: `value_spike` (`n=1,713`) | — | `100.00` | — | — | — | — |
| — Calibrated: `odd_hours` (`n=1,671`) | — | `100.00` | — | — | — | — |
| — Calibrated: `freq_burst` (`n=11,616`) | — | `100.00` | — | — | — | — |
| **Hard Stealth Suite (10 seeds, mean $\pm$ SD)** | `90.21 ± 0.29` | `43.66 ± 1.40` | `58.83 ± 1.34` | `1.18 ± 0.00` | `0.9791 ± 0.0003` | `0.8426 ± 0.0019` |
| — Stealth: `moderate_val` (`0.4q–1.2q`, `n=1,417`) | — | `99.86` | — | — | — | — |
| — Stealth: `freq_burst` (`1–50` QIE, `n=10,952`) | — | `43.85` | — | — | — | — |
| — Stealth: `unseen_probe` (`25–150` QIE, `n=1,288`) | — | `25.54` | — | — | — | — |
| — Stealth: `odd_hours_low` (`1–50` QIE, `n=1,343`) | — | **`0.22`** | — | — | — | — |
| Positive-Value Normals Only + Stealth (Seed 123) | `90.94` | `41.47` | `56.96` | `16.58` | `0.7641` | `0.8649` |

Under stealth attacks engineered below extreme $u \ge 2.0$ caps, overall recall falls to `43.66%` (`0.8426` AUPRC): moderate daytime value deviations remain nearly fully caught (`99.86%`), low-value bursts retain `43.85%` recall, unseen daytime probes drop to `25.54%`, and low-value odd-hour transfers (`1–50` QIE) go almost completely undetected (`0.22%`, `3/1,343`). This identifies an explicit quantitative boundary aligned with [16]: an axis-parallel forest fitted to `97.20%` zero-value traffic allocates split budget mainly along value coordinates, leaving diagonal or small-amount off-hours anomalies near normal density.

**Real Multi-Asset Archive (`qie.jsonl`, 57,221 Real QIE Transactions):** Table IV reports zero-shot alert rates using the full production `AnomalyModel.score()` (`hsz=1000`) across an earlier 28-day QIE archive containing decoded ERC-20 token transfers.

**Table IV. Production Alert Rates on Archived Real QIE & ERC-20 Traffic (`qie.jsonl`, `N = 57,221`, Oct 14 – Nov 10, 2026)**

| Traffic Segment | Count | Raw IF Flagged (`d < 0`) | Prod `Medium+` (`>= 40`) | Prod `High+` (`>= 60`) | Prod `Critical` (`>= 80`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native QIE Zero-Value (`v = 0`) | 46,949 | 0 (`0.00%`) | 0 (`0.00%`) | 0 (`0.00%`) | 0 (`0.00%`) |
| Native QIE Positive (`v > 0`) | 8,493 | 5,463 (`64.32%`) | 5,450 (`64.17%`) | 4,736 (`55.76%`) | 192 (`2.26%`) |
| **Decoded ERC-20 Token Transfers** | **1,779** | **914 (`51.38%`)** | **914 (`51.38%`)** | **151 (`8.49%`)** | **68 (`3.82%`)** |

Because nearly 15% of transactions in `qie.jsonl` are positive-value native transfers (higher transfer density than Nov 14–30 `qie_training.db`) and ERC-20 tokens initialize fresh per-contract extractors (`WQIE`, `BROQ`, `QUSDC`, `wUSDC.eth`, `wUSDT.eth`), `Medium+` flags `51.38%` of ERC-20 transfers (`914/1,779`), whereas `High+` compresses token triage volume to `8.49%` (`151`) and `Critical` compresses native/token extremes to `2.26%` / `3.82%`.

### C. Feature, Production Policy, `history_size`, and Exact Shapley Ablations (RQ2)

**Table V. Feature Leave-One-Out and Group Ablation (`T=200, psi=512, c=0.005`, Seed 42 on `hsz=2000` QIE & `hsz=1000` Nomad)**

| Feature Subset | QIE Cal. F1 | QIE Cal. FPR (%) | QIE Cal. AUPRC | Stealth Recall (%) | Stealth F1 (%) | Stealth AUPRC | Nomad Caught (`/167`) | Nomad BG Flagged (`/4,482`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Full 6D (ValiGuard)** | 0.9769 | 1.18 | 0.9937 | 41.47 | 56.73 | 0.8388 | 146 | 968 |
| No Value (5D: Freq + Time) | 0.0000 | 1.25 | 0.4161 | 0.00 | 0.00 | 0.3866 | 11 | 4 |
| No Frequency (5D: Val + Time) | 0.9843 | 0.80 | 0.9952 | 25.00 | 39.00 | 0.8865 | 148 | 997 |
| No Hour (4D: Val + Freq + Day) | 0.9801 | 1.02 | 0.9872 | **48.47** | **63.55** | 0.8546 | 146 | 982 |
| No Weekday (4D: Val + Freq + Hr) | 0.9820 | 0.92 | 0.9949 | 33.67 | 49.03 | 0.8478 | 144 | 861 |
| No Temporal (2D: Val + Freq) | 0.9830 | 0.87 | 0.9937 | 21.73 | 34.72 | 0.8643 | 146 | 926 |
| Value Only (1D) | **0.9855** | **0.73** | 0.9913 | **13.00** | **22.43** | **0.8901** | 147 | 943 |
| Frequency Only (1D) | 0.0000 | 0.00 | 0.4509 | 0.00 | 0.00 | 0.4261 | 0 | 0 |

Table V resolves why a 1D amount detector cannot substitute for the full behavioral vector: although `Value Only (1D)` reaches `0.9855` F1 on extreme calibrated spikes, its stealth recall collapses from **`41.47%` to `13.00%`** (`56.73%` to `22.43%` F1). Dropping frequency (`No Frequency 5D`) nearly halves stealth recall (`41.47% -> 25.00%`), whereas dropping Hour (`No Hour 4D`) slightly *improves* stealth recall (`48.47%`) by concentrating tree splits onto value, burst rate, and weekday. Conversely, removing Value (`No Value 5D`) collapses Nomad recall from `146` to `11/167`.

**Production Rule Layer & `history_size` Sensitivity (Table VI):** Enabling `AnomalyModel.score()` at production `hsz=1000` (`tx_val <= 0` suppression + `is_value_outlier` + `traffic_sensitivity`) completely eliminates all **`9 -> 0`** zero-value false positives on QIE Holdout (`FP: 73 -> 64`, Precision `95.36% -> 95.91%`, F1 `97.62% -> 97.91%`, Alerts/1k `12.17 -> 10.67`), while preserving `100.00%` calibrated recall and virtually identical stealth recall (`41.33%` vs. `41.47%`). Table VI confirms that smaller `history_size=500` noticeably degrades Nomad exploit recall (`146 -> 130`) and inflates background noise (`968 -> 1,153`), whereas `1000` and `2000` achieve identical `146/167` Nomad recall.

**Table VI. Sensitivity to Rolling History Buffer Capacity (`H`)**

| `history_size` (`H`) | Frozen QIE FP | Frozen QIE Prec. | Frozen QIE AUPRC | Retrained QIE FP | Retrained QIE Prec. | Frozen Nomad Caught (`/167`) | Frozen Nomad BG (`/4,482`) | Frozen Ronin BG (`/22,830`) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 500 | 80 | 0.9494 | 0.9896 | 86 | 0.9458 | 130 | 1,153 | 3,990 |
| 1000 | 73 | 0.9536 | 0.9927 | **58** | **0.9628** | **146** | 968 | 3,721 |
| 2000 | 71 | 0.9548 | 0.9937 | 71 | 0.9548 | **146** | **948** | **3,631** |

**Exact $2^6$-Subset Interventional Shapley Attribution Audit:** Across all `71` QIE holdout false positives, exact Shapley attribution [27] confirms `value_normalized` ($\bar{\phi}_u = +0.1279$, primary driver on `49/71` cases) and `frequency_deviation` ($\bar{\phi}_f = +0.0426$, primary driver on `22/71`) dominate anomaly scores, with minor temporal offsets (`+0.0008`, `+0.0026`, `-0.0004`, `+0.0021`). On the `146` flagged Nomad incidents, `value_normalized` is the #1 Shapley driver in **`146/146` (`100%`)** detections ($\bar{\phi}_u = +0.1843$, $\bar{\phi}_f = +0.0150$). Auditing `_generate_reason` against the top Shapley group on the `62` positive-value QIE FPs yields **`43/62` (`69.35%`)** explicit lexical agreement; the remaining `19/62` cases arise from subtle multivariate combinations (`f` in `(-1, 0.5]` or boundary values) defaulting to the generic `"Multivariate Isolation Forest outlier"` fallback—motivating lightweight path-based or Shapley clause ranking [27] in future releases.

### D. Cross-Bridge Alert-Budget Curves and Failure Analysis (RQ3)

Because Nomad (`4,649` payouts) and Ronin (`22,832` payouts) lack verified negative adjudication on non-incident hashes, single-threshold flagging (`21.60%` / `16.30%` background warnings) obscures precision vs. reviewer capacity. Table VII traces recall across fixed daily triage budgets (`Top-k%` risk quantiles) and ValiGuard-AI's canonical production tiers.

**Table VII. Alert-Budget Operating Points and Severity Tiers on Zero-Shot Cross-Chain Payout Replays (`hsz = 1000`)**

| Operating Point / Budget | Nomad Flagged | Nomad Incident Recall (`/167`) | Nomad BG Rate (`/4,482`) | Ronin Flagged | Ronin Incident Recall (`/2`) | Ronin BG Rate (`/22,830`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Prod Critical` (`>= 80`) | 121 | 57 (`34.13%`) | 64 (`1.43%`) | 525 | **2 (`100.00%`)** | 523 (`2.29%`) |
| `Prod High+` (`>= 60`) | 142 | **75 (`44.91%`)** | **67 (`1.49%`)** | 537 | **2 (`100.00%`)** | **535 (`2.34%`)** |
| `Prod Medium+` / `Raw IF` | 1,114 | **146 (`87.43%`)** | 968 (`21.60%`) | 3,723 | **2 (`100.00%`)** | 3,721 (`16.30%`) |
| Top 1% Anomaly Score | 47 | 17 (`10.18%`) | 30 (`0.67%`) | 229 | 0 (`0.00%`) | 229 (`1.00%`) |
| Top 2% Anomaly Score | 93 | 33 (`19.76%`) | 60 (`1.34%`) | 457 | 2 (`100.00%`) | 455 (`1.99%`) |
| Top 5% Anomaly Score | 235 | 71 (`42.51%`) | 164 (`3.66%`) | 1,142 | 2 (`100.00%`) | 1,140 (`4.99%`) |
| Top 10% Anomaly Score | 465 | 115 (`68.86%`) | 350 (`7.81%`) | 2,284 | 2 (`100.00%`) | 2,282 (`10.00%`) |
| Top 15% Anomaly Score | 698 | 138 (`82.63%`) | 560 (`12.49%`) | 3,425 | 2 (`100.00%`) | 3,423 (`14.99%`) |
| Top 20% Anomaly Score | 930 | 145 (`86.83%`) | 785 (`17.51%`) | 4,567 | 2 (`100.00%`) | 4,565 (`20.00%`) |

*(Lower-bound weak-negative proxy metrics treating unlabeled rows as negative: Nomad AUROC `0.8713`, AUPRC `0.3184`; Ronin AUROC `0.9829`, AUPRC `0.0038`, reflecting only 2 positives among 22,832 payouts.)* Moving from `Medium+` (`>= 40`) to `High+` (`>= 60`) cuts Nomad background triage volume by **93.1%** (`968 -> 67`) while retaining `75/167` (`44.91%`) incident payouts, and cuts Ronin background alerts by **85.6%** (`3,721 -> 535`) while retaining `2/2` (`100%`) incident payouts (`Top 2%` captures both Ronin payouts cleanly).

**Root-Cause Profile of the 21 Missed Nomad Payouts & 71 QIE Holdout FPs:**
- **Missed Nomad Incident Hashes (`n=21/167`):** Compared against the `146` caught payouts (median `202,440.73` token units, median $u=1.00$, range `[0.0982, 2.00]`, `0` cold-start assets, mostly `USDC`=`107`, `WETH`=`18`, `WBTC`=`8`), the `21` missed hashes concentrate in `WBTC` (`10`), `WETH` (`3`), `DAI` (`2`), `FRAX` (`2`), `USDC` (`1`), `USDT` (`1`), `HBOT` (`1`), and `CARDS` (`1`). Every missed payout had normalized value **`u <= 0.2308`** (median `0.0300`, min `0.0000` due to dust test withdrawals as small as `1e-16` WETH and `2e-08` DAI), **`12/21` (`57.1%`)** originated from unseen one-off beneficiaries (`f = -1.0`), and **`2/21`** (`HBOT`, `CARDS`) struck cold-start asset buffers ($|\mathcal{V}^+| < 10$). Because `WBTC` carries large USD value per small raw token count and USD pricing is absent from the single-chain extractor, modest WBTC withdrawals (`median 3.0`) stay inside the dense low-$u$ region.
- **QIE Holdout False Positives (`n=71/6,000`):** All **`9`** zero-value raw-IF FPs stemmed from **one single 83-second contract burst** (`0x37C08961...` on Saturday `2026-11-28` `01:23:22`–`01:24:45` UTC hitting `f = 10.0`), which the production `tx_val <= 0` rule cleanly suppresses (`9 -> 0`). Of the `62` positive-value FPs, `8` exceeded $u \ge 2.0$ and `29` exceeded $f > 2.0$.

### E. End-to-End Runtime, Memory, and Throughput Telemetry (RQ4)

Table VIII summarizes measured single-process performance across `N=500` sequential real chronological QIE holdout transactions inside an isolated SQLite WAL database (`hsz=1000`).

**Table VIII. Measured Per-Transaction Latency, Sustained Throughput, and Memory Footprint (`N = 500` Real QIE Transactions)**

| Pipeline Stage | Mean (ms) | Median p50 (ms) | p95 (ms) | p99 (ms) | Sustained TPS | Memory / Notes |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `FeatureExtractor.extract_features` only | 0.628 | 0.509 | 1.132 | 2.022 | 1,592.4 | Pure causal deque filter + quantile |
| Raw `IsolationForest.decision_function` (1-call) | 2.990 | — | — | — | — | `hsz=1000` 100-vec probe (`3.344 ms` at `hsz=2000`) |
| `AnomalyModel.score()` (Full ML + Policy + Reason) | 5.127 | 4.468 | 8.067 | 10.532 | 195.1 | Lock + history + 1 IF call + rules |
| **Full Service (`score_and_persist` + DB + JSON)** | **9.060** | **8.543** | **14.472** | **23.032** | **110.3** | **RSS `515.6 -> 516.3 MiB` (`+0.7 MiB`)** |

Because production `IsolationForestDetector.predict_raw()` invokes `decision_function` once (`2.99–3.34 ms`) rather than calling `predict()` and `decision_function()` separately (`13.165 ms` in `train_model.py`), full ML scoring + policy evaluation averages `5.127 ms` (`8.067 ms` p95), and full SQLite commit + Socket.IO event serialization averages `9.060 ms` (`14.472 ms` p95, `110.3` sustained wall TPS), well inside the `100 ms` service inference budget. *(Note: Network RPC round-trip latency and browser WebSocket render time depend on external QIE node/ISP links and require live instrumented testnet deployment.)*

---

## VI. Operational Trade-Offs, Threats to Validity, and Limitations

### A. Base-Rate PPV Constraints and Tiered Routing

By Bayes' theorem, when true exploit prevalence is low ($\pi = 0.001$) and detector rates remain fixed at $R=1.0$ and $\mathrm{FPR} = 71/6000 \approx 1.18\%$, positive predictive value falls to $P_\pi = R\pi / [R\pi + \mathrm{FPR}(1-\pi)] \approx \mathbf{7.80\%}$—an empirical manifestation of Axelsson's base-rate fallacy [21] and Saito & Rehmsmeier's imbalanced-PR guidance [11]. When zero-value contract traffic is excluded—elevating positive-transfer FPR to `16.58%`—`Medium+` (`>= 40`) triage alone can overwhelm human analysts on high-transfer periods (`51.38%` flags on `erc20_token` in `qie.jsonl`). Production deployments should therefore route **`Critical` (`>= 80`)** and **`High` (`>= 60`)** alerts to paging queues (`1.49%`–`2.34%` bridge background volume) while treating `Medium` (`40–59`) strictly as asynchronous enrichment or watchlist-correlated evidence.

### B. Threats to Validity

- **Construct Validity:** Unflagged `qie_training.db` and unlabeled Nomad/Ronin background transactions act as *presumed-normal* proxies; historical unflagged transfers may contain undocumented compromises (such as the 37 unauthorized transfers noted in XChainWatcher [4]).
- **Internal Validity:** Two implementation details uncovered during codebase auditing affect reproducibility: `train_model.py` trains using `history_size=2000` while runtime defaults to `1000` (creating a `71` vs. `73` FP drift until unified), and `save_training_dataset_csv` rounds `value` to 2 decimals, hiding 36 sub-`0.005` QIE micro-transfers. Synthetic calibrated bursts also mutate burst-local copies without full stream feedback across the holdout.
- **External Validity:** Ronin contributes only `2` labeled exploit hashes, giving zero statistical confidence bounds across diverse bridge architectures. Furthermore, the single-chain extractor lacks live USD price feeds, making fractional `WBTC` / wrapped-asset drains numerically smaller than stablecoin drains.

---

## VII. Conclusion and Future Work

ValiGuard-AI demonstrates that a lightweight, causal six-feature Isolation Forest coupled with deterministic contract-suppression and outlier rules provides fast (`5.127 ms` scoring mean, `14.472 ms` E2E p95), label-free advisory screening alongside blockchain validator telemetry. On chronological QIE mainnet traffic, ValiGuard-AI outperforms seven same-dataset statistical, margin, density, and autoencoder baselines (`97.69%`–`98.10%` F1, `0.9937`–`0.9939` AUPRC), eliminates `100%` of zero-value false alarms (`9 -> 0`) via production policy capping, and enables substantial cross-chain triage reduction (`93.1%` Nomad and `85.6%` Ronin background alert reduction at `High+`) while explicitly quantifying blind spots on stealthy odd-hour probes (`0.22%` recall) and small-unit `WBTC` withdrawals (`21` missed Nomad payouts).

Future extensions should prioritize: (1) unifying `history_size=1000` and 6-decimal CSV serialization inside `train_model.py`; (2) normalizing per-asset transfer amounts against live USD/TWAP oracle prices to eliminate `WBTC`-scale underestimation; (3) benchmarking hyperplane-split Extended Isolation Forest [16] and lightweight GNN implementations of `GraphDetectorAdapter` across additional public bridge exploits (e.g., Wormhole, Harmony Horizon, Poly Network); and (4) collecting stratified analyst-adjudicated labels and live testnet RPC-to-browser timing during shadow deployment.

---

## VIII. Pre-Submission Author Action Checklist *(Delete Before Final Submission)*

1. **Co-Authors & Target Style:** Add FYP supervisor / eligible co-authors, ORCIDs, and export either to IEEE two-column LaTeX (`IEEEtran`) or Word (`ValiGuard-AI_Manuscript.docx`) matching your target venue.
2. **Optional High-Impact Additions (Require External Data / Live Node):**
   - **More Cross-Chain Exploits:** Add 3–5 public multi-bridge exploit corpora beyond Nomad/Ronin (`2` rows) into Section V.D.
   - **Live Network Latency:** Record live RPC-ingestion-to-browser-render `emitted_at_ms` delta on an active QIE testnet node.
3. **Recommended Minor Code Sync:** Set `history_size=1000` (matching `FeatureExtractor` default) and `round(float(tx.value), 6)` in [train_model.py](../../backend/ml/train_model.py).

---

## References

[1] A. Zamyatin, M. Al-Bassam, D. Zindros, E. Kokoris-Kogias, P. Moreno-Sanchez, A. Kiayias, and W. J. Knottenbelt, "SoK: Communication across distributed ledgers," in *Proc. 25th Int. Conf. Financial Cryptography Data Secur. (FC)*, LNCS vol. 12675, Springer, 2021, pp. 3–36, doi: 10.1007/978-3-662-64331-0_1.

[2] R. Belchior, A. Vasconcelos, S. Guerreiro, and M. Correia, "A survey on blockchain interoperability: Past, present, and future trends," *ACM Comput. Surv.*, vol. 54, no. 8, Art. no. 168, Nov. 2022, doi: 10.1145/3471140.

[3] M. Zhang, X. Zhang, Y. Zhang, and Z. Lin, "Security of cross-chain bridges: Attack surfaces, defenses, and open problems," in *Proc. 27th Int. Symp. Res. Attacks, Intrusions Defenses (RAID)*, 2024, pp. 298–316, doi: 10.1145/3678890.3678894.

[4] A. Augusto, R. Belchior, J. Pfannschmidt, A. Vasconcelos, and M. Correia, "XChainWatcher: Identifying anomalies in cross-chain bridges," in *Proc. 26th ACM Int. Middleware Conf.*, 2025, pp. 413–426, doi: 10.1145/3721462.3770781.

[5] P. Daian, S. Goldfeder, T. Kell, Y. Li, X. Zhao, I. Bentov, L. Breidenbach, and A. Juels, "Flash Boys 2.0: Frontrunning in decentralized exchanges, miner extractable value, and consensus instability," in *Proc. IEEE Symp. Secur. Privacy (SP)*, 2020, pp. 910–927, doi: 10.1109/SP40000.2020.00040.

[6] M. Weber, G. Domeniconi, J. Chen, D. K. I. Weidele, C. Bellei, T. Robinson, and C. E. Leiserson, "Anti-money laundering in Bitcoin: Experimenting with graph convolutional networks for financial forensics," *arXiv preprint arXiv:1908.02591*, 2019, doi: 10.48550/arXiv.1908.02591.

[7] J. Wu, Q. Yuan, D. Lin, W. You, W. Chen, C. Chen, and Z. Zheng, "Who are the phishers? Phishing scam detection on Ethereum via network embedding," *IEEE Trans. Syst., Man, Cybern., Syst.*, vol. 52, no. 2, pp. 1156–1166, Feb. 2022, doi: 10.1109/TSMC.2020.3016821.

[8] J. Zhang, J. Gao, Y. Li, Z. Chen, Z. Guan, and Z. Chen, "Xscope: Hunting for cross-chain bridge attacks," in *Proc. 37th IEEE/ACM Int. Conf. Autom. Softw. Eng. (ASE)*, 2022, Art. no. 171, pp. 1–4, doi: 10.1145/3551349.3559520.

[9] J. Wu, K. Lin, D. Lin, B. Zhang, Z. Wu, and J. Su, "Safeguarding blockchain ecosystem: Understanding and detecting attack transactions on cross-chain bridges," in *Proc. ACM Web Conf. (WWW)*, 2025, pp. 4902–4912, doi: 10.1145/3696410.3714604.

[10] D. Lin, S. Lu, Z. Liu, J. Wu, J. Fang, J. Su, B. Song, Q. Xia, and Z. Zheng, "BridgeShield: Risk-aware graph modeling for cross-chain bridge attack detection (v2)," *arXiv preprint arXiv:2508.20517v2*, 2025/2026. [Online]. Available: https://arxiv.org/abs/2508.20517v2

[11] T. Saito and M. Rehmsmeier, "The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets," *PLOS ONE*, vol. 10, no. 3, Art. no. e0118432, Mar. 2015, doi: 10.1371/journal.pone.0118432.

[12] L. Zhou, X. Xiong, J. Ernstberger, S. Chaliasos, Z. Wang, Y. Wang, K. Qin, R. Wattenhofer, D. Song, and A. Gervais, "SoK: Decentralized finance (DeFi) attacks," in *Proc. IEEE Symp. Secur. Privacy (SP)*, 2023, pp. 2444–2461, doi: 10.1109/SP46215.2023.10179435.

[13] J. Lorenz, M. I. Silva, D. Aparício, J. T. Ascensão, and P. Bizarro, "Machine learning methods to detect money laundering in the Bitcoin blockchain in the presence of label scarcity," in *Proc. 1st ACM Int. Conf. AI Finance (ICAIF)*, 2020, doi: 10.1145/3383455.3422549.

[14] V. Chandola, A. Banerjee, and V. Kumar, "Anomaly detection: A survey," *ACM Comput. Surv.*, vol. 41, no. 3, Art. no. 15, pp. 1–58, Jul. 2009, doi: 10.1145/1541880.1541882.

[15] F. T. Liu, K. M. Ting, and Z.-H. Zhou, "Isolation-based anomaly detection," *ACM Trans. Knowl. Discov. Data*, vol. 6, no. 1, Art. no. 3, Mar. 2012, doi: 10.1145/2133360.2133363.

[16] S. Hariri, M. C. Kind, and R. J. Brunner, "Extended Isolation Forest," *IEEE Trans. Knowl. Data Eng.*, vol. 33, no. 4, pp. 1479–1489, Apr. 2021, doi: 10.1109/TKDE.2019.2947676.

[17] M. M. Breunig, H.-P. Kriegel, R. T. Ng, and J. Sander, "LOF: Identifying density-based local outliers," in *Proc. ACM SIGMOD Int. Conf. Manag. Data*, 2000, pp. 93–104, doi: 10.1145/342009.335388.

[18] B. Schölkopf, J. C. Platt, J. Shawe-Taylor, A. J. Smola, and R. C. Williamson, "Estimating the support of a high-dimensional distribution," *Neural Comput.*, vol. 13, no. 7, pp. 1443–1471, Jul. 2001, doi: 10.1162/089976601750264965.

[19] G. Pang, C. Shen, L. Cao, and A. van den Hengel, "Deep learning for anomaly detection: A review," *ACM Comput. Surv.*, vol. 54, no. 2, Art. no. 38, pp. 1–38, Mar. 2021, doi: 10.1145/3439950.

[20] J. Davis and M. Goadrich, "The relationship between precision-recall and ROC curves," in *Proc. 23rd Int. Conf. Mach. Learn. (ICML)*, 2006, pp. 233–240, doi: 10.1145/1143844.1143874.

[21] S. Axelsson, "The base-rate fallacy and the difficulty of intrusion detection," *ACM Trans. Inf. Syst. Secur.*, vol. 3, no. 3, pp. 186–205, Aug. 2000, doi: 10.1145/357830.357849.

[22] T. Chen, Z. Li, Y. Zhu, J. Chen, X. Luo, J. C.-S. Lui, X. Lin, and X. Zhang, "Understanding Ethereum via graph analysis," *ACM Trans. Internet Technol.*, vol. 20, no. 2, Art. no. 18, Apr. 2020, doi: 10.1145/3381036.

[23] S. Li, G. Gou, C. Liu, C. Hou, Z. Li, and G. Xiong, "TTAGN: Temporal transaction aggregation graph network for Ethereum phishing scams detection," in *Proc. ACM Web Conf. (WWW)*, 2022, pp. 661–669, doi: 10.1145/3485447.3512226.

[24] S. Hu, Z. Zhang, B. Luo, S. Lu, B. He, and L. Liu, "BERT4ETH: A pre-trained transformer for Ethereum fraud detection," in *Proc. ACM Web Conf. (WWW)*, 2023, pp. 2189–2197, doi: 10.1145/3543507.3583345.

[25] S.-S. Lee, A. Murashkin, M. Derka, and J. Gorzny, "SoK: Not quite water under the bridge: Review of cross-chain bridge hacks," in *Proc. IEEE Int. Conf. Blockchain Cryptocurrency (ICBC)*, 2023, doi: 10.1109/ICBC56567.2023.10174993.

[26] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," *J. Mach. Learn. Res.*, vol. 12, pp. 2825–2830, 2011.

[27] S. M. Lundberg, G. Erion, H. Chen, A. DeGrave, J. M. Prutkin, B. Nair, R. Katz, J. Himmelfarb, N. Bansal, and S.-I. Lee, "From local explanations to global understanding with explainable AI for trees," *Nat. Mach. Intell.*, vol. 2, no. 1, pp. 56–67, Jan. 2020, doi: 10.1038/s42256-019-0138-9.
