"""
Anomaly scoring module for ValiGuard AI.
Loads trained anomaly detectors via BaseAnomalyDetector and provides scoring interface.
"""

import logging
import math
import time
from threading import RLock
from typing import Any, Dict, Iterable, Optional

import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    # Preferred: package-qualified import (works regardless of CWD/sys.path)
    from ml.feature_extraction import FeatureExtractor

    FEATURE_EXTRACTION_AVAILABLE = True
except ImportError:
    # Fallback: relative import for legacy invocation where backend/ is on sys.path
    try:
        from feature_extraction import FeatureExtractor

        FEATURE_EXTRACTION_AVAILABLE = True
    except ImportError:
        FEATURE_EXTRACTION_AVAILABLE = False
        logger.warning("feature_extraction not available")

try:
    from ml.base_detector import BaseAnomalyDetector, create_detector
    from ml.watchlist import WalletWatchlist
except ImportError:
    from base_detector import BaseAnomalyDetector, create_detector  # type: ignore[no-redef]
    from watchlist import WalletWatchlist  # type: ignore[no-redef]

# Canonical 4-tier severity scale (single source of truth, shared with app.py
# and the ingestion worker).
from core.severity import SEVERITY_THRESHOLDS, severity_from_score


class AnomalyModel:
    """
    Anomaly detection model wrapper for transaction scoring.

    Delegates raw model inference to a swappable BaseAnomalyDetector while
    maintaining per-asset rolling baselines, watchlist checks, dynamic traffic
    sensitivity scaling, and explicit human-readable audit reasons.
    """

    def __init__(
        self,
        model_dir: str = "backend/ml/models",
        detector_name: Optional[str] = None,
        watchlist: Optional[WalletWatchlist] = None,
    ):
        self.model_dir = model_dir
        self.detector_name = detector_name
        self.detector: BaseAnomalyDetector = create_detector(
            name=detector_name, model_dir=self.model_dir
        )
        self.watchlist: WalletWatchlist = (
            watchlist if watchlist is not None else WalletWatchlist()
        )
        self.model: Optional[Any] = None
        self.feature_extractor: Optional[FeatureExtractor] = None
        self.model_version: str = "untrained"
        self.model_metadata: Dict[str, Any] = {}

        self._load_model()
        self._score_lock = RLock()
        self._asset_extractors: Dict[str, Optional[FeatureExtractor]] = {
            "native:QIE": self.feature_extractor
        }

    def _load_model(self) -> bool:
        """Load persisted model from disk via the configured BaseAnomalyDetector."""
        if not FEATURE_EXTRACTION_AVAILABLE:
            logger.warning("Cannot load model: feature_extraction not available")
            self._init_fallback()
            return False

        loaded = self.detector.load()
        if not loaded and not self.detector.is_loaded():
            self._init_fallback()
            return False

        self.model = getattr(self.detector, "model", None)
        self.model_metadata = self.detector.get_metadata()
        self.model_version = self.detector.model_version
        norm_percentile = self.model_metadata.get("normalization_percentile", 95.0)
        self.feature_extractor = FeatureExtractor(
            normalization_percentile=norm_percentile
        )
        return True

    def _init_fallback(self) -> None:
        """Initialize fallback state when model unavailable."""
        self.model = None
        self.model_version = "fallback"
        self.model_metadata = {}

        if FEATURE_EXTRACTION_AVAILABLE:
            self.feature_extractor = FeatureExtractor()
        else:
            self.feature_extractor = None

    def flag_address(
        self,
        address: str,
        reason: str = "Flagged wallet interaction (watchlist)",
    ) -> bool:
        """Add an address to this model instance's flagged wallet watchlist."""
        return self.watchlist.flag_address(address, reason=reason)

    def unflag_address(self, address: str) -> bool:
        """Remove an address from this model instance's watchlist."""
        return self.watchlist.unflag_address(address)

    def _asset_key(self, transaction: Any) -> str:
        address = getattr(transaction, "asset_address", None)
        symbol = getattr(transaction, "asset_symbol", "QIE")
        return str(address).lower() if address else f"native:{symbol}"

    def _get_or_create_extractor(self, key: str) -> Optional[FeatureExtractor]:
        if key not in self._asset_extractors and FEATURE_EXTRACTION_AVAILABLE:
            self._asset_extractors[key] = FeatureExtractor(
                normalization_percentile=self.model_metadata.get(
                    "normalization_percentile", 95.0
                )
            )
        return self._asset_extractors.get(key)

    def hydrate_from_transactions(self, transactions: Iterable[Any]) -> int:
        """Seed per-asset rolling histories from persisted transactions."""
        if not FEATURE_EXTRACTION_AVAILABLE:
            return 0
        hydrated = 0
        with self._score_lock:
            for tx in transactions:
                extractor = self._get_or_create_extractor(self._asset_key(tx))
                if extractor is not None:
                    extractor._update_history(tx)
                    hydrated += 1
        return hydrated

    def score(self, transaction) -> Dict[str, Any]:
        """Score a transaction thread-safely against its per-asset rolling baseline."""
        key = self._asset_key(transaction)
        with self._score_lock:
            extractor = self._get_or_create_extractor(key)
            return self._score(transaction, extractor=extractor)

    def rename_history_entry(self, asset_address: str, old_hash: str, new_hash: str) -> None:
        """Keep a token's rolling baseline aligned after its parent QIE transfer arrives."""
        with self._score_lock:
            extractor = self._asset_extractors.get(asset_address.lower())
            if extractor is not None:
                extractor.rename_history_entry(old_hash, new_hash)

    @staticmethod
    def _compute_traffic_sensitivity(traffic_rate_ratio: float) -> float:
        """Map short-window vs. 24h baseline ratio onto bounded sensitivity [0.90, 1.15]."""
        if traffic_rate_ratio >= 1.5:
            return round(min(1.15, 1.0 + 0.05 * (traffic_rate_ratio - 1.0)), 3)
        if traffic_rate_ratio < 0.5:
            return round(max(0.90, 0.90 + 0.20 * max(traffic_rate_ratio, 0.0)), 3)
        return 1.0

    def _score(
        self,
        transaction,
        extractor: Optional[FeatureExtractor] = None,
    ) -> Dict[str, Any]:
        """
        Score a transaction for anomaly risk.

        Keeps `transaction.value is None` (unknown volume) distinct from an
        explicit `0.0` transfer so undecoded raw entries are never suppressed
        as routine 0-QIE contract/oracle heartbeats.
        """
        start_perf = time.perf_counter()
        active_extractor = extractor if extractor is not None else self.feature_extractor

        detector_model = getattr(self.detector, "model", None)
        custom_model_override = self.model is not None and self.model is not detector_model

        if (
            active_extractor is None
            or (not custom_model_override and not self.detector.is_loaded() and self.model is None)
        ):
            res = self._fallback_score(transaction)
            res["inference_latency_ms"] = round(
                (time.perf_counter() - start_perf) * 1000.0, 3
            )
            return res

        try:
            watchlist_match = self.watchlist.match_transaction(transaction)
            tx_hash = getattr(transaction, "tx_hash", None)
            tx_ts = getattr(transaction, "timestamp", None)

            # Snapshot causal prior positive numeric values BEFORE extract_features updates rolling history.
            if hasattr(active_extractor, "get_prior_values"):
                try:
                    historical_values = active_extractor.get_prior_values(
                        tx_hash, as_of=tx_ts, positive_only=True
                    )
                except TypeError:
                    try:
                        historical_values = active_extractor.get_prior_values(
                            tx_hash, as_of=tx_ts
                        )
                    except TypeError:
                        historical_values = active_extractor.get_prior_values(tx_hash)
            else:
                historical_values = list(getattr(active_extractor, "_value_history", ()))

            volume_comparison = None
            if hasattr(active_extractor, "compare_volume"):
                value_spike_ratio, volume_comparison = active_extractor.compare_volume(
                    transaction.value, historical_values
                )
            elif hasattr(active_extractor, "compute_value_spike_ratio"):
                value_spike_ratio = active_extractor.compute_value_spike_ratio(transaction, exclude_latest=False)
            else:
                value_spike_ratio = None
            traffic_rate_ratio = (
                active_extractor.compute_traffic_rate_ratio(tx_ts)
                if hasattr(active_extractor, "compute_traffic_rate_ratio")
                else 1.0
            )
            traffic_sensitivity = self._compute_traffic_sensitivity(traffic_rate_ratio)

            features = active_extractor.extract_features(transaction)

            if custom_model_override:
                prediction = int(self.model.predict([features])[0])
                decision_score = float(self.model.decision_function([features])[0])
                raw_risk_override = None
                confidence_override = None
            else:
                context = {
                    "sender": getattr(transaction, "sender", None),
                    "receiver": getattr(transaction, "receiver", None),
                    "value": getattr(transaction, "value", None),
                    "tx_hash": tx_hash,
                    "timestamp": tx_ts,
                    "asset_symbol": getattr(transaction, "asset_symbol", None),
                    "asset_address": getattr(transaction, "asset_address", None),
                }
                raw_out = self.detector.predict_raw(features, context=context)
                prediction = int(raw_out.get("prediction", 1))
                decision_score = float(raw_out.get("decision_score", 0.0))
                raw_risk_override = raw_out.get("risk_score")
                confidence_override = raw_out.get("confidence")

            base_risk = (
                int(max(0, min(100, round(float(raw_risk_override)))))
                if raw_risk_override is not None
                else self._convert_to_risk_score(decision_score)
            )
            risk_score = max(0, min(100, int(round(base_risk * traffic_sensitivity))))
            if raw_risk_override is None and prediction == 1:
                # Traffic-rate scaling must not push an unflagged ML inlier into Medium (>= 40).
                risk_score = min(risk_score, 39)

            value_available = transaction.value is not None
            tx_val = float(transaction.value) if value_available else 0.0
            historical_max = max(historical_values, default=0.0)

            if (
                value_available
                and tx_val <= 0.0
                and not watchlist_match
                and raw_risk_override is None
            ):
                # Routine explicit 0-value contract/system entries remain Low unless watchlisted.
                risk_score = min(risk_score, 25)
                prediction = 1
            else:
                # Positive (> 0) transfers and value=None entries use Isolation Forest scoring,
                # preserving only high-magnitude value outlier and watchlist safeguards.
                is_value_outlier = (
                    value_available
                    and tx_val >= 100.0
                    and (
                        features[0] >= 2.0
                        or (
                            len(historical_values) >= 5
                            and historical_max >= 1.0
                            and tx_val >= historical_max * 10
                        )
                    )
                )
                if is_value_outlier:
                    risk_score = max(risk_score, 80)

            if watchlist_match:
                risk_score = max(risk_score, 85)

            risk_score = max(0, min(100, int(risk_score)))

            confidence = (
                int(max(0, min(100, round(float(confidence_override)))))
                if confidence_override is not None
                else self._calculate_confidence(decision_score)
            )
            if watchlist_match:
                confidence = max(confidence, 90)

            severity = self._get_severity(risk_score)
            reason = self._generate_reason(
                features,
                risk_score,
                prediction,
                value_spike_ratio=value_spike_ratio,
                watchlist_match=watchlist_match,
                value_available=value_available,
                decision_score=decision_score,
            )
            inference_latency_ms = round(
                (time.perf_counter() - start_perf) * 1000.0, 3
            )

            return {
                "risk_score": risk_score,
                "confidence": confidence,
                "severity": severity,
                "reason": reason,
                "model_version": (
                    self.detector.model_version
                    if not custom_model_override
                    else self.model_version
                ),
                "prediction": (
                    "anomaly"
                    if (prediction == -1 or risk_score >= 40 or watchlist_match)
                    else "normal"
                ),
                "features": (
                    features.tolist() if hasattr(features, "tolist") else list(features)
                ),
                "inference_latency_ms": inference_latency_ms,
                "flagged_wallet_match": watchlist_match is not None,
                "traffic_sensitivity": traffic_sensitivity,
                "volume_comparison": volume_comparison,
            }

        except Exception as exc:  # noqa: BLE001
            logger.error("Error scoring transaction: %s", exc)
            res = self._fallback_score(transaction)
            res["inference_latency_ms"] = round(
                (time.perf_counter() - start_perf) * 1000.0, 3
            )
            return res

    def _convert_to_risk_score(self, decision_score: float) -> int:
        """Convert Isolation Forest decision score (0.0 boundary) to 0-100 risk score."""
        if decision_score >= 0.0:
            # Inliers (prediction == 1) remain in the Low tier [0, 35].
            inlier_ratio = min(1.0, decision_score / 0.25)
            risk = int(round(35.0 * (1.0 - inlier_ratio)))
            return max(0, min(35, risk))

        # Outliers (prediction == -1) map onto Medium..Critical [40, 100].
        outlier_ratio = min(1.0, abs(decision_score) / 0.35)
        risk = int(round(40.0 + 60.0 * outlier_ratio))
        return max(40, min(100, risk))

    def _calculate_confidence(self, decision_score: float) -> int:
        """Calculate confidence (50-100) based on decision score magnitude."""
        abs_score = abs(decision_score)
        confidence = int(min(abs_score / 0.3 * 100, 100))
        return max(50, confidence)

    def _get_severity(self, risk_score: int) -> str:
        """Determine canonical lowercase severity tier from 0-100 risk score."""
        return severity_from_score(risk_score)

    def _generate_reason(
        self,
        features: np.ndarray,
        risk_score: int,
        prediction: int,
        value_spike_ratio: Optional[float] = None,
        watchlist_match: Optional[Dict[str, str]] = None,
        value_available: bool = True,
        decision_score: Optional[float] = None,
    ) -> str:
        """
        Generate human-readable audit reasoning for the anomaly score.

        Uses continuous angle recovery via math.atan2(hour_sin, hour_cos) to avoid
        quadrant sign inversion and prioritizes flagged-wallet, volume-spike,
        temporal, and frequency signals up to 3 clauses.
        """
        if prediction == 1 and risk_score < 40 and not watchlist_match:
            if risk_score < 20:
                return "Transaction within normal parameters"
            return "Slightly elevated risk indicators detected"

        reasons = []

        if watchlist_match:
            role = watchlist_match.get("role", "wallet")
            base_reason = watchlist_match.get("reason") or "Flagged wallet interaction"
            reasons.append(f"{base_reason} ({role})")

        value_norm = float(features[0])
        freq_dev = float(features[1])

        effective_spike = (
            float(value_spike_ratio)
            if (value_spike_ratio is not None and value_spike_ratio > value_norm)
            else value_norm
        )

        # 1. Volume spike (only when volume was actually observed)
        if value_available:
            if value_norm > 1.5 or effective_spike >= 2.0:
                reasons.append(f"{effective_spike:.1f}x volume spike vs. baseline")
            elif value_norm >= 0.75 or effective_spike > 1.2:
                reasons.append("elevated transaction value")
        else:
            reasons.append("unverified transfer amount")

        # 2. Temporal pattern via continuous angle recovery (0..24h & Mon..Sun)
        hour_sin, hour_cos = float(features[2]), float(features[3])
        if abs(hour_sin) > 1e-9 or abs(hour_cos) > 1e-9:
            hour = (math.atan2(hour_sin, hour_cos) / (2.0 * math.pi) * 24.0) % 24.0
            if hour >= 23.0 or hour < 1.0:
                reasons.append("unusual late-night timing")
            elif 1.0 <= hour < 5.5:
                reasons.append("off-hours activity (early morning)")

        if len(features) >= 6:
            day_sin, day_cos = float(features[4]), float(features[5])
            if abs(day_sin) > 1e-9 or abs(day_cos) > 1e-9:
                weekday = int(round((math.atan2(day_sin, day_cos) / (2.0 * math.pi) * 7.0) % 7.0)) % 7
                if weekday >= 5:
                    reasons.append("unusual weekend activity")

        # 3. Sender cadence / novelty
        if freq_dev > 2.0:
            reasons.append(f"unusual transaction frequency ({freq_dev + 1.0:.1f}x baseline)")
        elif freq_dev > 0.5:
            reasons.append("moderately elevated activity")
        elif freq_dev <= -0.9:
            reasons.append("first-time or rare sender address")

        if not reasons:
            if decision_score is not None and (prediction == -1 or decision_score < 0):
                tier = severity_from_score(risk_score)
                threshold = int(SEVERITY_THRESHOLDS.get(tier, 40.0))
                return (
                    f"Unusual combination of amount, timing, and sender activity — "
                    f"Multivariate Isolation Forest outlier "
                    f"(decision={decision_score:.3f}, score={risk_score} >= {threshold})"
                )
            if risk_score >= 40:
                tier = severity_from_score(risk_score)
                threshold = int(SEVERITY_THRESHOLDS.get(tier, 40.0))
                return (
                    f"Transaction pattern diverges from recent network baseline "
                    f"(score={risk_score} >= {threshold})"
                )
            return "Multiple risk indicators detected"

        return "; ".join(reasons[:3])

    def _fallback_score(self, transaction) -> Dict[str, Any]:
        """Fallback scoring when model not available."""
        return {
            "risk_score": None,
            "confidence": 0,
            "severity": "low",
            "reason": "model_unavailable",
            "model_version": "fallback",
            "prediction": "unknown",
            "features": [],
            "model_unavailable": True,
        }

    def is_loaded(self) -> bool:
        """Check if detector or custom model is loaded and ready."""
        return self.model is not None or self.detector.is_loaded()

    def get_model_info(self) -> Dict[str, Any]:
        """Get model information and metadata."""
        return {
            "loaded": self.is_loaded(),
            "model_version": self.model_version,
            "detector_type": type(self.detector).__name__,
            "model_dir": self.model_dir,
            "feature_count": (
                self.feature_extractor.get_feature_count()
                if self.feature_extractor
                else 0
            ),
            "feature_names": (
                self.feature_extractor.get_feature_names()
                if self.feature_extractor
                else []
            ),
        }


# Singleton instance for easy import
_model_instance: Optional[AnomalyModel] = None


def get_model(model_dir: str = "backend/ml/models") -> AnomalyModel:
    """Get or create singleton model instance."""
    global _model_instance

    if _model_instance is None:
        _model_instance = AnomalyModel(model_dir)

    return _model_instance


def reload_model(model_dir: str = "backend/ml/models") -> AnomalyModel:
    """Force reload of model from disk."""
    global _model_instance
    _model_instance = AnomalyModel(model_dir)
    return _model_instance
