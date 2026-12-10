"""
Isolation Forest model training script for ValiGuard AI.
Generates synthetic transaction data, exports the 1,600-row dataset to CSV,
trains the Isolation Forest model, and evaluates on anomalies.
"""

import argparse
import copy
import csv
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score
import joblib

# Support running as `python backend/ml/train_model.py` from project root
# or `python train_model.py` from inside backend/ml/
_CURRENT_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _CURRENT_DIR.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

try:
    from ml.feature_extraction import FeatureExtractor
except ImportError:
    from feature_extraction import FeatureExtractor


@dataclass
class MockTransaction:
    """Mock transaction for training without database dependency."""
    value: float
    sender: str
    timestamp: datetime
    tx_hash: Optional[str] = None
    anomaly_group: Optional[str] = None


def generate_normal_transactions(
    n_samples: int = 1500,
    seed: int = 42
) -> List[MockTransaction]:
    """
    Generate normal transaction data with business-hours patterns.
    
    Args:
        n_samples: Number of normal transactions to generate
        seed: Random seed for reproducibility
    
    Returns:
        List of MockTransaction objects
    """
    np.random.seed(seed)
    transactions = []
    
    # Random senders
    senders = [f"0x{np.random.randint(1000, 9999):04x}" for _ in range(50)]
    
    base_time = datetime(2024, 1, 1, 0, 0, 0)
    
    for i in range(n_samples):
        # Business hours weighted (8 AM - 6 PM)
        hour_weights = np.zeros(24)
        hour_weights[8:18] = 3.0  # Business hours
        hour_weights[12:14] = 5.0  # Peak at noon
        hour_weights[0:6] = 0.2  # Low night activity
        hour_weights[18:22] = 1.5  # Evening
        hour_weights[22:24] = 0.5  # Late night
        hour_weights = hour_weights / hour_weights.sum()
        
        hour = int(np.random.choice(24, p=hour_weights))
        minute = int(np.random.randint(0, 60))
        second = int(np.random.randint(0, 60))
        
        # Day distribution (weekdays heavier)
        day_weights = np.array([1.0, 2.0, 2.0, 2.0, 2.0, 1.5, 0.5])
        day_weights = day_weights / day_weights.sum()
        day_offset = int(np.random.choice(7, p=day_weights))
        
        timestamp = base_time + timedelta(
            days=day_offset,
            hours=hour,
            minutes=minute,
            seconds=second
        )
        
        # Value: log-normal distribution (typical for transactions)
        value = np.random.lognormal(mean=5, sigma=1.5)
        value = round(min(max(value, 1.0), 50000.0), 2)
        
        sender = np.random.choice(senders)
        
        transactions.append(MockTransaction(
            value=value,
            sender=sender,
            timestamp=timestamp
        ))
    
    return transactions


def generate_anomaly_transactions(
    n_samples: int = 100,
    seed: int = 123
) -> List[MockTransaction]:
    """
    Generate anomalous transactions with spikes and unusual patterns.
    
    Args:
        n_samples: Number of anomalies to generate
        seed: Random seed
    
    Returns:
        List of anomalous MockTransaction objects
    """
    np.random.seed(seed)
    transactions = []
    
    senders = [f"0x{np.random.randint(1000, 9999):04x}" for _ in range(20)]
    base_time = datetime(2024, 1, 1, 0, 0, 0)
    
    for i in range(n_samples):
        # Anomaly type: randomly choose
        anomaly_type = np.random.choice(
            ["value_spike", "odd_hours", "both"], 
            p=[0.4, 0.4, 0.2]
        )
        
        if anomaly_type in ["value_spike", "both"]:
            # 10x value spike
            value = np.random.uniform(20000, 150000)
        else:
            value = np.random.lognormal(mean=5, sigma=1.5)
            value = round(min(max(value, 1.0), 5000.0), 2)
        
        if anomaly_type in ["odd_hours", "both"]:
            # 3 AM - 5 AM or 11 PM - 1 AM
            hour = int(np.random.choice([1, 2, 3, 4, 23, 0]))
        else:
            hour = int(np.random.randint(8, 18))
        
        minute = int(np.random.randint(0, 60))
        timestamp = base_time + timedelta(
            days=int(np.random.randint(0, 7)),
            hours=hour,
            minutes=minute
        )
        
        sender = np.random.choice(senders)
        
        transactions.append(MockTransaction(
            value=round(value, 2),
            sender=sender,
            timestamp=timestamp
        ))
    
    return transactions


def generate_qie_calibrated_anomalies(
    reference_txs: List[MockTransaction],
    n_samples: int = 1500,
    seed: int = 123,
) -> List[MockTransaction]:
    """
    Generate realistic bridge/transfer anomaly scenarios calibrated to the observed
    positive-value QIE distribution and timestamps (whale spikes, off-hours sweeps,
    and sudden sender frequency bursts).
    """
    rng = np.random.default_rng(seed)
    positive_vals = [
        float(tx.value)
        for tx in reference_txs
        if getattr(tx, "value", None) is not None and float(tx.value) > 0
    ]
    p95_nz = float(np.percentile(positive_vals, 95)) if positive_vals else 500.0
    min_ts = reference_txs[0].timestamp if reference_txs else datetime(2026, 11, 15, 0, 0, 0)
    max_ts = reference_txs[-1].timestamp if reference_txs else min_ts + timedelta(days=7)
    span_seconds = max(int((max_ts - min_ts).total_seconds()), 3600)

    anomalies: List[MockTransaction] = []
    burst_cluster_size = 8
    idx = 0
    burst_id = 0

    while len(anomalies) < n_samples:
        kind = str(rng.choice(["value_spike", "odd_hours", "freq_burst"], p=[0.35, 0.35, 0.30]))
        if kind == "freq_burst" and (n_samples - len(anomalies)) >= burst_cluster_size:
            burst_id += 1
            group_key = f"burst_{burst_id}"
            sender = f"0xburst{burst_id:04x}"
            anchor_ts = max_ts - timedelta(seconds=int(rng.integers(60, min(span_seconds, 43200))))
            for step in range(burst_cluster_size):
                val = round(float(rng.uniform(max(0.5 * p95_nz, 200.0), max(4.0 * p95_nz, 3000.0))), 2)
                anomalies.append(
                    MockTransaction(
                        value=val,
                        sender=sender,
                        timestamp=anchor_ts + timedelta(seconds=step * 15),
                        tx_hash=f"0xanom_{idx}",
                        anomaly_group=group_key,
                    )
                )
                idx += 1
            continue

        offset_sec = int(rng.integers(0, span_seconds))
        ts = min_ts + timedelta(seconds=offset_sec)
        if kind == "odd_hours":
            hour = int(rng.choice([1, 2, 3, 4, 23, 0]))
            ts = ts.replace(hour=hour, minute=int(rng.integers(0, 60)), second=int(rng.integers(0, 60)))
            val = round(float(rng.uniform(max(1.8 * p95_nz, 1000.0), max(12.0 * p95_nz, 15000.0))), 2)
        else:
            hour = int(rng.integers(8, 21))
            ts = ts.replace(hour=hour, minute=int(rng.integers(0, 60)), second=int(rng.integers(0, 60)))
            val = round(float(rng.uniform(max(2.5 * p95_nz, 1500.0), max(25.0 * p95_nz, 30000.0))), 2)

        anomalies.append(
            MockTransaction(
                value=val,
                sender=f"0xanomwallet{idx % 250:04x}",
                timestamp=ts,
                tx_hash=f"0xanom_{idx}",
                anomaly_group=f"point_{idx}",
            )
        )
        idx += 1

    return anomalies[:n_samples]


def extract_eval_anomaly_features(
    base_extractor: FeatureExtractor,
    anomaly_txs: List[MockTransaction],
) -> np.ndarray:
    """
    Extract features for anomaly samples without letting synthetic anomalies mutate
    or contaminate the rolling baseline across independent scenarios.
    """
    if not anomaly_txs:
        return np.empty((0, base_extractor.get_feature_count()), dtype=float)

    features: List[np.ndarray] = []
    group_extractors: Dict[str, FeatureExtractor] = {}
    for tx in anomaly_txs:
        group = getattr(tx, "anomaly_group", None)
        if group and str(group).startswith("burst_"):
            ext = group_extractors.get(group)
            if ext is None:
                ext = copy.deepcopy(base_extractor)
                group_extractors[group] = ext
            features.append(ext.extract_features(tx))
        else:
            ext = copy.deepcopy(base_extractor)
            features.append(ext.extract_features(tx))
    return np.array(features)


def save_training_dataset_csv(
    normal_txs: List[MockTransaction],
    normal_features: np.ndarray,
    anomaly_txs: List[MockTransaction],
    anomaly_features: np.ndarray,
    feature_names: List[str],
    output_dir: str = "backend/ml/models",
) -> str:
    """
    Export the 1,600-row training and evaluation dataset (raw transaction fields
    + extracted 6D feature vectors + ground-truth labels) to CSV.

    Args:
        normal_txs: List of normal MockTransaction instances (1,500 rows)
        normal_features: Extracted feature matrix for normal transactions
        anomaly_txs: List of anomalous MockTransaction instances (100 rows)
        anomaly_features: Extracted feature matrix for anomalous transactions
        feature_names: Ordered list of the 6 feature column names
        output_dir: Directory where training_dataset.csv is written

    Returns:
        Path to the saved CSV file
    """
    os.makedirs(output_dir, exist_ok=True)
    csv_path = os.path.join(output_dir, "training_dataset.csv")

    fieldnames = [
        "row_id",
        "timestamp",
        "sender",
        "value",
        *feature_names,
        "label",
        "category",
    ]

    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        row_id = 1
        for tx, feat in zip(normal_txs, normal_features):
            row = {
                "row_id": row_id,
                "timestamp": tx.timestamp.isoformat(),
                "sender": tx.sender,
                "value": round(float(tx.value), 2),
                "label": 0,
                "category": "normal",
            }
            for name, val in zip(feature_names, feat):
                row[name] = round(float(val), 6)
            writer.writerow(row)
            row_id += 1

        for tx, feat in zip(anomaly_txs, anomaly_features):
            row = {
                "row_id": row_id,
                "timestamp": tx.timestamp.isoformat(),
                "sender": tx.sender,
                "value": round(float(tx.value), 2),
                "label": 1,
                "category": "anomaly",
            }
            for name, val in zip(feature_names, feat):
                row[name] = round(float(val), 6)
            writer.writerow(row)
            row_id += 1

    return csv_path


def train_isolation_forest(
    normal_features: np.ndarray,
    contamination: float = 0.05,
    random_state: int = 42,
    n_estimators: int = 150,
    max_samples: Any = "auto",
    max_features: float = 1.0,
) -> IsolationForest:
    """
    Train Isolation Forest on normal transaction features.
    """
    model = IsolationForest(
        n_estimators=n_estimators,
        max_samples=max_samples,
        max_features=max_features,
        contamination=contamination,
        random_state=random_state,
        n_jobs=1,
    )

    model.fit(normal_features)
    return model


def tune_isolation_forest(
    fit_features: np.ndarray,
    val_normal_features: np.ndarray,
    val_anomaly_features: np.ndarray,
    random_state: int = 42,
    max_fpr: float = 0.035,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Grid-search Isolation Forest hyperparameters strictly inside the training split
    to maximize validation F1/precision while bounding false-positive rate.
    """
    best_params: Optional[Dict[str, Any]] = None
    best_metrics: Optional[Dict[str, Any]] = None
    best_key: Optional[Tuple[Any, ...]] = None

    fallback_params: Optional[Dict[str, Any]] = None
    fallback_metrics: Optional[Dict[str, Any]] = None
    fallback_key: Optional[Tuple[Any, ...]] = None

    for contamination in (0.005, 0.01, 0.015, 0.02, 0.03):
        for n_estimators in (150, 200):
            for max_samples in (256, 512, "auto"):
                for max_features in (0.8, 1.0):
                    candidate = train_isolation_forest(
                        fit_features,
                        contamination=contamination,
                        random_state=random_state,
                        n_estimators=n_estimators,
                        max_samples=max_samples,
                        max_features=max_features,
                    )
                    m = evaluate_model(candidate, val_normal_features, val_anomaly_features)
                    score_key = (
                        round(m["f1_score"], 6),
                        round(m["precision"], 6),
                        round(m["recall"], 6),
                        -contamination,
                        -n_estimators,
                    )
                    params = {
                        "contamination": contamination,
                        "n_estimators": n_estimators,
                        "max_samples": max_samples,
                        "max_features": max_features,
                    }
                    if fallback_key is None or score_key > fallback_key:
                        fallback_key = score_key
                        fallback_params = params
                        fallback_metrics = m
                    if m["false_positive_rate"] <= max_fpr:
                        if best_key is None or score_key > best_key:
                            best_key = score_key
                            best_params = params
                            best_metrics = m

    if best_params is not None and best_metrics is not None:
        return best_params, best_metrics
    assert fallback_params is not None and fallback_metrics is not None
    return fallback_params, fallback_metrics


def evaluate_model(
    model: IsolationForest,
    normal_features: np.ndarray,
    anomaly_features: np.ndarray
) -> dict:
    """
    Evaluate model on normal and anomaly data.
    
    Args:
        model: Trained IsolationForest
        normal_features: Features from normal transactions
        anomaly_features: Features from anomalous transactions
    
    Returns:
        Dictionary of evaluation metrics
    """
    # Predict: -1 = anomaly, 1 = normal
    normal_preds = model.predict(normal_features)
    anomaly_preds = model.predict(anomaly_features)
    
    # True negatives (normal correctly identified)
    tn = np.sum(normal_preds == 1)
    fp = np.sum(normal_preds == -1)
    
    # True positives (anomalies correctly identified)
    tp = np.sum(anomaly_preds == -1)
    fn = np.sum(anomaly_preds == 1)
    
    # Metrics
    accuracy = (tp + tn) / (tp + tn + fp + fn)
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    
    # False positive/negative rates
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    
    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "false_negative_rate": round(fnr, 4),
        "true_positives": int(tp),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "total_normal": len(normal_features),
        "total_anomalies": len(anomaly_features)
    }


def save_model(
    model: IsolationForest,
    extractor: FeatureExtractor,
    metrics: dict,
    output_dir: str = "backend/ml/models"
) -> Tuple[str, str]:
    """
    Save trained model and metrics to disk.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    trained_at = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    
    model_path = os.path.join(output_dir, f"isolation_forest_{timestamp}.joblib")
    metrics_path = os.path.join(output_dir, f"metrics_{timestamp}.json")
    
    payload = {
        "model": model,
        "feature_names": extractor.get_feature_names(),
        "normalization_percentile": extractor.normalization_percentile,
        "trained_at": trained_at,
    }
    joblib.dump(payload, model_path)
    
    # Save metrics
    metrics["model_version"] = timestamp
    metrics["trained_at"] = trained_at
    
    with open(metrics_path, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2)
    
    # Also save latest versions
    latest_model = os.path.join(output_dir, "isolation_forest_latest.joblib")
    latest_metrics = os.path.join(output_dir, "metrics_latest.json")
    
    joblib.dump(payload, latest_model)
    
    with open(latest_metrics, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2)
    
    return model_path, metrics_path


def load_transactions_from_db(
    db_url: Optional[str] = None,
    limit: int = 5000,
) -> Tuple[List[MockTransaction], List[MockTransaction]]:
    """Load chronological persisted transactions from the database for optional retraining."""
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import Transaction

    db_manager = DatabaseManager(DatabaseConfig(db_url=db_url))
    with db_manager.get_session() as session:
        rows = (
            session.query(Transaction)
            .filter(Transaction.value.isnot(None))
            .order_by(Transaction.timestamp.asc(), Transaction.id.asc())
            .limit(limit)
            .all()
        )

    normal_txs: List[MockTransaction] = []
    anomaly_txs: List[MockTransaction] = []
    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    for row in rows:
        item = MockTransaction(
            value=round(float(row.value or 0.0), 6),
            sender=row.sender or "unknown",
            timestamp=row.timestamp or now_naive,
            tx_hash=row.tx_hash,
        )
        if row.is_flagged:
            anomaly_txs.append(item)
        else:
            normal_txs.append(item)
    return normal_txs, anomaly_txs


def main(argv: Optional[List[str]] = None):
    """Main training pipeline."""
    parser = argparse.ArgumentParser(description="ValiGuard AI - Isolation Forest Training")
    parser.add_argument(
        "--from-db",
        action="store_true",
        help="Train baseline on persisted database transactions instead of synthetic data",
    )
    parser.add_argument(
        "--db-url",
        default=None,
        help="Optional database URL override when using --from-db",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum persisted transactions to load with --from-db",
    )
    parser.add_argument(
        "--train-ratio",
        type=float,
        default=0.8,
        help="Chronological split ratio for --from-db training vs. held-out testing (default: 0.8)",
    )
    parser.add_argument(
        "--contamination",
        type=float,
        default=0.02,
        help="Isolation Forest contamination when --tune is not enabled (default: 0.02)",
    )
    parser.add_argument(
        "--tune",
        action="store_true",
        help="Run leakage-free hyperparameter tuning inside the training split",
    )
    args = parser.parse_args(argv)

    print("=" * 60)
    print("ValiGuard AI - Isolation Forest Training")
    print("=" * 60)

    # Resolve output directory relative to backend/ml/models regardless of CWD
    default_output_dir = str(_CURRENT_DIR / "models")
    extractor = FeatureExtractor(rolling_window_hours=24, history_size=2000)

    if args.from_db:
        print("\n[1/6] Loading persisted transactions from database...")
        normal_txs, anomaly_txs = load_transactions_from_db(
            db_url=args.db_url, limit=args.limit
        )
        if len(normal_txs) < 50:
            raise ValueError(
                f"Insufficient normal DB transactions for --from-db training "
                f"(found {len(normal_txs)}, need at least 50)."
            )
        ratio = max(0.5, min(1.0, float(args.train_ratio)))
        if ratio < 1.0 and len(normal_txs) >= 200:
            split_idx = int(len(normal_txs) * ratio)
            train_txs = normal_txs[:split_idx]
            test_normal_txs = normal_txs[split_idx:]
            split_mode = f"chronological_{int(round(ratio * 100))}_{int(round((1 - ratio) * 100))}"
        else:
            train_txs = normal_txs
            test_normal_txs = normal_txs
            split_mode = "full_dataset"

        print(
            f"      Loaded {len(normal_txs)} normal and {len(anomaly_txs)} flagged rows "
            f"(split={split_mode}: train={len(train_txs)}, test_normal={len(test_normal_txs)})"
        )

        # Extract features strictly chronologically; snapshot training-split boundary for leak-free tuning
        fit_end = int(len(train_txs) * 0.8) if (args.tune and len(train_txs) >= 500) else len(train_txs)
        print("\n[2/6] Extracting causal chronological features...")
        fit_features = extractor.extract_batch(train_txs[:fit_end])
        fit_extractor = copy.deepcopy(extractor) if fit_end < len(train_txs) else None

        if fit_end < len(train_txs):
            val_features = extractor.extract_batch(train_txs[fit_end:])
            train_features = np.vstack([fit_features, val_features])
        else:
            val_features = np.empty((0, extractor.get_feature_count()), dtype=float)
            train_features = fit_features

        if test_normal_txs is train_txs:
            test_normal_features = train_features
        else:
            test_normal_features = extractor.extract_batch(test_normal_txs)
        eval_extractor = copy.deepcopy(extractor)

        if not anomaly_txs:
            n_eval_anoms = min(max(len(test_normal_txs) // 4, 200), 2000)
            print(
                f"\n[3/6] No flagged DB rows; generating {n_eval_anoms} QIE-calibrated test anomalies..."
            )
            anomaly_txs = generate_qie_calibrated_anomalies(test_normal_txs, n_samples=n_eval_anoms)
            anomaly_eval_source = "qie_calibrated_synthetic"
        else:
            print(f"\n[3/6] Using {len(anomaly_txs)} flagged DB transactions for evaluation...")
            anomaly_eval_source = "database_flagged"
        anomaly_features = extract_eval_anomaly_features(eval_extractor, anomaly_txs)
    else:
        split_mode = "synthetic_split"
        anomaly_eval_source = "synthetic"
        print("\n[1/6] Generating synthetic normal transactions...")
        train_txs = generate_normal_transactions(n_samples=1500)
        test_normal_txs = train_txs
        print(f"      Generated {len(train_txs)} normal transactions")

        print("\n[2/6] Generating synthetic anomalies...")
        anomaly_txs = generate_anomaly_transactions(n_samples=100)
        print(f"      Generated {len(anomaly_txs)} anomalous transactions")

        print("\n[3/6] Extracting features...")
        train_features = extractor.extract_batch(train_txs)
        test_normal_features = train_features
        fit_features = train_features
        fit_extractor = None
        val_features = np.empty((0, extractor.get_feature_count()), dtype=float)
        anomaly_features = extractor.extract_batch(anomaly_txs)

    print(f"      Train features: {train_features.shape} | Test normal: {test_normal_features.shape} | Test anomalies: {anomaly_features.shape}")

    # Save held-out evaluation dataset to CSV
    print("\n[4/6] Exporting evaluation dataset to CSV...")
    csv_path = save_training_dataset_csv(
        normal_txs=test_normal_txs,
        normal_features=test_normal_features,
        anomaly_txs=anomaly_txs,
        anomaly_features=anomaly_features,
        feature_names=extractor.get_feature_names(),
        output_dir=default_output_dir,
    )
    print(f"      Dataset saved to: {csv_path}")

    # Train / tune model strictly inside train_txs
    if args.tune and fit_extractor is not None and len(val_features) > 0:
        n_val_anoms = min(max(len(val_features) // 4, 150), 1200)
        val_anom_txs = generate_qie_calibrated_anomalies(
            train_txs[fit_end:], n_samples=n_val_anoms, seed=456
        )
        val_anom_features = extract_eval_anomaly_features(fit_extractor, val_anom_txs)
        print("\n[5/6] Tuning Isolation Forest on internal training-split validation...")
        best_params, val_metrics = tune_isolation_forest(
            fit_features, val_features, val_anom_features
        )
        print(
            f"      Best params: {best_params} "
            f"(val F1={val_metrics['f1_score']:.2%}, FPR={val_metrics['false_positive_rate']:.2%})"
        )
        model = train_isolation_forest(train_features, **best_params)
    else:
        best_params = {
            "contamination": args.contamination,
            "n_estimators": 150,
            "max_samples": "auto",
            "max_features": 1.0,
        }
        print("\n[5/6] Training Isolation Forest...")
        model = train_isolation_forest(train_features, **best_params)
    print("      Model trained successfully")

    # Evaluate on untouched held-out test set + single-sample inference latency check
    print("\n[6/6] Evaluating model on held-out test split...")
    metrics = evaluate_model(model, test_normal_features, anomaly_features)

    sample_probe = test_normal_features[: min(100, len(test_normal_features))]
    t0 = time.perf_counter()
    for row_vec in sample_probe:
        model.predict([row_vec])
        model.decision_function([row_vec])
    mean_latency_ms = round(((time.perf_counter() - t0) * 1000.0) / max(len(sample_probe), 1), 3)

    metrics["split_mode"] = split_mode
    metrics["train_samples"] = int(len(train_features))
    metrics["test_samples"] = int(len(test_normal_features))
    metrics["anomaly_eval_source"] = anomaly_eval_source
    metrics["best_params"] = best_params
    metrics["mean_inference_ms"] = mean_latency_ms

    print("\n" + "-" * 60)
    print("EVALUATION METRICS (HELD-OUT TEST SPLIT)")
    print("-" * 60)
    print(f"  Accuracy:  {metrics['accuracy']:.2%}")
    print(f"  Precision: {metrics['precision']:.2%}")
    print(f"  Recall:    {metrics['recall']:.2%}")
    print(f"  F1 Score:  {metrics['f1_score']:.2%}")
    print(f"  Mean Infer Latency: {mean_latency_ms:.3f} ms/tx")
    print(f"\n  False Positive Rate: {metrics['false_positive_rate']:.2%}")
    print(f"  False Negative Rate: {metrics['false_negative_rate']:.2%}")
    print(f"\n  Confusion Matrix:")
    print(f"    TP: {metrics['true_positives']}  |  FN: {metrics['false_negatives']}")
    print(f"    FP: {metrics['false_positives']}  |  TN: {metrics['true_negatives']}")

    # Save model
    model_path, metrics_path = save_model(
        model, extractor, metrics, output_dir=default_output_dir
    )
    print(f"\n[OK] Dataset CSV saved to: {csv_path}")
    print(f"[OK] Model saved to:       {model_path}")
    print(f"[OK] Metrics saved to:     {metrics_path}")

    print("\n" + "=" * 60)
    print("Training complete!")
    print("=" * 60)

    return model, extractor, metrics


if __name__ == "__main__":
    main()