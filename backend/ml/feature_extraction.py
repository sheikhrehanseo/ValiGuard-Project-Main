"""
Feature extraction module for Isolation Forest anomaly detection.
Extracts feature vectors from Transaction objects for ML pipeline (FR-08).

Features extracted:
- Transaction value (normalized, strictly causal by event timestamp)
- Frequency deviation from rolling per-sender baseline (causal, deduplicated)
- Time-of-day/temporal patterns
"""

from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, List, Optional, Tuple
import numpy as np


def _utc_now_naive() -> datetime:
    """Return current UTC time as a naive datetime matching SQLAlchemy columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _as_naive_utc(ts: Optional[datetime]) -> datetime:
    """Normalize optional aware timestamps to naive UTC for consistent window arithmetic."""
    if ts is None:
        return _utc_now_naive()
    if getattr(ts, "tzinfo", None) is not None:
        return ts.astimezone(timezone.utc).replace(tzinfo=None)
    return ts


class FeatureExtractor:
    """
    Extracts feature vectors from transactions for anomaly detection.

    Maintains rolling baseline statistics for value and frequency calculations:
    - Excludes future timestamps (`ts <= timestamp`) in both volume and
      frequency baselines so historical/out-of-order scoring is strictly causal.
    - Deduplicates rolling updates by `tx_hash` so pending->confirmed re-scores
      count each logical transaction once.
    - Excludes unknown (`None`) values from `_value_history` so undecoded raw
      entries do not distort volume percentiles.
    """

    def __init__(
        self,
        rolling_window_hours: int = 24,
        history_size: int = 1000,
        normalization_percentile: float = 95.0,
    ):
        self.rolling_window_hours = rolling_window_hours
        self.history_size = history_size
        self.normalization_percentile = normalization_percentile

        # Rolling history: (timestamp, sender, value_or_none)
        self._history: deque = deque(maxlen=history_size)
        self._history_hashes: deque = deque(maxlen=history_size)
        # Numeric-only value history for percentile normalization (lockstep deques)
        self._value_history: deque = deque(maxlen=history_size)
        self._value_hashes: deque = deque(maxlen=history_size)
        self._value_timestamps: deque = deque(maxlen=history_size)
        # Positive-only value history (> 0) so routine 0-QIE calls never dilute real transfer scales
        self._positive_value_history: deque = deque(maxlen=history_size)
        self._positive_value_hashes: deque = deque(maxlen=history_size)
        self._positive_value_timestamps: deque = deque(maxlen=history_size)

    @staticmethod
    def _filter_prior_values(
        values: deque,
        hashes: deque,
        timestamps: deque,
        tx_hash: Optional[str] = None,
        as_of: Optional[datetime] = None,
    ) -> List[float]:
        cutoff = _as_naive_utc(as_of) if as_of is not None else None
        use_timestamps = cutoff is not None and len(timestamps) == len(values)
        if not tx_hash and not use_timestamps:
            return list(values)

        prior: List[float] = []
        if use_timestamps:
            for val, h, val_ts in zip(values, hashes, timestamps):
                if tx_hash and h == tx_hash:
                    continue
                if val_ts <= cutoff:
                    prior.append(val)
        else:
            for val, h in zip(values, hashes):
                if tx_hash and h == tx_hash:
                    continue
                prior.append(val)
        return prior

    def get_prior_values(
        self,
        tx_hash: Optional[str] = None,
        as_of: Optional[datetime] = None,
        positive_only: bool = False,
    ) -> List[float]:
        """Return historical numeric values at or before `as_of`, excluding `tx_hash`."""
        if positive_only:
            return self._filter_prior_values(
                self._positive_value_history,
                self._positive_value_hashes,
                self._positive_value_timestamps,
                tx_hash=tx_hash,
                as_of=as_of,
            )
        return self._filter_prior_values(
            self._value_history,
            self._value_hashes,
            self._value_timestamps,
            tx_hash=tx_hash,
            as_of=as_of,
        )

    def extract_features(
        self,
        transaction,
        historical_transactions: Optional[List] = None,
    ) -> np.ndarray:
        """
        Extract feature vector from a transaction.

        Returns:
            Feature vector as numpy array with shape (6,)
            [value_normalized, freq_deviation, hour_sin, hour_cos,
             day_sin, day_cos]
        """
        value_normalized = self._extract_value_feature(transaction)
        freq_deviation = self._extract_frequency_feature(
            transaction, historical_transactions
        )
        hour_sin, hour_cos, day_sin, day_cos = self._extract_temporal_features(
            transaction
        )

        self._update_history(transaction)

        return np.array([
            value_normalized,
            freq_deviation,
            hour_sin,
            hour_cos,
            day_sin,
            day_cos,
        ])

    def extract_batch(
        self,
        transactions: List,
        historical_transactions: Optional[List] = None,
    ) -> np.ndarray:
        """Extract features from multiple transactions."""
        features = []
        for tx in transactions:
            features.append(
                self.extract_features(tx, historical_transactions)
            )
        return np.array(features)

    def compute_value_spike_ratio(self, transaction, exclude_latest: bool = False) -> float:
        """
        Compute the unclipped ratio of the transaction's value relative to the
        causal historical baseline prior to including the current transaction.
        """
        if transaction.value is None:
            return 0.0
        value = float(transaction.value)
        if value <= 0:
            return 0.0

        tx_hash = getattr(transaction, "tx_hash", None)
        tx_ts = getattr(transaction, "timestamp", None)
        history_list = self.get_prior_values(tx_hash, as_of=tx_ts, positive_only=True)
        if exclude_latest and history_list and not tx_hash:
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
        Extract normalized transaction value against positive (> 0) transfer history.

        Returns:
            Normalized value in [0, 2.0] range (0.0 when value is None or <= 0).
        """
        if transaction.value is None:
            return 0.0
        value = float(transaction.value)
        if value <= 0.0:
            return 0.0

        prior_values = self.get_prior_values(
            getattr(transaction, "tx_hash", None),
            as_of=getattr(transaction, "timestamp", None),
            positive_only=True,
        )
        if len(prior_values) < 10:
            return min(np.log1p(max(value, 0.0)) / 20.0, 1.0)

        values = np.array(prior_values, dtype=float)
        cap = np.percentile(values, self.normalization_percentile)

        if cap <= 0:
            return 0.0

        return min(value / cap, 2.0)

    def _extract_frequency_feature(
        self,
        transaction,
        historical_transactions: Optional[List] = None,
    ) -> float:
        """
        Calculate frequency deviation relative to the sender's own rolling cadence.

        Only considers observations with `cutoff_time <= ts <= timestamp` and
        excludes the current `tx_hash` if it was already recorded (e.g., on
        pending -> confirmed re-scoring). Compares the sender's 5-minute window
        count against its own prior rate so steady high-volume system contracts
        are not falsely treated as anomalies.
        """
        sender = transaction.sender
        if not sender or sender == "unknown":
            return 0.0

        timestamp = _as_naive_utc(getattr(transaction, "timestamp", None))
        tx_hash = getattr(transaction, "tx_hash", None)

        if historical_transactions is not None:
            paired_history = [(entry, None) for entry in historical_transactions]
        else:
            paired_history = list(zip(self._history, self._history_hashes))

        if len(paired_history) < 5:
            return 0.0

        cutoff_time = timestamp - timedelta(hours=self.rolling_window_hours)
        window_entries = []
        for entry, entry_hash in paired_history:
            if tx_hash and entry_hash == tx_hash:
                continue
            ts, s = entry[0], entry[1]
            naive_ts = _as_naive_utc(ts)
            if cutoff_time <= naive_ts <= timestamp and s and s != "unknown":
                window_entries.append((naive_ts, s))

        recent_all = len(window_entries)
        if recent_all <= 0:
            return 0.0

        recent_sender = sum(1 for _, s in window_entries if s == sender)
        if recent_sender == 0:
            return -1.0

        burst_cutoff = timestamp - timedelta(minutes=5)
        short_sender_count = (
            sum(
                1
                for ts, s in window_entries
                if s == sender and burst_cutoff <= ts <= timestamp
            )
            + 1
        )
        prior_outside = [
            ts for ts, s in window_entries if s == sender and ts < burst_cutoff
        ]
        earliest_window = min(ts for ts, _ in window_entries)
        prior_minutes = (burst_cutoff - earliest_window).total_seconds() / 60.0
        if prior_outside and prior_minutes >= 5.0:
            self_expected_5m = max(len(prior_outside) / (prior_minutes / 5.0), 1.0)
        else:
            self_expected_5m = 1.0

        deviation = (float(short_sender_count) / self_expected_5m) - 1.0
        return float(min(max(deviation, -1.0), 10.0))

    def _extract_temporal_features(
        self, transaction
    ) -> Tuple[float, float, float, float]:
        """Extract cyclical sin/cos time features for hour of day and day of week."""
        timestamp = _as_naive_utc(getattr(transaction, "timestamp", None))

        hour = timestamp.hour + timestamp.minute / 60.0
        hour_rad = (hour / 24.0) * 2 * np.pi
        hour_sin = np.sin(hour_rad)
        hour_cos = np.cos(hour_rad)

        day = timestamp.weekday()
        day_rad = (day / 7.0) * 2 * np.pi
        day_sin = np.sin(day_rad)
        day_cos = np.cos(day_rad)

        return hour_sin, hour_cos, day_sin, day_cos

    @staticmethod
    def _upsert_value_deques(
        values: deque,
        hashes: deque,
        timestamps: deque,
        numeric_value: float,
        tx_hash: Optional[str],
        timestamp: datetime,
    ) -> None:
        if tx_hash:
            for v_idx, v_hash in enumerate(hashes):
                if v_hash == tx_hash:
                    values[v_idx] = numeric_value
                    if v_idx < len(timestamps):
                        timestamps[v_idx] = timestamp
                    return
        values.append(numeric_value)
        hashes.append(tx_hash)
        timestamps.append(timestamp)

    def _update_history(self, transaction) -> None:
        """Update rolling history once per logical tx_hash, omitting None values from _value_history."""
        timestamp = _as_naive_utc(getattr(transaction, "timestamp", None))
        sender = transaction.sender
        raw_value = transaction.value
        numeric_value = float(raw_value) if raw_value is not None else None
        tx_hash = getattr(transaction, "tx_hash", None)

        if tx_hash:
            # Update existing history slot in place instead of double-counting
            for idx, existing_hash in enumerate(self._history_hashes):
                if existing_hash == tx_hash:
                    prev_ts, prev_sender, prev_val = self._history[idx]
                    self._history[idx] = (
                        timestamp or prev_ts,
                        sender or prev_sender,
                        numeric_value if numeric_value is not None else prev_val,
                    )
                    if numeric_value is not None:
                        self._upsert_value_deques(
                            self._value_history,
                            self._value_hashes,
                            self._value_timestamps,
                            numeric_value,
                            tx_hash,
                            timestamp,
                        )
                        if numeric_value > 0:
                            self._upsert_value_deques(
                                self._positive_value_history,
                                self._positive_value_hashes,
                                self._positive_value_timestamps,
                                numeric_value,
                                tx_hash,
                                timestamp,
                            )
                    return

        self._history.append((timestamp, sender, numeric_value))
        self._history_hashes.append(tx_hash)

        if numeric_value is not None:
            self._value_history.append(numeric_value)
            self._value_hashes.append(tx_hash)
            self._value_timestamps.append(timestamp)
            if numeric_value > 0:
                self._positive_value_history.append(numeric_value)
                self._positive_value_hashes.append(tx_hash)
                self._positive_value_timestamps.append(timestamp)

    def reset(self) -> None:
        """Clear rolling history."""
        self._history.clear()
        self._history_hashes.clear()
        self._value_history.clear()
        self._value_hashes.clear()
        self._value_timestamps.clear()
        self._positive_value_history.clear()
        self._positive_value_hashes.clear()
        self._positive_value_timestamps.clear()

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
            "day_cos",
        ]