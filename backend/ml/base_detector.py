"""Swappable ML detector abstraction and registry for ValiGuard AI.

Provides a unified detector contract so unsupervised models (such as the
default Isolation Forest) can be swapped via configuration or registry
registration for future algorithms (e.g., Graph Neural Networks).
"""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Sequence, Type

import numpy as np

logger = logging.getLogger(__name__)

try:
    import joblib

    JOBLIB_AVAILABLE = True
except ImportError:
    joblib = None  # type: ignore[assignment]
    JOBLIB_AVAILABLE = False
    logger.warning("joblib not available; persisted detector loading disabled")


class BaseAnomalyDetector(ABC):
    """Abstract interface for swappable anomaly detection models."""

    @property
    @abstractmethod
    def model_version(self) -> str:
        """Return version or training identifier for the loaded detector."""

    @abstractmethod
    def load(self) -> bool:
        """Load model weights/artifacts and return True when ready."""

    @abstractmethod
    def is_loaded(self) -> bool:
        """Return True if the detector is initialized and ready for inference."""

    @abstractmethod
    def predict_raw(
        self,
        features: Sequence[float] | np.ndarray,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Run inference for a single transaction feature vector.

        Returns a dictionary containing:
            - prediction: 1 (normal) or -1 (anomaly)
            - decision_score: continuous score (negative = more anomalous)
            - risk_score (optional): normalized 0-100 risk override
            - confidence (optional): normalized 0-100 confidence override
        """

    @abstractmethod
    def get_metadata(self) -> Dict[str, Any]:
        """Return model metadata dictionary (e.g. normalization_percentile)."""


class IsolationForestDetector(BaseAnomalyDetector):
    """Scikit-learn Isolation Forest detector loaded from joblib artifacts."""

    def __init__(self, model_dir: str = "backend/ml/models") -> None:
        self.model_dir = model_dir
        self.model: Optional[Any] = None
        self._single_row = None
        self._model_version: str = "untrained"
        self._metadata: Dict[str, Any] = {}

    @property
    def model_version(self) -> str:
        return self._model_version

    def _resolve_model_path(self) -> Optional[str]:
        latest_path = os.path.join(self.model_dir, "isolation_forest_latest.joblib")
        if os.path.exists(latest_path):
            return latest_path
        if os.path.exists(self.model_dir):
            candidates = sorted(
                (
                    f
                    for f in os.listdir(self.model_dir)
                    if f.startswith("isolation_forest_")
                    and f.endswith(".joblib")
                    and f != "isolation_forest_latest.joblib"
                ),
                reverse=True,
            )
            if candidates:
                return os.path.join(self.model_dir, candidates[0])
        return None

    def load(self) -> bool:
        self._single_row = None
        if not JOBLIB_AVAILABLE:
            self.model = None
            self._model_version = "fallback"
            return False

        model_path = self._resolve_model_path()
        if not model_path or not os.path.exists(model_path):
            logger.warning(
                "No trained Isolation Forest artifact found in %s. "
                "Run train_model.py first. Scoring will report model_unavailable.",
                self.model_dir,
            )
            self.model = None
            self._model_version = "fallback"
            self._metadata = {}
            return False

        try:
            loaded_data = joblib.load(model_path)
            if isinstance(loaded_data, dict):
                self.model = loaded_data.get("model")
                self._metadata = dict(loaded_data)
                self._model_version = str(loaded_data.get("trained_at", "unknown"))
            else:
                self.model = loaded_data
                self._metadata = {}
                self._model_version = "unknown"

            # Force single-threaded execution for predictable <100ms per-tx inference.
            if self.model is not None and hasattr(self.model, "n_jobs"):
                self.model.n_jobs = 1
            self._single_row = self._prepare_single_row(self.model)

            logger.info("Model loaded successfully from %s", model_path)
            logger.info("Model version: %s", self._model_version)
            return self.model is not None
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to load model from %s: %s", model_path, exc)
            self.model = None
            self._model_version = "fallback"
            self._metadata = {}
            return False

    def is_loaded(self) -> bool:
        return self.model is not None

    @staticmethod
    def _prepare_single_row(model):
        """Cache sklearn's fitted leaf depths for repeated one-transaction calls."""
        try:
            from sklearn.ensemble import IsolationForest
            from sklearn.ensemble._iforest import _average_path_length

            if (type(model) is not IsolationForest or model.max_samples_ <= 1
                    or model._max_features != model.n_features_in_):
                return None
            # Same path lengths, normalization and tree order as _compute_score_samples.
            # Only the leaf lookup depends on the incoming transaction.
            trees = tuple(
                (tree.tree_.apply, model._decision_path_lengths[i] + model._average_path_length_per_tree[i] - 1.0)
                for i, tree in enumerate(model.estimators_)
            )
            denominator = len(trees) * _average_path_length([model.max_samples_])
        except (ImportError, AttributeError):
            # Other sklearn versions may not expose the fitted depth arrays.
            return None
        return model, trees, denominator

    def predict_raw(
        self,
        features: Sequence[float] | np.ndarray,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if self.model is None:
            raise RuntimeError("IsolationForestDetector is not loaded")

        cache = self._single_row
        if cache is not None and cache[0] is self.model:
            _, trees, denominator = cache
            # Check shape and type once before using sklearn's unchecked tree traversal.
            row = np.asarray(features, dtype=np.float32, order="C")
            if row.shape != (self.model.n_features_in_,) or not np.isfinite(row).all():
                raise ValueError("Expected one finite feature vector matching the trained forest")
            row = row[None, :]
            depth = sum(lengths[apply(row)[0]] for apply, lengths in trees)
            decision_score = float(-(2 ** (-depth / denominator))[0] - self.model.offset_)
        else:
            decision_score = float(self.model.decision_function([features])[0])
        prediction = -1 if decision_score < 0 else 1
        return {
            "prediction": prediction,
            "decision_score": decision_score,
        }

    def get_metadata(self) -> Dict[str, Any]:
        return dict(self._metadata)


class GraphDetectorAdapter(BaseAnomalyDetector):
    """Adapter contract for future Graph Neural Network (GNN) detectors.

    Expects optional graph neighborhood context in `predict_raw(features, context)`:
        - `context["sender"]`: source address node ID
        - `context["receiver"]`: destination address node ID
        - `context["graph"]` / `context["edge_index"]`: optional subgraph snapshot

    Custom GNN implementations should subclass `GraphDetectorAdapter` or register
    under `"gnn"` via `register_detector("gnn", CustomGNNDetector)` and set
    `VALIGUARD_ML_DETECTOR=gnn`.
    """

    def __init__(self, model_dir: str = "backend/ml/models") -> None:
        self.model_dir = model_dir
        self._loaded = False
        self._model_version = "gnn-stub"
        self._metadata: Dict[str, Any] = {
            "detector_type": "gnn_adapter",
            "normalization_percentile": 95.0,
        }

    @property
    def model_version(self) -> str:
        return self._model_version

    def load(self) -> bool:
        weights_path = os.getenv("VALIGUARD_GNN_MODEL_PATH") or os.path.join(
            self.model_dir, "gnn_latest.pt"
        )
        if weights_path and os.path.exists(weights_path):
            self._metadata["weights_path"] = weights_path
        # Stub adapter stays unloaded unless overridden by a concrete GNN backend.
        self._loaded = False
        return False

    def is_loaded(self) -> bool:
        return self._loaded

    def predict_raw(
        self,
        features: Sequence[float] | np.ndarray,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError(
            "GraphDetectorAdapter is a swappable contract stub; load a trained "
            "GNN subclass registered under 'gnn' to serve graph inference."
        )

    def get_metadata(self) -> Dict[str, Any]:
        return dict(self._metadata)


_DETECTOR_REGISTRY: Dict[str, Type[BaseAnomalyDetector]] = {
    "isolation_forest": IsolationForestDetector,
    "gnn": GraphDetectorAdapter,
}


def register_detector(name: str, detector_cls: Type[BaseAnomalyDetector]) -> None:
    """Register a custom BaseAnomalyDetector implementation under `name`."""
    normalized = name.strip().lower()
    if not normalized:
        raise ValueError("Detector name must be non-empty")
    if not issubclass(detector_cls, BaseAnomalyDetector):
        raise TypeError("detector_cls must subclass BaseAnomalyDetector")
    _DETECTOR_REGISTRY[normalized] = detector_cls


def get_registered_detectors() -> Dict[str, Type[BaseAnomalyDetector]]:
    """Return a shallow copy of the registered detector mapping."""
    return dict(_DETECTOR_REGISTRY)


def create_detector(
    name: Optional[str] = None,
    model_dir: str = "backend/ml/models",
    **kwargs: Any,
) -> BaseAnomalyDetector:
    """Instantiate a registered anomaly detector (configured via VALIGUARD_ML_DETECTOR)."""
    selected = (name or os.getenv("VALIGUARD_ML_DETECTOR") or "isolation_forest").strip().lower()
    detector_cls = _DETECTOR_REGISTRY.get(selected)
    if detector_cls is None:
        available = ", ".join(sorted(_DETECTOR_REGISTRY))
        raise ValueError(
            f"Unknown ML detector '{selected}'. Registered detectors: {available}"
        )
    return detector_cls(model_dir=model_dir, **kwargs)
