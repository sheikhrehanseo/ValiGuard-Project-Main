"""
Feature extraction module for Isolation Forest anomaly detection.
Extracts feature vectors from Transaction objects for ML pipeline (FR-08).

Features extracted:
- Transaction value (normalized)
- Frequency deviation from rolling per-sender baseline
- Time-of-day/temporal patterns
"""

from datetime import datetime, timedelta
from typing import Any, Iterable, List, Optional, Tuple
import numpy as np
from collections import deque


def _as_naive_utc(ts: Optional[datetime]) -> datetime:
    """Normalize optional aware timestamps to naive UTC for consistent window arithmetic."""
    if ts is None:
        return datetime.utcnow()
    if getattr(ts, "tzinfo", None) is not None:
        return ts.replace(tzinfo=None)
    return ts


class FeatureExtractor:
    """
    Extracts feature vectors from transactions for anomaly detection.
    
    Maintains rolling baseline statistics for value and frequency calculations.
    Thread-safe for single-threaded applications.
    """
    
    def __init__(
        self,
        rolling_window_hours: int = 24,
        history_size: int = 1000,
        normalization_percentile: float = 95.0
    ):
        """
        Initialize feature extractor.
        
        Args:
            rolling_window_hours: Time window for baseline calculation
            history_size: Max transactions to keep in rolling history
            normalization_percentile: Percentile for value normalization
        """
        self.rolling_window_hours = rolling_window_hours
        self.history_size = history_size
        self.normalization_percentile = normalization_percentile
        
        # Rolling history: (timestamp, sender, value)
        self._history: deque = deque(maxlen=history_size)
        self._value_history: deque = deque(maxlen=history_size)
    
    def extract_features(
        self,
        transaction,
        historical_transactions: Optional[List] = None
    ) -> np.ndarray:
        """
        Extract feature vector from a transaction.
        
        Args:
            transaction: Transaction model instance
            historical_transactions: Optional list of historical transactions
                                     for baseline calculation. If None, uses
                                     internal rolling history.
        
        Returns:
            Feature vector as numpy array with shape (6,)
            [value_normalized, freq_deviation, hour_sin, hour_cos,
             day_sin, day_cos]
        """
        # Value feature (capped at 2.0 for model stability)
        value_normalized = self._extract_value_feature(transaction)
        
        # Frequency feature (per-sender deviation & burst detection)
        freq_deviation = self._extract_frequency_feature(
            transaction, historical_transactions
        )
        
        # Temporal features
        hour_sin, hour_cos, day_sin, day_cos = self._extract_temporal_features(
            transaction
        )
        
        # Update rolling history
        self._update_history(transaction)
        
        return np.array([
            value_normalized,
            freq_deviation,
            hour_sin,
            hour_cos,
            day_sin,
            day_cos
        ])
    
    def extract_batch(
        self,
        transactions: List,
        historical_transactions: Optional[List] = None
    ) -> np.ndarray:
        """
        Extract features from multiple transactions.
        
        Args:
            transactions: List of Transaction instances
            historical_transactions: Historical data for baseline
        
        Returns:
            Feature matrix of shape (n_transactions, 6)
        """
        features = []
        for tx in transactions:
            features.append(
                self.extract_features(tx, historical_transactions)
            )
        return np.array(features)

    def compute_value_spike_ratio(self, transaction, exclude_latest: bool = False) -> float:
        """
        Compute the unclipped ratio of the transaction's value relative to the
        historical baseline prior to including the current transaction.

        Used by AnomalyModel to generate accurate human-readable spike
        explanations (e.g., '10.0x volume spike vs. baseline') while keeping
        the ML input feature capped at 2.0.
        """
        if transaction.value is None:
            return 0.0
        value = float(transaction.value)
        if value <= 0:
            return 0.0

        history_list = list(self._value_history)
        if exclude_latest and history_list:
            prior_values = [v for v in history_list[:-1] if v > 0]
        else:
            prior_values = [v for v in history_list if v > 0]

        if not prior_values:
            return 1.0

        values_arr = np.array(prior_values, dtype=float)
        if len(values_arr) >= 10:
            baseline_ref = float(np.percentile(values_arr, self.normalization_percentile))
        else:
            baseline_ref = float(np.median(values_arr))

        if baseline_ref <= 0:
            return 1.0

        return round(value / baseline_ref, 2)

    def compute_traffic_rate_ratio(
        self,
        timestamp: Optional[datetime] = None,
        short_window_minutes: int = 5,
    ) -> float:
        """Compare recent short-window traffic velocity against the 24h rolling baseline."""
        if len(self._history) < 10:
            return 1.0

        ts_now = _as_naive_utc(timestamp)
        cutoff_time = ts_now - timedelta(hours=self.rolling_window_hours)
        window_ts = [
            _as_naive_utc(ts)
            for ts, _, _ in self._history
            if cutoff_time <= _as_naive_utc(ts) <= ts_now
        ]
        if len(window_ts) < 5:
            return 1.0

        earliest = min(window_ts)
        span_minutes = max((ts_now - earliest).total_seconds() / 60.0, 60.0)
        span_minutes = min(span_minutes, float(self.rolling_window_hours * 60))
        slots = max(span_minutes / float(max(short_window_minutes, 1)), 1.0)
        baseline_per_slot = max(len(window_ts) / slots, 1.0)

        short_cutoff = ts_now - timedelta(minutes=max(short_window_minutes, 1))
        short_count = sum(1 for ts in window_ts if ts >= short_cutoff) + 1
        return round(float(short_count / baseline_per_slot), 3)

    def hydrate_from_transactions(self, transactions: Iterable[Any]) -> int:
        """Populate rolling history buffers from persisted transactions in chronological order."""
        count = 0
        for tx in transactions:
            self._update_history(tx)
            count += 1
        return count
    
    def _extract_value_feature(self, transaction) -> float:
        """
        Extract normalized transaction value.
        
        Uses rolling percentile-based normalization for robustness
        against outliers.
        
        Returns:
            Normalized value in [0, 2.0] range
        """
        # Unknown raw-entry volume is neutral for feature input only.
        if transaction.value is None:
            return 0.0
        value = float(transaction.value)
        
        if len(self._value_history) < 10:
            # Not enough history, use log scaling
            return min(np.log1p(value) / 20.0, 1.0)
        
        # Percentile-based normalization
        values = np.array(list(self._value_history))
        cap = np.percentile(values, self.normalization_percentile)
        
        if cap <= 0:
            return 0.0
        
        return min(value / cap, 2.0)  # Cap at 2.0 for outliers
    
    def _extract_frequency_feature(
        self,
        transaction,
        historical_transactions: Optional[List] = None
    ) -> float:
        """
        Calculate frequency deviation from the rolling per-sender baseline.
        
        Compares the sender's transaction count in the rolling window against
        the average transaction count per unique active sender.
        
        Returns:
            Deviation score in [-1.0, 10.0] where:
              -1.0 = first-time sender in window
               0.0 = at baseline per-sender rate (or insufficient history)
              >0.0 = sender frequency exceeds per-sender baseline (burst/flood)
        """
        sender = transaction.sender
        if not sender or sender == "unknown":
            return 0.0

        timestamp = _as_naive_utc(getattr(transaction, "timestamp", None))
        
        # Get relevant history
        if historical_transactions is not None:
            history = historical_transactions
        else:
            history = list(self._history)
        
        if len(history) < 5:
            return 0.0
        
        cutoff_time = timestamp - timedelta(hours=self.rolling_window_hours)
        window_entries = [
            (_as_naive_utc(ts), s) for ts, s, _ in history
            if _as_naive_utc(ts) >= cutoff_time and s and s != "unknown"
        ]
        recent_all = len(window_entries)
        if recent_all <= 0:
            return 0.0

        # Count how many times this sender has transacted in the window
        recent_sender = sum(1 for _, s in window_entries if s == sender)
        if recent_sender == 0:
            # First time seeing this sender in the rolling window
            return -1.0

        unique_senders = max(len({s for _, s in window_entries}), 1)
        sender_active_count = float(recent_sender + 1)

        # Short-window burst density (catches rapid floods even when one sender dominates traffic)
        burst_cutoff = timestamp - timedelta(minutes=5)
        short_sender_count = (
            sum(1 for ts, s in window_entries if s == sender and ts >= burst_cutoff) + 1
        )
        burst_deviation = float(short_sender_count - 1) if short_sender_count >= 4 else -1.0

        if unique_senders > 1:
            other_count = recent_all - recent_sender
            peer_avg = other_count / float(unique_senders - 1)
            peer_deviation = (sender_active_count / max(peer_avg, 1.0)) - 1.0
            deviation = max(peer_deviation, burst_deviation)
        else:
            # Solo sender in a quiet window: normal spacing stays <= 0; rapid 5-min burst triggers
            solo_expected = max(float(recent_all), 3.0)
            solo_deviation = (sender_active_count / solo_expected) - 1.0
            deviation = max(solo_deviation, burst_deviation)

        # Normalize to [-1.0, 10.0]
        return float(min(max(deviation, -1.0), 10.0))
    
    def _extract_temporal_features(
        self, transaction
    ) -> Tuple[float, float, float, float]:
        """
        Extract cyclical time features.
        
        Uses sin/cos encoding for hour of day and day of week to
        capture temporal patterns without discontinuity.
        
        Returns:
            Tuple of (hour_sin, hour_cos, day_sin, day_cos)
        """
        timestamp = _as_naive_utc(getattr(transaction, "timestamp", None))
        
        # Hour of day (0-23)
        hour = timestamp.hour + timestamp.minute / 60.0
        hour_rad = (hour / 24.0) * 2 * np.pi
        hour_sin = np.sin(hour_rad)
        hour_cos = np.cos(hour_rad)
        
        # Day of week (0-6)
        day = timestamp.weekday()
        day_rad = (day / 7.0) * 2 * np.pi
        day_sin = np.sin(day_rad)
        day_cos = np.cos(day_rad)
        
        return hour_sin, hour_cos, day_sin, day_cos
    
    def _update_history(self, transaction) -> None:
        """Update rolling history with new transaction."""
        timestamp = _as_naive_utc(getattr(transaction, "timestamp", None))
        sender = transaction.sender
        value = float(transaction.value) if transaction.value is not None else 0.0
        
        self._history.append((timestamp, sender, value))
        self._value_history.append(value)
    
    def reset(self) -> None:
        """Clear rolling history."""
        self._history.clear()
        self._value_history.clear()
    
    def get_feature_count(self) -> int:
        """Return number of features in the vector."""
        return 6
    
    def get_feature_names(self) -> List[str]:
        """Return names of features in order."""
        return [
            "value_normalized",
            "frequency_deviation",
            "hour_sin",
            "hour_cos",
            "day_sin",
            "day_cos"
        ]