# ValiGuard-AI manuscript supplement

**ValiGuard-AI for Behavioral Anomaly Detection in Blockchain Transactions at QIE Validator Nodes**  
Sheikh Rehan · Department of Software Engineering, The University of Lahore · Tech Orbito

## Table I. Summarized Form of Literature Review

| Author & Year | Focus Area | Methodology | Key Findings | Limitations |
| --- | --- | --- | --- | --- |
| Liu et al. (2012) | Unsupervised outliers | Random partitions of subsamples | Short paths distinguish rare observations | Transaction representation is application-specific |
| Saito & Rehmsmeier (2015) | Class imbalance | Simulation and empirical reanalysis | Precision exposes the burden of false positives | No validator alert-volume measurements |
| Weber et al. (2019) | Illicit Bitcoin transfers | Temporal split and graph or tabular classifiers | All-feature random forest recalled 67.0% of illicit cases | Bitcoin financial-forensics labels |
| Wu et al. (2022) | Ethereum phishing | Biased graph walks and one-class classification | Address-level F1 reached 90.8% | No individual payout decision |
| J. Zhang et al. (2022) | Bridge security properties | Rule checks on four bridges | Detected all known attacks in the study | Depends on observable protocol properties |
| Zhou et al. (2023) | DeFi incident response | Systematization of 181 incidents | 103 attacks spanned multiple actions | Available response time depends on the monitor |
| M. Zhang et al. (2024) | Bridge attack surfaces | Design analysis and incident taxonomy | 12 potential vectors and 10 observed categories | No per-transfer workload estimate |
| Augusto et al. (2025) | Cross-chain consistency | Datalog over linked records | Identified anomalous transfers on Nomad and Ronin | Requires paired evidence and bridge decoders |
| Wu et al. (2025) | Bridge execution structure | Global and local graph mining | Target-side attack recall reached 94.00% | Requires execution graphs |
| Lin et al. (2026) | Risk across transfer stages | Heterogeneous graphs and risk propagation | Destination-class F1 averaged 93.78% | Requires cross-domain traces and associations |

## Table II. Comparative Analysis of Proposed Work and Existing Studies

| Study (Author & Year) | Method / Approach | Dataset / Sample | Precision (%) | Recall (%) | F1 (%) / efficiency |
| --- | --- | --- | --- | --- | --- |
| Weber et al. (2019) | All-feature random forest | Elliptic Bitcoin graph, 203,769 transactions overall | 95.60 | 67.00 | 78.80 |
| Wu et al. (2022) | trans2vec and one-class SVM | Ethereum address subnetworks, 1,259 labeled phishing addresses in source graph | 92.70 | 89.30 | 90.80 |
| Wu et al. (2025) | BridgeGuard, target-chain attack class | Bridge corpus, 203 attack and 40,000 normal transactions overall | 90.00 | 94.00 | 91.96 |
| Lin et al. (2026) | BridgeShield, destination attack class | 165 attack graphs across 15 incidents and 21,105 normal graphs overall | 95.00 | 93.14 | 93.78 |
| Proposed Work | ValiGuard-AI, frozen Isolation Forest | QIE test mixture, 6,000 presumed normal and 1,500 generated anomalies | 95.48 | 100.00 | 97.69 / 13.165 ms¹ |

¹ The 13.165 ms mean covers prediction and decision-function evaluation on each of 100 precomputed vectors. The source studies use different labels, denominators, and observation points. The corpus sizes in the table describe the overall source datasets.

## Figure specifications

**Fig. 1: ValiGuard-AI architecture at a QIE validator node. An ingestion worker normalizes observable transfers before asset-specific feature extraction and scoring. Stored detections and node health reach the same operator dashboard.**

```plantuml
@startuml
!pragma layout smetana
skinparam dpi 190
skinparam backgroundColor white
skinparam monochrome true
skinparam shadowing false
skinparam roundcorner 4
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam nodesep 14
skinparam ranksep 18
top to bottom direction
rectangle "QIE node\nRPC feeds" as node
rectangle "Node health\nand sync status" as health
rectangle "Ingestion worker\nNormalize pending and confirmed records" as ingest
rectangle "Per-asset history\nSix behavioral features" as features
rectangle "Isolation Forest\nDecision and contextual severity" as score
database "Transactions, detections\nand alerts" as db
rectangle "Flask API and Socket.IO" as api
rectangle "Validator dashboard\nNode status and alert review" as view
node --> ingest
node --> health
ingest --> features
features --> score
score --> db
db --> api
health --> api
api --> view
@enduml
```

**Fig. 2: Evaluation workflow for the December forest. Chronological tuning precedes the final fit. The QIE branch measures classification and model timing. The payout branch reuses the frozen forest and counts warnings separately for labeled incidents and other payouts.**

```plantuml
@startuml
skinparam dpi 190
skinparam backgroundColor white
skinparam monochrome true
skinparam shadowing false
skinparam defaultFontName Arial
skinparam defaultFontSize 13
start
:Order 30,000 unflagged QIE observations;
:Reserve the last 6,000 for evaluation;
:Tune on 19,200 fit rows and 4,800 validation rows\nplus 1,200 generated validation anomalies;
:Refit on all 24,000 early rows and freeze the forest;
fork
  :QIE test set\n6,000 held-out rows\n1,500 generated positives;
  :Score six-feature vectors;
  :Count TP, TN, FP, FN\nand time 100 vectors;
fork again
  :Nomad and Ronin\nSort payout records;
  :Update history per asset\nand score with frozen forest;
  :Count flagged incident\nand other payout hashes;
end fork
:Interpret model quality and review workload;
stop
@enduml
```

**Fig. 3: Reported recall and F1 across four published tasks and the proposed evaluations. Gray bars denote published point estimates. Dark bars denote the QIE test mixture and hatched bars denote the historical bridge replays. Payout F1 is unidentifiable because the background lacks complete labels. Each row uses its own population.**

### Exact data for Fig. 3

The chart displays recall and F1. Precision is included here to cross-check Table II. For the incident replays, only the numerator and denominator of recall are known. The background can contain unidentified incidents. A missing F1 has no bar.

| Study and population | Precision (%) | Recall (%) | F1 (%) | Underlying count or source row |
| --- | --- | --- | --- | --- |
| Weber et al. (2019), illicit Bitcoin transactions | 95.60 | 67.00 | 78.80 | Table 1, RandomForest AF (all features) |
| Wu et al. (2022), Ethereum phishing addresses | 92.70 | 89.30 | 90.80 | Table III, trans2vec, embedding dimension 64 |
| Wu et al. (2025), target-chain attacks | 90.00 | 94.00 | 91.96 | Tool comparison, target-chain attack class |
| Lin et al. (2026), destination attacks | 95.00 | 93.14 | 93.78 | Table V, BridgeShield destination class, means |
| Proposed Work, QIE test mixture | 95.48 | 100.00 | 97.69 | TP 1,500, TN 5,929, FP 71, FN 0 |
| Proposed Work, Nomad incident payouts | Not estimable | 87.43 | Not estimable | 146/167, plotted from the exact fraction |
| Proposed Work, Ronin incident payouts | Not estimable | 100.00 | Not estimable | 2/2 |

The published values can be checked in the authors’ result tables. [Weber et al. (2019), Table 1](https://arxiv.org/pdf/1908.02591) · [Wu et al. (2022), Table III](https://arxiv.org/pdf/1911.09259) · [Wu et al. (2025), Table 4](https://arxiv.org/html/2410.14493v2) · [Lin et al. (2026), Table V](https://arxiv.org/html/2508.20517v2)

### Python source for Fig. 3

Save the following block as `fig3.py` and run it using Python with Matplotlib and NumPy installed. It exports a 450 dpi PNG and a vector PDF alongside the script.

```python
"""Rebuild Figure 3. Requires Python and matplotlib."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Percentages reproduce published point estimates; None means unidentifiable.
rows = [
    ("Weber et al. (2019) · Bitcoin transfers", 67.00, 78.80),
    ("Wu et al. (2022) · Ethereum addresses", 89.30, 90.80),
    ("Wu et al. (2025) · Target-chain attacks", 94.00, 91.96),
    ("Lin et al. (2026) · Destination attacks", 93.14, 93.78),
    ("ValiGuard-AI · QIE test mixture", 100.00, 97.69),
    ("ValiGuard-AI · Nomad payouts", 100 * 146 / 167, None),
    ("ValiGuard-AI · Ronin payouts", 100 * 2 / 2, None),
]

def main():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                         "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.65), sharey=True)
    fig.subplots_adjust(left=0.315, right=0.985, bottom=0.16,
                        top=0.88, wspace=0.15)
    positions = np.arange(len(rows))
    for column, (ax, title) in enumerate(zip(axes, ["(a) Recall (%)", "(b) F1 (%)"]), 1):
        for index, row in enumerate(rows):
            value = row[column]
            if value is None:
                ax.text(2, index, "Not estimable", va="center",
                        color="#525252", fontsize=7.1, style="italic")
                continue
            color = "#67757d" if index < 4 else "#293f4a"
            ax.barh(index, value, height=0.58, color=color,
                    edgecolor="white" if index >= 5 else "#26343b", linewidth=0.35,
                    hatch="//" if index >= 5 else None, zorder=2)
            ax.text(value - 1.7, index, f"{value:.2f}", ha="right",
                    va="center", color="white", fontsize=7.0, fontweight="bold",
                    bbox=dict(facecolor=color, edgecolor="none", pad=0.5))
        ax.set(xlim=(0, 102), xticks=[0, 25, 50, 75, 100])
        ax.set_title(title, fontsize=9, loc="left", fontweight="bold")
        ax.grid(axis="x", color="#d7dadd", linewidth=0.5)
        ax.axhline(3.5, color="#647077", linewidth=0.6)
        ax.tick_params(length=0, pad=3, labelsize=7.1)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].set_yticks(positions, [row[0] for row in rows], fontsize=7.2)
    axes[0].invert_yaxis()
    out = Path(__file__).resolve().parent
    fig.savefig(out / "fig3.png", dpi=450, facecolor="white")
    fig.savefig(out / "fig3.pdf", facecolor="white")
    plt.close(fig)

if __name__ == "__main__":
    main()
```

## Model and evaluation equations

The model receives six features in the order in which the fitted forest expects them. The warm and cold positive-value mappings are given below. Missing or nonpositive amounts yield zero. The cold mapping applies with fewer than ten prior positive values. For the warm mapping, a nonpositive reference percentile yields zero.

$$
u=\min(v/q,2),\quad u_{\mathrm{cold}}=\min(\ln(1+v)/20,1)
$$

The centered frequency feature compares the sender’s five-minute count with its expected count. The temporal features use fractional UTC hours and the integer weekday. The source code defines the missing-history cases separately. 

$$
f=\operatorname{clip}(n_5/e-1,-1,10)
$$

$$
\theta=2\pi h/24,\quad \phi=2\pi d/7
$$

$$
\mathbf{x}=(u,f,\sin\theta,\cos\theta,\sin\phi,\cos\phi)
$$

For subsample size $\psi$, the theoretical forest score is a function of average path length. $H_k=\sum_{i=1}^{k}1/i$. Scikit-learn reports inliers on the positive side of its offset-adjusted decision function. [Liu et al. (2012)](https://doi.org/10.1145/2133360.2133363)

$$
c(\psi)=2H_{\psi-1}-2(\psi-1)/\psi
$$

$$
s(x,\psi)=2^{-\mathbb{E}[h(x)]/c(\psi)}
$$

$$
P=TP/(TP+FP),\quad R=TP/(TP+FN)
$$

$$
F_1=2PR/(P+R),\quad A=(TP+TN)/N
$$

$$
FPR=FP/(FP+TN),\quad FNR=FN/(FN+TP)
$$

For prevalence $\pi$, a conditional illustration of precision is $P_\pi=R\pi/[R\pi+\mathrm{FPR}(1-\pi)]$. The manuscript uses $R=1$, $\mathrm{FPR}=71/6000$ and $\pi=0.001$, giving approximately 0.0780. This calculation assumes fixed class-conditional rates.

## Data provenance and reproduction

All project paths below are relative to the ValiGuard project root. The results use the **December 2, 2026 working copy**, including the versioned model and metrics file. The Git commit by itself does not reconstruct the uncommitted checkpoint.

| Evidence | Project file or source | Interpretation |
| --- | --- | --- |
| Historical fitting and test population | `qie_history/qie_training.db` | 30,000 unflagged QIE observations. Ordered by timestamp and database identifier. |
| Training and preprocessing | `backend/ml/train_model.py`, `backend/ml/feature_extraction.py` | Chronological fit, tuning, and test feature construction. Synthetic test generation uses held-out reference values. |
| Frozen classifier | `backend/ml/models/isolation_forest_20261202_124314.joblib` | SHA-256 `d7a61cfd27daa4ce5e8c7d69f5a03417313a77e6fe1e67da284200b34281bf1b`. |
| Archived metrics | `backend/ml/models/metrics_20261202_124314.json` | Confusion matrix, selected parameters and archived 100-vector timing. |
| Saved evaluation vectors | `backend/ml/models/training_dataset.csv` | Despite its filename, this export contains 6,000 held-out presumed normals and 1,500 generated test positives. SHA-256 `8c2bc4ef11c6fc4214ecc3d75288f4c01039bdc41cb82bf7bd971e3094f51fec`. |
| External payout replay | `exports/real-model-iteration/nomad.jsonl` and `ronin.jsonl` | 4,649 and 22,832 distinct payout hashes, respectively. The local artifact records XChainWatcher revision `4cc1ff173c18f80d275d7af6cbd318cdd3906e77`. [XChainWatcher data](https://github.com/AndreAugusto11/XChainWatcher) |
| Historical policy comparison | `exports/real-model-iteration/results.json`, `qie_holdout.jsonl`, `nomad_incident_results.jsonl`, `ronin_incident_results.jsonl` | The archived labels “current” and “candidate” designate the two configurations in that earlier replay. Both model fingerprints differ from the December checkpoint. |

### Reproduce the QIE confusion matrix and subgroup counts

Run from the project root with its scikit-learn environment (1.3.2 for this verification). This evaluation reads the saved vectors at their exported precision. It also reproduces the nonzero-value diagnostic in Section IV.

```python
import csv
from pathlib import Path
import joblib
import numpy as np

models = Path("backend/ml/models")
bundle = joblib.load(models / "isolation_forest_20261202_124314.joblib")
with (models / "training_dataset.csv").open(encoding="utf-8", newline="") as stream:
    rows = list(csv.DictReader(stream))
features = np.asarray([[float(r[k]) for k in bundle["feature_names"]] for r in rows])
positive = np.asarray([r["label"] == "1" for r in rows])
nonzero = np.asarray([float(r["value"]) > 0 for r in rows])
flag = bundle["model"].predict(features) == -1
for name, mask in [("TP", flag & positive), ("TN", ~flag & ~positive),
                   ("FP", flag & ~positive), ("FN", ~flag & positive),
                   ("nonzero presumed normal", ~positive & nonzero),
                   ("flagged nonzero presumed normal", flag & ~positive & nonzero),
                   ("flagged zero presumed normal", flag & ~positive & ~nonzero)]:
    print(name, int(mask.sum()))
```

### Reproduce the December forest-only bridge replay

The following read-only replay was performed for this manuscript. It retains one observation per payout hash, sorts ties by hash, initializes history independently for each bridge and asset contract, and applies the model’s original classification boundary. The exact counts are 146/167 labeled incident payouts and 968/4,482 other payouts on Nomad, and 2/2 labeled incident payouts and 3,721/22,830 other payouts on Ronin. Each fraction counts payout **hashes**, including when several hashes belong to the same incident.

```python
"""Reproduce the December forest-only replay from the project root."""
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import joblib
import numpy as np

root = Path.cwd()
sys.path.insert(0, str(root / "backend"))
from ml.feature_extraction import FeatureExtractor

model_path = root / "backend/ml/models/isolation_forest_20261202_124314.joblib"
expected = "d7a61cfd27daa4ce5e8c7d69f5a03417313a77e6fe1e67da284200b34281bf1b"
assert hashlib.sha256(model_path.read_bytes()).hexdigest() == expected
bundle = joblib.load(model_path)
for bridge in ("nomad", "ronin"):
    path = root / "exports/real-model-iteration" / (bridge + ".jsonl")
    with path.open(encoding="utf-8") as stream:
        rows = sorted(map(json.loads, stream), key=lambda r: (r["timestamp"], r["hash"]))
    assert len(rows) == len({r["hash"] for r in rows})
    histories = defaultdict(lambda: FeatureExtractor(
        normalization_percentile=bundle["normalization_percentile"]))
    features = []
    for row in rows:
        tx = SimpleNamespace(value=float(row["amount"]), sender=row["sender"].lower(),
                             timestamp=datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")),
                             tx_hash=row["hash"])
        features.append(histories[row["asset"].lower()].extract_features(tx))
    predicted = bundle["model"].predict(np.asarray(features)) == -1
    incident = np.array([r["incident"] for r in rows], dtype=bool)
    print(bridge, "n =", len(rows), "incident =", int(incident.sum()),
          "flagged incident =", int((predicted & incident).sum()),
          "unlabeled =", int((~incident).sum()),
          "flagged unlabeled =", int((predicted & ~incident).sum()),
          "input SHA-256 =", hashlib.sha256(path.read_bytes()).hexdigest())
```


### Missing deployment measurements

The proposal sets a model-inference objective of 100 ms. The training artifact records a 13.165 ms mean on precomputed features. The following fields identify measurements still needed to characterize the full service.

| Quantity | Measurement or required setting |
| --- | --- |
| Network-observation-to-dashboard latency, 95th percentile | [INSERT MEASURED VALUE: milliseconds, with node, workload and observation period] |
| Sustained service throughput under concurrent ingestion | [INSERT MEASURED VALUE: transactions per second and test duration] |
| Peak process memory under that load | [INSERT MEASURED VALUE: MiB and number of active assets] |

The incident replays cannot identify precision or F1 without adjudicated negative labels. Their blank metrics express an evidentiary limit of the available samples.
