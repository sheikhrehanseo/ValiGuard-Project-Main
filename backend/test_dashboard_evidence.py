"""Score-time evidence for the transaction drawer and per-movement alert list."""

from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from ingestion.worker import IngestionWorker
from ml.anomaly_model import AnomalyModel
from ml.feature_extraction import FeatureExtractor
from test_audit_regressions import context
from test_scoring import ConfigurableModel


@pytest.mark.parametrize("value,history,ratio,method", [
    (10, [], 1, None), (0, [2, 3], 0, None), (None, [2, 3], 0, None),
    (40, [1, 3, 7, 5], 10, "median"), (200, list(range(1, 12)), 20, "percentile"),
])
def test_volume_evidence_uses_the_same_reference_as_scoring(value, history, ratio, method):
    extractor = FeatureExtractor(normalization_percentile=90)
    actual, comparison = extractor.compare_volume(value, history)
    assert actual == ratio
    if method:
        assert comparison["method"] == method
        assert comparison["reference"] == value / ratio
        assert comparison["sample_count"] == len(history)
        assert comparison["ratio"] == ratio
    else:
        assert not comparison or comparison == {"sample_count": 0}


def test_exact_detail_uses_stored_causal_asset_baseline_and_matching_alerts(context):
    app, db, headers = context
    client = app.app.test_client()
    model = AnomalyModel(str(Path(__file__).parent / "ml" / "models"))
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=db, anomaly_model=model)
    now = datetime(2026, 12, 1, 3)
    token = "0x" + "33" * 20
    parent = "0x" + "12" * 32
    target = parent + "#log2"
    model.hydrate_from_transactions([
        SimpleNamespace(tx_hash=f"seed{i}", sender="user", value=10, asset_address=token,
                        timestamp=now - timedelta(minutes=i)) for i in range(1, 13)
    ] + [
        SimpleNamespace(tx_hash="future", sender="user", value=9000, asset_address=token,
                        timestamp=now + timedelta(days=1)),
        SimpleNamespace(tx_hash=target, sender="user", value=9000, asset_address=token, timestamp=now),
    ])
    base = dict(sender="user", receiver="beneficiary", timestamp=now.isoformat(), status="confirmed")
    worker.process_raw_transaction({**base, "hash": parent, "value": 50000})
    token_tx = dict(base, value=500, asset_symbol="USDC", asset_address=token)
    event = worker.process_raw_transaction({**token_tx, "hash": target, "log_index": 2})
    worker.process_raw_transaction({**token_tx, "hash": parent + "#log20", "log_index": 20})
    params = {"transaction_id": event["transaction_id"]}
    assert client.get("/api/v1/bridge/history", query_string=params).status_code == 401
    client.environ_base["HTTP_AUTHORIZATION"] = headers["Authorization"]
    history = client.get("/api/v1/bridge/history").json["data"]["transactions"]
    assert len(history) == 3 and all("features_used" not in row for row in history)
    detail, = client.get("/api/v1/bridge/history", query_string=params).json["data"]["transactions"]
    assert detail["tx_hash"] == target and detail["model_version"] == model.model_version
    features = detail["features_used"]
    assert features["token_log_index"] == 2
    assert features["flagged_wallet_match"] is False
    assert features["volume_comparison"] == {
        "sample_count": 12, "reference": 10, "ratio": 50, "method": "percentile",
        "percentile": model.feature_extractor.normalization_percentile,
    }
    alert, = client.get("/api/v1/alerts", query_string=params).json["data"]["alerts"]
    assert alert["tx_hash"] == target and alert["features_used"] == features
    for path in ("/api/v1/bridge/history", "/api/v1/alerts"):
        assert client.get(path + "?transaction_id=bad").status_code == 400
        assert client.get(path + "?transaction_id=999999").json["data"]["total"] == 0


def test_unscored_transaction_has_no_invented_evidence(context):
    app, db, headers = context
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=db,
                             anomaly_model=ConfigurableModel(model_unavailable=True))
    row = worker.process_raw_transaction({"hash": "no-score", "sender": "user", "value": 0})
    response = app.app.test_client().get("/api/v1/bridge/history", headers=headers,
                                        query_string={"transaction_id": row["transaction_id"]})
    item, = response.json["data"]["transactions"]
    assert item["anomaly_score"] is None and item["features_used"] == {}
    assert item["model_version"] is None and item["model_unavailable"]
