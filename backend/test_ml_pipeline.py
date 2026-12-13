"""
Unit tests for ValiGuard AI ML pipeline (Task 5.2).
Tests feature_extraction, anomaly_model scoring, and edge cases.
"""

import pytest
import sys
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np


@dataclass
class MockTransaction:
    """Mock transaction for testing without database dependency."""
    value: float
    sender: str
    timestamp: datetime


# ===== FEATURE EXTRACTION TESTS =====

class TestFeatureExtractor:
    """Test FeatureExtractor class."""
    
    def test_extract_features_shape(self):
        """Test that extract_features returns correct shape (6,)."""
        from ml.feature_extraction import FeatureExtractor
        
        extractor = FeatureExtractor()
        tx = MockTransaction(
            value=1000.0,
            sender="0xabc123",
            timestamp=datetime.utcnow()
        )
        
        features = extractor.extract_features(tx)
        
        assert isinstance(features, np.ndarray)
        assert features.shape == (6,)
    
    def test_extract_batch_shape(self):
        """Test that extract_batch returns correct shape (n, 6)."""
        from ml.feature_extraction import FeatureExtractor
        
        extractor = FeatureExtractor()
        transactions = [
            MockTransaction(value=100.0, sender="0x1", timestamp=datetime.utcnow()),
            MockTransaction(value=200.0, sender="0x2", timestamp=datetime.utcnow()),
            MockTransaction(value=300.0, sender="0x3", timestamp=datetime.utcnow()),
        ]
        
        features = extractor.extract_batch(transactions)
        
        assert isinstance(features, np.ndarray)
        assert features.shape == (3, 6)
    
    def test_feature_names_count(self):
        """Test that get_feature_names returns 6 names."""
        from ml.feature_extraction import FeatureExtractor
        
        extractor = FeatureExtractor()
        names = extractor.get_feature_names()
        
        assert len(names) == 6
        assert "value_normalized" in names
        assert "frequency_deviation" in names
    
    def test_value_feature_range(self):
        """Test that value feature is normalized to reasonable range."""
        from ml.feature_extraction import FeatureExtractor
        
        extractor = FeatureExtractor()
        
        # Small value
        tx1 = MockTransaction(value=100.0, sender="0x1", timestamp=datetime.utcnow())
        features1 = extractor.extract_features(tx1)
        
        # Large value
        tx2 = MockTransaction(value=100000.0, sender="0x2", timestamp=datetime.utcnow())
        features2 = extractor.extract_features(tx2)
        
        # Value feature should be first element
        assert 0 <= features1[0] <= 2.0  # Normalized with cap
        assert 0 <= features2[0] <= 2.0
    
    def test_temporal_features_range(self):
        """Test that temporal features (sin/cos) are in valid range."""
        from ml.feature_extraction import FeatureExtractor
        
        extractor = FeatureExtractor()
        tx = MockTransaction(
            value=500.0,
            sender="0xabc",
            timestamp=datetime.utcnow()
        )
        
        features = extractor.extract_features(tx)
        
        # hour_sin, hour_cos, day_sin, day_cos (indices 2-5)
        for i in range(2, 6):
            assert -1.0 <= features[i] <= 1.0
    
    def test_rolling_history_updates(self):
        """Test that rolling history is updated after extraction."""
        from ml.feature_extraction import FeatureExtractor
        
        extractor = FeatureExtractor(history_size=100)
        
        for i in range(10):
            tx = MockTransaction(
                value=float(i * 100),
                sender=f"0x{i}",
                timestamp=datetime.utcnow()
            )
            extractor.extract_features(tx)
        
        # History should have 10 entries
        assert len(extractor._history) == 10
        assert len(extractor._value_history) == 10
    
    def test_history_size_limit(self):
        """Test that history respects max size limit."""
        from ml.feature_extraction import FeatureExtractor
        
        max_size = 50
        extractor = FeatureExtractor(history_size=max_size)
        
        for i in range(100):
            tx = MockTransaction(
                value=float(i),
                sender=f"0x{i}",
                timestamp=datetime.utcnow()
            )
            extractor.extract_features(tx)
        
        assert len(extractor._history) <= max_size
        assert len(extractor._value_history) <= max_size
    
    def test_reset_clears_history(self):
        """Test that reset() clears rolling history."""
        from ml.feature_extraction import FeatureExtractor
        
        extractor = FeatureExtractor()
        
        for i in range(10):
            tx = MockTransaction(
                value=float(i * 100),
                sender=f"0x{i}",
                timestamp=datetime.utcnow()
            )
            extractor.extract_features(tx)
        
        assert len(extractor._history) == 10
        
        extractor.reset()
        
        assert len(extractor._history) == 0
        assert len(extractor._value_history) == 0


# ===== ANOMALY MODEL SCORING TESTS =====

class TestAnomalyModelScoring:
    """Test AnomalyModel scoring behavior."""

    def test_single_transaction_scores_match_trained_forest(self):
        from ml.base_detector import IsolationForestDetector

        detector = IsolationForestDetector(str(Path(__file__).parent / "ml" / "models"))
        assert detector.load()
        rng = np.random.default_rng(42)
        rows = rng.uniform([0, -1, -1, -1, -1, -1], [2, 10, 1, 1, 1, 1], size=(256, 6))
        rows[0] = 0
        reference = detector.model.decision_function(rows)
        results = [detector.predict_raw(row) for row in rows]
        np.testing.assert_allclose([r["decision_score"] for r in results], reference, rtol=0, atol=1e-12)
        np.testing.assert_array_equal([r["prediction"] for r in results], detector.model.predict(rows))

    def test_forest_with_feature_subsampling_uses_standard_scoring(self, monkeypatch):
        import joblib
        from sklearn.ensemble import IsolationForest
        from ml.base_detector import IsolationForestDetector

        rows = np.random.default_rng(7).normal(size=(32, 6))
        model = IsolationForest(n_estimators=5, max_features=0.5, random_state=7).fit(rows)
        monkeypatch.setattr(joblib, "load", lambda path: model)
        detector = IsolationForestDetector(str(Path(__file__).parent / "ml" / "models"))
        assert detector.load()
        assert detector.predict_raw(rows[0])["decision_score"] == model.decision_function(rows[:1])[0]

    def test_inference_stays_under_100ms_with_full_history(self):
        from ml.anomaly_model import AnomalyModel

        model = AnomalyModel(str(Path(__file__).parent / "ml" / "models"), detector_name="isolation_forest")
        start = datetime(2026, 11, 15, 12)

        def transaction(index):
            tx = MockTransaction(50000 if index % 37 == 0 else 2 + index % 20,
                                 f"sender{index % 40}", start + timedelta(seconds=index))
            tx.tx_hash = f"0x{index:064x}"
            return tx

        assert model.hydrate_from_transactions(transaction(i) for i in range(1000)) == 1000
        for i in range(1000, 1256):
            tx = transaction(i)
            before = time.perf_counter()
            result = model.score(tx)
            elapsed_ms = (time.perf_counter() - before) * 1000
            assert result["risk_score"] is not None and not result.get("model_unavailable")
            assert result["inference_latency_ms"] < 100
            assert elapsed_ms < 100
    
    def test_score_returns_required_keys(self):
        """Test that score() returns all required keys."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        tx = MockTransaction(
            value=1000.0,
            sender="0xabc",
            timestamp=datetime.utcnow()
        )
        
        result = model.score(tx)
        
        assert "risk_score" in result
        assert "confidence" in result
        assert "severity" in result
        assert "reason" in result
        assert "model_version" in result
    
    def test_model_unavailable_has_no_score(self):
        """Unavailable models do not fabricate a risk score from value."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        # Test with various values
        test_cases = [
            (0.01, "tiny"),
            (100.0, "small"),
            (10000.0, "medium"),
            (1000000.0, "large"),
            (1e9, "huge"),
        ]
        
        for value, desc in test_cases:
            tx = MockTransaction(
                value=value,
                sender="0xtest",
                timestamp=datetime.utcnow()
            )
            result = model.score(tx)
            
            assert result["risk_score"] is None, desc
            assert result["model_unavailable"] is True
    
    def test_confidence_bounds(self):
        """Test that confidence is within 0-100."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        tx = MockTransaction(
            value=5000.0,
            sender="0xabc",
            timestamp=datetime.utcnow()
        )
        
        result = model.score(tx)
        
        assert 0 <= result["confidence"] <= 100
    
    def test_severity_valid_values(self):
        """Test that severity is one of the valid tiers."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        valid_severities = {"critical", "high", "medium", "low"}
        
        for _ in range(10):
            tx = MockTransaction(
                value=np.random.uniform(100, 50000),
                sender="0xtest",
                timestamp=datetime.utcnow()
            )
            result = model.score(tx)
            assert result["severity"] in valid_severities
    
    def test_reason_is_string(self):
        """Test that reason is a non-empty string."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        tx = MockTransaction(
            value=2500.0,
            sender="0xabc",
            timestamp=datetime.utcnow()
        )
        
        result = model.score(tx)
        
        assert isinstance(result["reason"], str)
        assert len(result["reason"]) > 0


# ===== SEVERITY BUCKETING TESTS =====

class TestSeverityBucketing:
    """Test severity tier assignment logic."""
    
    def test_critical_threshold(self):
        """Test that risk >= 80 produces critical severity."""
        from ml.anomaly_model import AnomalyModel
        from core.severity import SEVERITY_THRESHOLDS
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        # Classification thresholds come from the canonical severity module.
        assert SEVERITY_THRESHOLDS["critical"] == 80
        
        # Mock internal method
        test_cases = [80, 85, 99, 100]
        for score in test_cases:
            severity = model._get_severity(score)
            assert severity == "critical", f"Score {score} should be critical, got {severity}"
    
    def test_high_threshold(self):
        """Test that risk 60-79 produces high severity."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        test_cases = [60, 70, 79]
        for score in test_cases:
            severity = model._get_severity(score)
            assert severity == "high", f"Score {score} should be high, got {severity}"
    
    def test_medium_threshold(self):
        """Test that risk 40-59 produces medium severity."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        test_cases = [40, 50, 59]
        for score in test_cases:
            severity = model._get_severity(score)
            assert severity == "medium", f"Score {score} should be medium, got {severity}"
    
    def test_low_threshold(self):
        """Test that risk < 40 produces low severity."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        test_cases = [0, 25, 39]
        for score in test_cases:
            severity = model._get_severity(score)
            assert severity == "low", f"Score {score} should be low, got {severity}"
    
    def test_boundary_values(self):
        """Test exact boundary values between tiers."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        # Just below/above boundaries
        assert model._get_severity(79) == "high"
        assert model._get_severity(80) == "critical"
        assert model._get_severity(59) == "medium"
        assert model._get_severity(60) == "high"
        assert model._get_severity(39) == "low"
        assert model._get_severity(40) == "medium"


# ===== GRACEFUL NO-MODEL HANDLING TESTS =====

class TestNoModelHandling:
    """Test graceful behavior when model file doesn't exist."""
    
    def test_fallback_when_no_model_file(self):
        """Test that model falls back gracefully without crashing."""
        from ml.anomaly_model import AnomalyModel
        
        # Use a path that definitely doesn't exist
        model = AnomalyModel(model_dir="/nonexistent/model/path/12345")
        
        # Should not crash
        assert model is not None
        assert not model.is_loaded()
    
    def test_fallback_scoring_works(self):
        """Test that fallback scoring returns valid results."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="/nonexistent/path")
        tx = MockTransaction(
            value=5000.0,
            sender="0xabc",
            timestamp=datetime.utcnow()
        )
        
        result = model.score(tx)
        
        # Should still return valid structure
        assert "risk_score" in result
        assert "severity" in result
        assert "reason" in result
        assert result["model_version"] == "fallback"
    
    def test_fallback_version_indicates_fallback(self):
        """Test that model_version indicates fallback mode."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="/nonexistent/path")
        
        assert model.model_version in ["fallback", "untrained"]
    
    def test_fallback_does_not_use_value_heuristic(self):
        """Unavailable models produce the same explicit neutral result."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="/nonexistent/path")
        
        # Small value
        tx_small = MockTransaction(value=100.0, sender="0x1", timestamp=datetime.utcnow())
        result_small = model.score(tx_small)
        
        # Large value
        tx_large = MockTransaction(value=500000.0, sender="0x2", timestamp=datetime.utcnow())
        result_large = model.score(tx_large)
        
        assert result_small["risk_score"] is None
        assert result_large["risk_score"] is None
        assert result_small["reason"] == "model_unavailable"
        assert result_large["reason"] == "model_unavailable"
    
    def test_is_loaded_returns_false_without_model(self):
        """Test that is_loaded() returns False when model not loaded."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="/nonexistent/path")
        
        assert model.is_loaded() is False
    
    def test_get_model_info_without_model(self):
        """Test that get_model_info() works without loaded model."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="/nonexistent/path")
        info = model.get_model_info()
        
        assert "loaded" in info
        assert info["loaded"] is False
        assert "model_version" in info


# ===== REASON GENERATION TESTS =====

class TestReasonGeneration:
    """Test human-readable reason generation."""
    
    def test_reason_for_normal_transaction(self):
        """Test reason for a normal-looking transaction."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        # Create a transaction with normal value
        tx = MockTransaction(
            value=1000.0,
            sender="0xnormal",
            timestamp=datetime.utcnow()
        )
        
        result = model.score(tx)
        
        # Reason should be present and informative
        assert isinstance(result["reason"], str)
        assert len(result["reason"]) > 0
    
    def test_reason_for_suspicious_time(self):
        """Test reason includes timing info for odd hours."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        
        # Transaction at 3 AM
        tx = MockTransaction(
            value=1000.0,
            sender="0xabc",
            timestamp=datetime(2024, 1, 15, 3, 0, 0)  # 3 AM
        )
        
        result = model.score(tx)
        
        # Reason should exist (not checking specific content in fallback mode)
        assert isinstance(result["reason"], str)


# ===== INTEGRATION TESTS =====

class TestMLPipelineIntegration:
    """Integration tests for full ML pipeline."""
    
    def test_extractor_to_model_pipeline(self):
        """Test feature extraction followed by model scoring."""
        from ml.feature_extraction import FeatureExtractor
        from ml.anomaly_model import AnomalyModel
        
        extractor = FeatureExtractor()
        model = AnomalyModel(model_dir="nonexistent/path")
        
        tx = MockTransaction(
            value=5000.0,
            sender="0xtest",
            timestamp=datetime.utcnow()
        )
        
        # Extract features
        features = extractor.extract_features(tx)
        assert features.shape == (6,)
        
        # Score with model
        result = model.score(tx)
        assert "risk_score" in result
        assert result["risk_score"] is None
        assert result["model_unavailable"] is True
    
    def test_multiple_transactions_consistency(self):
        """Test scoring multiple transactions produces consistent types."""
        from ml.anomaly_model import AnomalyModel
        
        model = AnomalyModel(model_dir="nonexistent/path")
        valid_severities = {"critical", "high", "medium", "low"}
        
        for i in range(20):
            tx = MockTransaction(
                value=np.random.uniform(100, 100000),
                sender=f"0x{i:04x}",
                timestamp=datetime.utcnow() - timedelta(minutes=i)
            )
            
            result = model.score(tx)
            
            assert result["risk_score"] is None
            assert result["model_unavailable"] is True
            assert result["severity"] in valid_severities
            assert isinstance(result["reason"], str)

    def test_zero_value_history_does_not_dilute_positive_normalization(self):
        """Zero-value transactions must stay 0.0-normalized without collapsing >0 percentiles."""
        from ml.feature_extraction import FeatureExtractor

        extractor = FeatureExtractor(history_size=100)
        base_ts = datetime(2026, 11, 15, 10, 0, 0)

        for i in range(20):
            extractor.extract_features(
                MockTransaction(value=100.0, sender=f"0xpos{i}", timestamp=base_ts + timedelta(minutes=i))
            )
        for i in range(80):
            zero_feat = extractor.extract_features(
                MockTransaction(value=0.0, sender=f"0xzero{i % 2}", timestamp=base_ts + timedelta(minutes=20 + i))
            )
            assert zero_feat[0] == 0.0

        probe = extractor.extract_features(
            MockTransaction(value=100.0, sender="0xprobe", timestamp=base_ts + timedelta(minutes=105))
        )
        assert probe[0] == pytest.approx(1.0, abs=0.05)

    def test_steady_high_volume_contract_and_burst_frequency(self):
        """Steady contracts stay near baseline cadence while sudden sender floods spike."""
        from ml.feature_extraction import FeatureExtractor

        extractor = FeatureExtractor(history_size=500)
        base_ts = datetime(2026, 11, 15, 10, 0, 0)

        # Steady contract sends 1 tx every minute for 90 minutes (5 per 5m window)
        for minute in range(90):
            extractor.extract_features(
                MockTransaction(
                    value=0.0,
                    sender="0xsteadycontract",
                    timestamp=base_ts + timedelta(minutes=minute),
                )
            )
        steady_feat = extractor.extract_features(
            MockTransaction(
                value=0.0,
                sender="0xsteadycontract",
                timestamp=base_ts + timedelta(minutes=91),
            )
        )
        assert steady_feat[1] <= 1.0

        # Burst sender fires 8 rapid txs within 2 minutes after no prior burst cadence
        burst_feats = []
        for idx in range(8):
            feat = extractor.extract_features(
                MockTransaction(
                    value=50.0,
                    sender="0xburstattacker",
                    timestamp=base_ts + timedelta(minutes=92, seconds=idx * 15),
                )
            )
            burst_feats.append(feat[1])
        assert max(burst_feats) >= 2.0

    def test_zero_value_kept_low_unless_watchlisted(self, tmp_path):
        """Explicit value == 0.0 stays Low unless matched on watchlist; value=None still runs detector."""
        from types import SimpleNamespace
        from ml.anomaly_model import AnomalyModel
        from ml.watchlist import WalletWatchlist

        watchlist = WalletWatchlist(initial_addresses=["0xbad000000000000000000000000000000000bad"])
        model = AnomalyModel(model_dir=str(tmp_path), watchlist=watchlist)
        model.detector = SimpleNamespace(
            model=None,
            model_version="mock-if",
            is_loaded=lambda: True,
            get_metadata=lambda: {"normalization_percentile": 95.0},
            predict_raw=lambda _features, context=None: {
                "prediction": -1,
                "decision_score": -0.20,
            },
        )

        routine_zero = model.score(
            SimpleNamespace(
                tx_hash="0xzero_ok",
                sender="0xcontract",
                receiver="0xdst",
                value=0.0,
                timestamp=datetime(2026, 11, 15, 12, 0, 0),
                asset_symbol="QIE",
                asset_address=None,
            )
        )
        assert routine_zero["risk_score"] < 40
        assert routine_zero["severity"] == "low"
        assert routine_zero["prediction"] == "normal"

        flagged_zero = model.score(
            SimpleNamespace(
                tx_hash="0xzero_bad",
                sender="0xbad000000000000000000000000000000000bad",
                receiver="0xdst",
                value=0.0,
                timestamp=datetime(2026, 11, 15, 12, 1, 0),
                asset_symbol="QIE",
                asset_address=None,
            )
        )
        assert flagged_zero["risk_score"] >= 85
        assert flagged_zero["severity"] == "critical"

        unknown_val = model.score(
            SimpleNamespace(
                tx_hash="0xraw_none",
                sender=None,
                receiver=None,
                value=None,
                timestamp=datetime(2026, 11, 15, 12, 2, 0),
                asset_symbol="QIE",
                asset_address=None,
            )
        )
        assert unknown_val["risk_score"] >= 40
        assert unknown_val["prediction"] == "anomaly"

    def test_train_model_chronological_80_20_split(self, tmp_path, monkeypatch):
        """train_model.main supports --from-db chronological 80/20 splitting cleanly."""
        from database.db import DatabaseConfig, DatabaseManager
        from database.models import Transaction, TransactionStatus
        import ml.train_model as tm

        db_path = tmp_path / "split_test.db"
        db_url = f"sqlite:///{db_path.as_posix()}"
        db = DatabaseManager(DatabaseConfig(db_url=db_url))
        db.init_db()

        base_ts = datetime(2026, 11, 1, 8, 0, 0)
        with db.get_session() as session:
            for i in range(250):
                session.add(
                    Transaction(
                        tx_hash=f"0xsplit{i:04x}",
                        source_chain="QIE",
                        destination_chain="QIE",
                        value=0.0 if i % 5 else float(10 + (i % 50)),
                        asset_symbol="QIE",
                        sender=f"0xsender{i % 10}",
                        receiver="0xdst",
                        timestamp=base_ts + timedelta(minutes=i * 3),
                        status=TransactionStatus.CONFIRMED,
                        is_flagged=False,
                    )
                )
        db.engine.dispose()

        monkeypatch.setattr(tm, "_CURRENT_DIR", tmp_path)
        _model, _ext, metrics = tm.main([
            "--from-db",
            "--db-url",
            db_url,
            "--limit",
            "250",
            "--train-ratio",
            "0.8",
        ])

        assert metrics["split_mode"] == "chronological_80_20"
        assert metrics["train_samples"] == 200
        assert metrics["test_samples"] == 50
        assert metrics["total_normal"] == 50
        assert (tmp_path / "models" / "isolation_forest_latest.joblib").exists()
        assert (tmp_path / "models" / "metrics_latest.json").exists()

    def test_generate_reason_explains_weekend_novel_sender_and_high_value(self):
        """Weekend transfers, near-cap amounts, unseen senders, and raw amounts avoid bare fallback strings."""
        from ml.anomaly_model import AnomalyModel
        import math

        model = AnomalyModel(model_dir="nonexistent/path")

        # Saturday (weekday=5) + near-p95 value (0.9) + unseen sender (-1.0)
        sat_angle = (5.0 / 7.0) * 2.0 * math.pi
        noon_angle = (12.0 / 24.0) * 2.0 * math.pi
        sat_reason = model._generate_reason(
            features=np.array([
                0.9, -1.0,
                math.sin(noon_angle), math.cos(noon_angle),
                math.sin(sat_angle), math.cos(sat_angle),
            ]),
            risk_score=49,
            prediction=-1,
            value_spike_ratio=0.9,
            watchlist_match=None,
            value_available=True,
            decision_score=-0.058,
        )
        assert "elevated transaction value" in sat_reason
        assert "unusual weekend activity" in sat_reason
        assert "first-time or rare sender address" in sat_reason
        assert "decision=" not in sat_reason

        raw_reason = model._generate_reason(
            features=np.array([0.0, 0.0, math.sin(noon_angle), math.cos(noon_angle), 0.0, 1.0]),
            risk_score=45,
            prediction=-1,
            value_spike_ratio=0.0,
            watchlist_match=None,
            value_available=False,
            decision_score=-0.03,
        )
        assert "unverified transfer amount" in raw_reason
        assert "decision=" not in raw_reason


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
