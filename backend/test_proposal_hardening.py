"""
Regression and proposal-hardening suite verifying all audit fixes against
ValiGuard_AI_Proposal.md (FR1-FR6, NFRs, and security hardening).
"""

import base64
from datetime import datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
import pytest

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))


def _load_launcher():
    spec = importlib.util.spec_from_file_location("launcher_hardening", ROOT_DIR / "start_project.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pb_varint(value: int) -> bytes:
    out = bytearray()
    while True:
        chunk = value & 0x7F
        value >>= 7
        if value:
            out.append(chunk | 0x80)
        else:
            out.append(chunk)
            return bytes(out)


def _pb_ld(field_num: int, payload: bytes) -> bytes:
    return _pb_varint((field_num << 3) | 2) + _pb_varint(len(payload)) + payload


# --- 1. Auth & Config Hardening ---

def test_jwt_secret_rejects_placeholder_and_fails_in_production(monkeypatch):
    from auth import jwt_auth

    jwt_auth.reset_jwt_secret_cache()
    monkeypatch.setenv("VALIGUARD_JWT_SECRET", "change-me")
    monkeypatch.delenv("FLASK_ENV", raising=False)
    monkeypatch.delenv("VALIGUARD_ENV", raising=False)

    dev_secret = jwt_auth.get_jwt_secret()
    assert dev_secret != "change-me"
    assert len(dev_secret) >= 32

    jwt_auth.reset_jwt_secret_cache()
    monkeypatch.setenv("FLASK_ENV", "production")
    with pytest.raises(RuntimeError):
        jwt_auth.get_jwt_secret()

    jwt_auth.reset_jwt_secret_cache()
    monkeypatch.setenv("VALIGUARD_JWT_SECRET", "a" * 32)
    assert jwt_auth.get_jwt_secret() == "a" * 32
    jwt_auth.reset_jwt_secret_cache()


def test_operator_allowlist_enforced_on_single_and_bulk_resolution(tmp_path, monkeypatch):
    import app as app_module
    from auth.jwt_auth import create_token
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import Alert, AlertType, SeverityLevel, Transaction, TransactionStatus

    database = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'op_guard.db'}"))
    database.init_db()
    monkeypatch.setattr(app_module, "db_manager", database)
    monkeypatch.setattr(app_module, "ingestion_worker", None)

    operator_wallet = "0x" + "a" * 40
    viewer_wallet = "0x" + "b" * 40
    monkeypatch.setenv("VALIGUARD_OPERATOR_WALLETS", operator_wallet)

    with database.get_session() as session:
        tx = Transaction(
            tx_hash="0xopguard1",
            value=1000.0,
            anomaly_score=85.0,
            is_flagged=True,
            status=TransactionStatus.CONFIRMED,
        )
        session.add(tx)
        session.flush()
        a1 = Alert(
            transaction_id=tx.id,
            alert_type=AlertType.ANOMALY,
            severity=SeverityLevel.CRITICAL,
            message="critical test",
        )
        a2 = Alert(
            transaction_id=tx.id,
            alert_type=AlertType.ANOMALY,
            severity=SeverityLevel.HIGH,
            message="high test",
        )
        session.add_all([a1, a2])
        session.flush()
        a1_id, a2_id = a1.id, a2.id

    client = app_module.app.test_client()
    viewer_headers = {"Authorization": "Bearer " + create_token(viewer_wallet)}
    op_headers = {"Authorization": "Bearer " + create_token(operator_wallet)}

    # /auth/me reflects operator role accurately
    assert client.get("/api/v1/auth/me", headers=viewer_headers).get_json()["data"]["is_operator"] is False
    assert client.get("/api/v1/auth/me", headers=op_headers).get_json()["data"]["is_operator"] is True

    # Non-operator is denied on both single and bulk resolve
    r_single_denied = client.patch(f"/api/v1/alerts/{a1_id}/resolve", headers=viewer_headers)
    assert r_single_denied.status_code == 403
    assert r_single_denied.get_json()["code"] == "OPERATOR_REQUIRED"

    r_bulk_denied = client.post(
        "/api/v1/alerts/resolve-bulk",
        json={"alert_ids": [a1_id, a2_id]},
        headers=viewer_headers,
    )
    assert r_bulk_denied.status_code == 403
    assert r_bulk_denied.get_json()["code"] == "OPERATOR_REQUIRED"

    # Operator succeeds on both
    assert client.patch(f"/api/v1/alerts/{a1_id}/resolve", headers=op_headers).status_code == 200
    assert client.post(
        "/api/v1/alerts/resolve-bulk",
        json={"alert_ids": [a2_id]},
        headers=op_headers,
    ).status_code == 200


def test_webhook_env_var_matches_env_example(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "WEBHOOK_URL", "")
    monkeypatch.setenv("VALIGUARD_ALERT_WEBHOOK_URL", "https://hooks.example.test/valiguard")
    assert app_module._get_webhook_url() == "https://hooks.example.test/valiguard"


def test_demo_mode_uses_isolated_database():
    launcher = _load_launcher()
    env = launcher.configure_environment(
        True,
        {
            "DATABASE_URL": "sqlite:///./valiguard.db",
            "DEMO_DATABASE_URL": "sqlite:///./valiguard_demo.db",
        },
    )
    assert env["DATABASE_URL"] == "sqlite:///./valiguard_demo.db"
    assert env["VALIGUARD_INGESTION_WORKER"] == "0"

    with pytest.raises(RuntimeError):
        launcher.configure_environment(
            True,
            {
                "DATABASE_URL": "sqlite:///./valiguard.db",
                "DEMO_DATABASE_URL": "sqlite:///./valiguard.db",
            },
        )


# --- 2. ML Causality, Deduplication, Unknown Values & Outage Recovery ---

def test_future_observations_do_not_corrupt_earlier_frequency_score():
    from ml.feature_extraction import FeatureExtractor

    extractor = FeatureExtractor()
    noon = datetime(2026, 11, 10, 12, 0, 0)
    for idx in range(6):
        extractor.extract_features(
            SimpleNamespace(
                tx_hash=f"0xnoon{idx}",
                sender="0xrepeat",
                value=50.0,
                timestamp=noon + timedelta(seconds=idx * 10),
            )
        )

    earlier_3am = datetime(2026, 11, 10, 3, 0, 0)
    features = extractor.extract_features(
        SimpleNamespace(
            tx_hash="0xearlier3am",
            sender="0xrepeat",
            value=50.0,
            timestamp=earlier_3am,
        )
    )
    # No observations exist at or before 3 AM, so frequency deviation must be 0.0 (not inflated by noon)
    assert features[1] == 0.0


def test_future_volume_observations_do_not_corrupt_earlier_score_and_explicit_fallback_reason():
    from ml.anomaly_model import AnomalyModel

    model = AnomalyModel(model_dir=str(BACKEND_DIR / "ml" / "models"))
    assert model.is_loaded()

    # 1. Seed 10 prior baseline observations of 100 QIE around 01:00
    base_early = datetime(2026, 11, 10, 1, 0, 0)
    for idx in range(10):
        model.score(
            SimpleNamespace(
                tx_hash=f"0xprior{idx}",
                sender=f"0xbase{idx}",
                receiver="0xvault",
                value=100.0,
                timestamp=base_early + timedelta(minutes=idx),
                asset_symbol="QIE",
                asset_address=None,
            )
        )

    # 2. Seed 10 FUTURE noon observations of 50,000 QIE at 12:00
    base_noon = datetime(2026, 11, 10, 12, 0, 0)
    for idx in range(10):
        model.score(
            SimpleNamespace(
                tx_hash=f"0xfuture{idx}",
                sender=f"0xwhale{idx}",
                receiver="0xvault",
                value=50000.0,
                timestamp=base_noon + timedelta(minutes=idx),
                asset_symbol="QIE",
                asset_address=None,
            )
        )

    # 3. Score an out-of-order 1,000 QIE transfer at 03:00 — future noon transfers must not dilute it
    early_spike = model.score(
        SimpleNamespace(
            tx_hash="0xspike0300",
            sender="0xattacker",
            receiver="0xvault",
            value=1000.0,
            timestamp=datetime(2026, 11, 10, 3, 0, 0),
            asset_symbol="QIE",
            asset_address=None,
        )
    )
    assert early_spike["risk_score"] >= 80
    assert early_spike["severity"] == "critical"
    assert "10.0x volume spike vs. baseline" in early_spike["reason"]

    # 4. Explicit decision-score fallback when no named feature threshold prints
    fallback_reason = model._generate_reason(
        features=np.array([0.5, 0.0, 0.0, -1.0, 0.0, 1.0]),
        risk_score=52,
        prediction=-1,
        value_spike_ratio=1.0,
        watchlist_match=None,
        value_available=True,
        decision_score=-0.02,
    )
    assert "decision=-0.020" in fallback_reason
    assert ">= 40" in fallback_reason
    assert "Multiple risk indicators detected" not in fallback_reason


def test_pending_and_confirmed_rescore_does_not_double_count_baseline():
    from ml.feature_extraction import FeatureExtractor

    extractor = FeatureExtractor()
    ts = datetime(2026, 11, 10, 14, 0, 0)
    tx_pending = SimpleNamespace(tx_hash="0xsamehash", sender="0xs1", value=120.0, timestamp=ts)
    tx_confirmed = SimpleNamespace(tx_hash="0xsamehash", sender="0xs1", value=120.0, timestamp=ts + timedelta(seconds=5))

    extractor.extract_features(tx_pending)
    extractor.extract_features(tx_confirmed)

    assert len(extractor._history) == 1
    assert len(extractor._value_history) == 1


def test_unknown_value_is_excluded_from_value_history_and_not_zero_suppressed():
    from ml.anomaly_model import AnomalyModel

    model = AnomalyModel(model_dir=str(BACKEND_DIR / "ml" / "models"))
    assert model.is_loaded()
    extractor = model._get_or_create_extractor("native:QIE")
    before_len = len(extractor._value_history)

    raw_tx = SimpleNamespace(
        tx_hash="0xrawunknown",
        sender=None,
        receiver=None,
        value=None,
        timestamp=datetime(2026, 11, 10, 3, 15, 0),
        asset_symbol="QIE",
        asset_address=None,
    )
    res = model.score(raw_tx)
    assert res["risk_score"] is not None
    # Unknown volume must NOT append 0.0 into _value_history
    assert len(extractor._value_history) == before_len


def test_initial_reason_preserved_and_unscored_recovered(tmp_path):
    from core.scoring import rescore_unscored_transactions, score_and_persist_transaction
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import Alert, AnomalyDetection, SeverityLevel, Transaction, TransactionStatus
    from test_mempool import UnavailableModel
    from test_scoring import ConfigurableModel

    db = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'recovery.db'}"))
    db.init_db()

    # 1. Persist transaction during model outage -> NULL anomaly_score
    with db.get_session() as session:
        score_and_persist_transaction(
            session=session,
            anomaly_model=UnavailableModel(),
            tx_hash="0xoutage1",
            source_chain="Ethereum",
            destination_chain="QIE",
            value=5000.0,
            sender="0xsender",
            receiver="0xreceiver",
            timestamp=datetime(2026, 11, 10, 12, 0, 0),
            status=TransactionStatus.PENDING,
        )

    # 2. Model recovers -> rescore_unscored_transactions backfills score and alert
    ready_model = ConfigurableModel(score_value=85.0, reason="12.0x volume spike vs. baseline")
    ready_model.is_loaded = lambda: True
    with db.get_session() as session:
        recovered = rescore_unscored_transactions(session=session, anomaly_model=ready_model)
        assert len(recovered) == 1
        tx = session.query(Transaction).filter_by(tx_hash="0xoutage1").one()
        assert tx.anomaly_score == 85.0
        assert tx.is_flagged is True

    # 3. Re-score below threshold auto-resolves while preserving trigger reason AND Critical tier
    ready_model.score_value = 15.0
    ready_model.reason = "Transaction within normal parameters"
    with db.get_session() as session:
        score_and_persist_transaction(
            session=session,
            anomaly_model=ready_model,
            tx_hash="0xoutage1",
            source_chain="Ethereum",
            destination_chain="QIE",
            value=5000.0,
            sender="0xsender",
            receiver="0xreceiver",
            timestamp=datetime(2026, 11, 10, 12, 1, 0),
            status=TransactionStatus.CONFIRMED,
        )
        det = session.query(AnomalyDetection).one()
        alt = session.query(Alert).one()
        assert det.features_used["initial_reason"] == "12.0x volume spike vs. baseline"
        assert "Original trigger: 12.0x volume spike vs. baseline" in alt.message
        assert alt.is_resolved is True
        assert alt.severity == SeverityLevel.CRITICAL


def test_alert_autoresolve_preserves_tier_and_captures_actual_trigger(tmp_path):
    """A 10 -> 85 -> 10 sequence archives a Critical alert with the 85 trigger, not the initial 10."""
    from core.scoring import score_and_persist_transaction
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import Alert, AnomalyDetection, SeverityLevel, TransactionStatus
    from test_scoring import ConfigurableModel

    db = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'tier_trigger.db'}"))
    db.init_db()

    model = ConfigurableModel(score_value=10.0, reason="Transaction within normal parameters")
    common = dict(
        tx_hash="0xseq10_85_10",
        source_chain="Ethereum",
        destination_chain="QIE",
        value=250.0,
        sender="0xsender",
        receiver="0xreceiver",
    )

    with db.get_session() as session:
        score_and_persist_transaction(
            session=session,
            anomaly_model=model,
            timestamp=datetime(2026, 11, 10, 10, 0, 0),
            status=TransactionStatus.PENDING,
            **common,
        )
        assert session.query(Alert).count() == 0

    model.score_value = 85.0
    model.reason = "10.0x volume spike vs. baseline"
    with db.get_session() as session:
        score_and_persist_transaction(
            session=session,
            anomaly_model=model,
            timestamp=datetime(2026, 11, 10, 10, 1, 0),
            status=TransactionStatus.PENDING,
            **common,
        )
        alt = session.query(Alert).one()
        assert alt.severity == SeverityLevel.CRITICAL
        assert alt.is_resolved is False

    model.score_value = 10.0
    model.reason = "Transaction within normal parameters"
    with db.get_session() as session:
        score_and_persist_transaction(
            session=session,
            anomaly_model=model,
            timestamp=datetime(2026, 11, 10, 10, 2, 0),
            status=TransactionStatus.CONFIRMED,
            **common,
        )
        det = session.query(AnomalyDetection).one()
        alt = session.query(Alert).one()
        assert alt.is_resolved is True
        assert alt.severity == SeverityLevel.CRITICAL
        assert det.features_used["alert_trigger_reason"] == "10.0x volume spike vs. baseline"
        assert det.features_used["initial_reason"] == "10.0x volume spike vs. baseline"
        assert "Original trigger: 10.0x volume spike vs. baseline" in alt.message


# --- 3. Honest Bridge Classification, Protobuf IBC, Foreign Denom, Checkpoints & Receipts ---

def test_plain_transfers_and_approvals_not_mislabeled_as_bridges(monkeypatch):
    from ingestion.worker import normalize_transaction

    bridge_addr = "0x" + "99" * 20
    monkeypatch.setenv("VALIGUARD_BRIDGE_CONTRACTS", bridge_addr)

    # Plain 1 QIE transfer
    plain_payment = normalize_transaction({
        "hash": "0xplain1",
        "from": "0x" + "11" * 20,
        "to": "0x" + "22" * 20,
        "value": hex(10**18),
        "input": "0x",
        "chainId": "0x7c6",  # 1990 (QIE)
        "blockNumber": "0x10",
    })
    assert plain_payment["source_chain"] == "QIE Native Transfer"
    assert "Bridge" not in plain_payment["source_chain"]

    # Standard ERC-20 approve()
    approval_tx = normalize_transaction({
        "hash": "0xapprove1",
        "from": "0x" + "11" * 20,
        "to": "0x" + "33" * 20,
        "value": "0x0",
        "input": "0x095ea7b3" + "0" * 128,
        "chainId": "0x7c6",
        "blockNumber": "0x11",
    })
    assert approval_tx["source_chain"] == "QIE ERC-20 Approval"
    assert "Bridge" not in approval_tx["source_chain"]

    # Verified bridge contract
    bridge_tx = normalize_transaction({
        "hash": "0xbridge1",
        "from": "0x" + "11" * 20,
        "to": bridge_addr,
        "value": hex(2 * 10**18),
        "input": "0x",
        "chainId": "0x7c6",
        "blockNumber": "0x12",
    })
    assert bridge_tx["source_chain"] == "QIE Bridge Contract"
    assert bridge_tx["bridge_address"] == bridge_addr


def test_cosmos_multimsg_detects_secondary_ibc_and_explorer_keeps_multiple_transfers(monkeypatch):
    from ingestion.worker import normalize_transaction
    from qie_node_manager import QIENodeManager

    # Cosmos tx with MsgSend first and MsgTransfer (IBC) second
    multi_msg_cosmos = {
        "hash": "0xmultimsg",
        "msgs": [
            {
                "@type": "/cosmos.bank.v1beta1.MsgSend",
                "from_address": "qie1fee",
                "to_address": "qie1collector",
                "amount": [{"amount": "1000", "denom": "uqie"}],
            },
            {
                "@type": "/ibc.applications.transfer.v1.MsgTransfer",
                "sender": "qie1bridger",
                "receiver": "cosmos1dest",
                "source_channel": "channel-7",
                "token": {"amount": "5000000", "denom": "uqie"},
            },
        ],
    }
    norm = normalize_transaction({"_raw_entry": json.dumps(multi_msg_cosmos)})
    assert norm["sender"] == "qie1bridger"
    assert norm["receiver"] == "cosmos1dest"
    assert norm["destination_chain"] == "IBC (channel-7)"
    assert pytest.approx(norm["value"], rel=1e-6) == 5.0

    # Explorer returning two token transfers sharing the same tx_hash
    transfers = [
        {
            "tx_hash": "0xsharedhash",
            "log_index": 2,
            "from": {"hash": "0x11"},
            "to": {"hash": "0x22"},
            "token": {"symbol": "USDC", "address_hash": "0xusdc", "decimals": 6},
            "total": {"value": "1000000", "decimals": 6},
            "block_number": 50,
        },
        {
            "tx_hash": "0xsharedhash",
            "log_index": 5,
            "from": {"hash": "0x22"},
            "to": {"hash": "0x33"},
            "token": {"symbol": "WETH", "address_hash": "0xweth", "decimals": 18},
            "total": {"value": str(2 * 10**18), "decimals": 18},
            "block_number": 50,
        },
    ]

    def fake_get(url, **kwargs):
        payload = {"items": transfers} if url.endswith("/token-transfers") else {"items": []}
        return SimpleNamespace(ok=True, json=lambda: payload)

    monkeypatch.setattr("qie_node_manager.requests.get", fake_get)
    results = QIENodeManager().get_explorer_recent_transactions(limit=10)
    assert len(results) == 2
    assert results[0]["hash"] == "0xsharedhash"
    assert results[1]["hash"] == "0xsharedhash#log5"


def _recv_packet(sender, relayer="qie1relayer"):
    data = {"amount": "1000000", "denom": "uatom", "receiver": "qie1recipient"}
    if sender:
        data["sender"] = sender
    packet = (
        _pb_ld(2, b"transfer") + _pb_ld(3, b"channel-5")
        + _pb_ld(4, b"transfer") + _pb_ld(5, b"channel-10")
        + _pb_ld(6, json.dumps(data).encode())
    )
    recv = _pb_ld(1, packet) + _pb_ld(5, relayer.encode())
    message = _pb_ld(1, b"/ibc.core.channel.v1.MsgRecvPacket") + _pb_ld(2, recv)
    return base64.b64encode(_pb_ld(1, _pb_ld(1, message))).decode()


@pytest.mark.parametrize("origin,expected", [("cosmos1origin", "cosmos1origin"), (None, "qie1relayer")])
def test_ibc_recv_packet_uses_original_sender_with_signer_fallback(origin, expected):
    from ingestion.worker import normalize_transaction

    tx = normalize_transaction({"_raw_entry": _recv_packet(origin)})
    assert (tx["sender"], tx["receiver"]) == (expected, "qie1recipient")
    assert (tx["source_chain"], tx["destination_chain"]) == ("IBC (channel-5)", "QIE")


def test_ibc_recv_packet_scores_watchlisted_origin_and_its_frequency(tmp_path):
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import AnomalyDetection
    from ingestion.worker import IngestionWorker
    from ml.anomaly_model import AnomalyModel

    db = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'recv.db'}"))
    db.init_db()
    model = AnomalyModel(str(BACKEND_DIR / "ml" / "models"))
    model.flag_address("cosmos1origin")
    ts = datetime(2026, 12, 9, 12)
    model.hydrate_from_transactions([
        SimpleNamespace(tx_hash=f"seed{i}", sender="qie1relayer", value=1000000,
                        timestamp=ts - timedelta(seconds=i), asset_address="cosmos:uatom")
        for i in range(1, 7)
    ])
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=db, anomaly_model=model)
    event = worker.process_raw_transaction({
        "_raw_entry": _recv_packet("cosmos1origin"), "timestamp": ts.isoformat(),
    })
    assert event["severity"] == "critical" and event["risk_score"] >= 85
    assert event["alert_id"] is not None
    with db.get_session() as session:
        features = session.query(AnomalyDetection).one().features_used
        assert features["flagged_wallet_match"] is True
        assert features["frequency_deviation"] == -1  # First transfer from this origin.
    db.engine.dispose()


def test_outbound_ibc_sender_remains_unchanged():
    from ingestion.worker import normalize_transaction

    msg = {"@type": "/ibc.applications.transfer.v1.MsgTransfer", "sender": "qie1origin",
           "signer": "qie1signer", "source_channel": "channel-3", "receiver": "cosmos1recipient"}
    tx = normalize_transaction({"_raw_entry": {"msgs": [msg]}})
    assert (tx["sender"], tx["destination_chain"]) == ("qie1origin", "IBC (channel-3)")


def test_protobuf_ibc_decode_foreign_denom_and_delayed_receipt_reconciliation(tmp_path):
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import Transaction, TransactionStatus
    from ingestion.worker import IngestionWorker, normalize_transaction
    from test_alert_thresholds import FixedScoreModel

    # 1. Wire-encoded Cosmos SDK protobuf Tx containing IBC MsgTransfer (5 QIE)
    coin_pb = _pb_ld(1, b"uqie") + _pb_ld(2, b"5000000")
    msg_pb = (
        _pb_ld(1, b"transfer")
        + _pb_ld(2, b"channel-0")
        + _pb_ld(3, coin_pb)
        + _pb_ld(4, b"qie1protosender")
        + _pb_ld(5, b"cosmos1protoreceiver")
    )
    any_pb = _pb_ld(1, b"/ibc.applications.transfer.v1.MsgTransfer") + _pb_ld(2, msg_pb)
    tx_pb = _pb_ld(1, _pb_ld(1, any_pb))
    b64_tx = base64.b64encode(tx_pb).decode("ascii")

    proto_norm = normalize_transaction({"_raw_entry": b64_tx})
    assert proto_norm["sender"] == "qie1protosender"
    assert proto_norm["receiver"] == "cosmos1protoreceiver"
    assert pytest.approx(proto_norm["value"], rel=1e-6) == 5.0
    assert proto_norm["asset_symbol"] == "QIE"
    assert proto_norm["source_chain"] == "QIE"
    assert proto_norm["destination_chain"] == "IBC (channel-0)"

    # 2. Foreign Cosmos denomination (uatom) must NOT be mislabeled as QIE
    foreign_ibc = {
        "hash": "0xuatomibc",
        "msgs": [{
            "@type": "/ibc.applications.transfer.v1.MsgTransfer",
            "sender": "qie1sender",
            "receiver": "cosmos1dest",
            "source_channel": "channel-2",
            "token": {"amount": "5000000", "denom": "uatom"},
        }],
    }
    foreign_norm = normalize_transaction({"_raw_entry": json.dumps(foreign_ibc)})
    assert foreign_norm["asset_symbol"] == "uatom"
    assert foreign_norm["asset_address"] == "cosmos:uatom"
    assert foreign_norm["value"] == 5000000.0

    # 3. Delayed EVM receipt reconciles after checkpoint advancement & restart
    db = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'delayed_receipt.db'}"))
    db.init_db()
    checkpoint_file = tmp_path / "delayed_cp.json"

    block_300 = {
        "found": True,
        "height": 300,
        "transactions": [{
            "hash": "0xdelayedreceipt1",
            "from": "0x" + "11" * 20,
            "to": "0x" + "22" * 20,
            "value": hex(10**18),
            "chainId": "0x7c6",
            "blockNumber": hex(300),
        }],
    }
    receipt_holder = {"value": None}
    node = SimpleNamespace(
        uses_tendermint_rpc=lambda: False,
        is_public_qie_gateway=lambda: False,
        get_evm_latest_block=lambda **_: block_300,
        get_evm_block_by_number=lambda h, **_: block_300,
        get_evm_transaction_receipt=lambda *args, **kwargs: receipt_holder["value"],
    )

    worker1 = IngestionWorker(
        node_manager=node,
        db_manager=db,
        anomaly_model=FixedScoreModel(),
        checkpoint_path=str(checkpoint_file),
    )
    worker1.mempool_enabled = False
    worker1.evm_rpc_enabled = True

    worker1.poll_once()  # missing receipt retry 1
    worker1.poll_once()  # missing receipt retry 2
    worker1.poll_once()  # retry 3 -> persisted pending, checkpoint advances to 300

    with db.get_session() as session:
        tx = session.query(Transaction).filter_by(tx_hash="0xdelayedreceipt1").one()
        assert tx.status == TransactionStatus.PENDING
    assert worker1._last_evm_block_height == 300

    # Receipt arrives after restart; block 300 is already past checkpoint
    receipt_holder["value"] = {"status": "0x1", "blockNumber": hex(300)}
    worker2 = IngestionWorker(
        node_manager=node,
        db_manager=db,
        anomaly_model=FixedScoreModel(),
        checkpoint_path=str(checkpoint_file),
    )
    worker2.mempool_enabled = False
    worker2.evm_rpc_enabled = True
    worker2.poll_once()

    with db.get_session() as session:
        tx = session.query(Transaction).filter_by(tx_hash="0xdelayedreceipt1").one()
        assert tx.status == TransactionStatus.CONFIRMED


def test_missing_receipts_stay_pending_and_checkpoints_resume_across_restarts(tmp_path):
    from database.db import DatabaseConfig, DatabaseManager
    from ingestion.worker import IngestionWorker
    from qie_node_manager import QIENodeManager
    from test_alert_thresholds import FixedScoreModel

    # 1. Distinguish empty vs unavailable EVM mempool
    nm = QIENodeManager(evm_rpc_url="http://localhost:8545")
    nm.evm_rpc_call = Mock(return_value=None)
    assert nm.get_evm_pending_transactions_status()["available"] is False
    nm.evm_rpc_call = Mock(side_effect=[{"transactions": []}, None])
    empty_status = nm.get_evm_pending_transactions_status()
    assert empty_status["available"] is True and empty_status["count"] == 0

    # 2. Missing receipts after max retries remain pending (never falsely confirmed)
    db = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'cp.db'}"))
    db.init_db()
    checkpoint_file = tmp_path / "checkpoint.json"

    def make_block(h):
        return {"found": True, "height": h, "transactions": [{"hash": f"0xblk{h}"}]}

    node = SimpleNamespace(
        get_evm_latest_block=lambda **_: make_block(200),
        get_evm_block_by_number=lambda h, **_: make_block(h),
        get_evm_transaction_receipt=lambda *args, **kwargs: None,
    )
    worker1 = IngestionWorker(
        node_manager=node,
        db_manager=db,
        anomaly_model=FixedScoreModel(),
        checkpoint_path=str(checkpoint_file),
    )
    assert list(worker1._fetch_evm_latest_block_txs()) == []  # retry 1
    assert list(worker1._fetch_evm_latest_block_txs()) == []  # retry 2
    yielded = list(worker1._fetch_evm_latest_block_txs())     # retry 3 -> pending
    assert len(yielded) == 1
    assert yielded[0]["status"] == "pending"
    assert checkpoint_file.exists()

    # 3. Fresh worker resumes from saved checkpoint (block 201..203) without skipping
    node_after_restart = SimpleNamespace(
        get_evm_latest_block=lambda **_: make_block(203),
        get_evm_block_by_number=lambda h, **_: make_block(h),
    )
    worker2 = IngestionWorker(
        node_manager=node_after_restart,
        db_manager=db,
        anomaly_model=FixedScoreModel(),
        checkpoint_path=str(checkpoint_file),
    )
    resumed_heights = [tx["height"] for tx in worker2._fetch_evm_latest_block_txs()]
    assert resumed_heights == [201, 202, 203]


# --- 4. Unscored Socket Events & FR1 Orchestration Honesty ---

def test_socket_emits_unscored_payload_with_delivery_timestamp(tmp_path):
    import app as app_module
    from auth.jwt_auth import create_token

    sock = app_module.socketio.test_client(
        app_module.app, auth={"token": create_token("0x" + "1" * 40)}
    )
    sock.get_received()
    app_module.socket_manager.emit_transaction({
        "tx_hash": "0xunscoredws",
        "anomaly_score": None,
        "model_unavailable": True,
        "status": "pending",
    })
    received = sock.get_received()
    assert [e["name"] for e in received] == ["new_transaction"]
    payload = received[0]["args"][0]
    assert payload["model_unavailable"] is True
    assert payload["severity"] is None
    assert isinstance(payload["emitted_at_ms"], int)


def test_fr1_docker_entrypoint_and_validator_registration_honesty(tmp_path):
    from qie_setup_manager import NodeConfig, QIESetupManager
    from qie_validator_manager import QIEValidatorManager, ValidatorConfig

    cfg = NodeConfig(qie_home=str(tmp_path / "home"))
    setup_mgr = QIESetupManager(cfg)
    dockerfile = tmp_path / "Dockerfile.qie"
    assert setup_mgr.generate_dockerfile(str(dockerfile))
    content = dockerfile.read_text(encoding="utf-8")
    assert "qied init" in content
    assert "qie-entrypoint.sh" in content
    assert "minimum-gas-prices" in content

    val_mgr = QIEValidatorManager(ValidatorConfig(qie_home=str(tmp_path / "val")))
    with patch.object(val_mgr, "get_validator_pubkey", return_value={"@type": "ed25519", "key": "abc"}), \
         patch.object(val_mgr, "create_validator_json", return_value=True), \
         patch.object(val_mgr, "register_validator", return_value=True), \
         patch.object(val_mgr, "verify_validator", return_value=None), \
         patch("qie_validator_manager.time.sleep", lambda *_: None):
        assert val_mgr.run_full_registration() is False


def test_self_hosted_setup_verifies_local_loopback_not_public_gateway(tmp_path):
    from qie_setup_manager import NodeConfig, QIESetupManager

    cfg = NodeConfig(
        rpc_endpoint="https://rpc.cosmos.directory/qie",
        evm_rpc_endpoint="https://rpc1mainnet.qie.digital",
        qie_home=str(tmp_path / "local_home"),
    )
    mgr = QIESetupManager(cfg)

    with patch.object(mgr, "generate_dockerfile", return_value=True), \
         patch.object(mgr, "generate_docker_compose", return_value=True), \
         patch.object(mgr, "start_node", return_value=True), \
         patch("qie_setup_manager.QIENodeManager") as mock_nm:
        mock_nm.return_value.wait_for_sync.return_value = {"synced": True, "height": 123}
        assert mgr.run_full_setup(target="docker", auto_start=True, wait_for_sync=True) is True
        docker_kwargs = mock_nm.call_args.kwargs
        assert docker_kwargs["rpc_url"] == "http://127.0.0.1:26657"
        assert docker_kwargs["evm_rpc_url"] == "http://127.0.0.1:8545"
        assert mgr.last_setup_report["rpc_url"] == "http://127.0.0.1:26657"

        assert mgr.run_full_setup(target="remote", wait_for_sync=True) is True
        remote_kwargs = mock_nm.call_args.kwargs
        assert remote_kwargs["rpc_url"] == "https://rpc.cosmos.directory/qie"


def test_positive_decision_inliers_stay_low_risk_even_during_traffic_burst(tmp_path):
    from ml.anomaly_model import AnomalyModel

    model = AnomalyModel(model_dir=str(BACKEND_DIR / "ml" / "models"))
    assert model.is_loaded()

    assert model._convert_to_risk_score(0.25) == 0
    assert model._convert_to_risk_score(0.08) < 40
    assert model._convert_to_risk_score(0.0) < 40
    assert 40 <= model._convert_to_risk_score(-0.02) < 60
    assert model._convert_to_risk_score(-0.25) >= 80

    # Replace detector output with a borderline positive inlier under burst sensitivity (1.15)
    model.detector = SimpleNamespace(
        model=None,
        model_version="inlier-test",
        is_loaded=lambda: True,
        get_metadata=lambda: {"normalization_percentile": 95.0},
        predict_raw=lambda _features, context=None: {
            "prediction": 1,
            "decision_score": 0.003,
        },
    )
    model._compute_traffic_sensitivity = lambda _ratio: 1.15

    res = model.score(
        SimpleNamespace(
            tx_hash="0xinlier_burst",
            sender=None,
            receiver=None,
            value=None,
            timestamp=datetime(2026, 11, 30, 4, 10, 0),
            asset_symbol="QIE",
            asset_address=None,
        )
    )
    assert res["risk_score"] < 40
    assert res["severity"] == "low"
    assert res["prediction"] == "normal"
    assert "Multivariate Isolation Forest outlier" not in res["reason"]

    # _generate_reason must never label a positive-decision inlier as an IF outlier
    inlier_reason = model._generate_reason(
        features=np.array([0.0, 0.0, 0.0, 1.0, 0.0, 1.0]),
        risk_score=45,
        prediction=1,
        value_available=False,
        decision_score=0.05,
    )
    assert "Multivariate Isolation Forest outlier" not in inlier_reason


def test_history_recent_sort_and_tendermint_tx_search_reconciliation(tmp_path, monkeypatch):
    import app as app_module
    from auth.jwt_auth import create_token
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import Transaction, TransactionStatus
    from ingestion.worker import IngestionWorker
    from test_alert_thresholds import FixedScoreModel

    db = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'recent_sort.db'}"))
    db.init_db()
    monkeypatch.setattr(app_module, "db_manager", db)
    monkeypatch.setattr(app_module, "ingestion_worker", None)

    # Older pending mempool tx has a newer block timestamp than a newly ingested catchup tx
    with db.get_session() as session:
        session.add_all([
            Transaction(
                tx_hash="0x" + "11" * 32,
                status=TransactionStatus.PENDING,
                anomaly_score=30.0,
                timestamp=datetime(2026, 11, 30, 10, 0, 0),
                created_at=datetime(2026, 11, 30, 10, 0, 0),
                updated_at=datetime(2026, 11, 30, 10, 0, 0),
            ),
            Transaction(
                tx_hash="0x" + "22" * 32,
                status=TransactionStatus.CONFIRMED,
                anomaly_score=20.0,
                timestamp=datetime(2026, 11, 30, 4, 0, 0),
                created_at=datetime(2026, 11, 30, 11, 0, 0),
                updated_at=datetime(2026, 11, 30, 11, 0, 0),
            ),
        ])

    client = app_module.app.test_client()
    headers = {"Authorization": "Bearer " + create_token("0x" + "a" * 40)}

    assert client.get("/api/v1/bridge/history?sort=invalid", headers=headers).status_code == 400

    ts_sorted = client.get("/api/v1/bridge/history?sort=timestamp", headers=headers).get_json()["data"]["transactions"]
    assert ts_sorted[0]["tx_hash"] == "0x" + "11" * 32

    recent_sorted = client.get("/api/v1/bridge/history?sort=recent", headers=headers).get_json()["data"]["transactions"]
    assert recent_sorted[0]["tx_hash"] == "0x" + "22" * 32

    # Tendermint tx_search fallback settles PENDING 0x tx when EVM receipt RPC is unavailable
    pending_hash = "0x" + "11" * 32
    def fake_rpc(method, params=None, timeout=3):
        if method == "tx_search":
            return {
                "txs": [{
                    "height": "12280500",
                    "tx_result": {
                        "code": 0,
                        "events": [{
                            "type": "ethereum_tx",
                            "attributes": [
                                {"key": "ethereumTxHash", "value": pending_hash},
                                {"key": "txGasUsed", "value": "21000"},
                            ],
                        }],
                    },
                }]
            }
        if method == "block":
            h = (params or {}).get("height") or "104"
            return {"block": {"header": {"height": str(h), "time": "2026-11-30T11:05:00Z"}, "data": {"txs": []}}}
        return {}

    node = SimpleNamespace(
        uses_tendermint_rpc=lambda: True,
        rpc_call=fake_rpc,
        get_evm_transaction_receipt=lambda *args, **kwargs: None,
    )
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=FixedScoreModel())
    worker.evm_rpc_enabled = False
    settled = worker.reconcile_pending_evm_receipts(limit=10)
    assert len(settled) == 1
    assert settled[0]["status"] == "confirmed"

    with db.get_session() as session:
        refreshed = session.query(Transaction).filter_by(tx_hash=pending_hash).one()
        assert refreshed.status == TransactionStatus.CONFIRMED

    # Parallel multi-block Tendermint catchup advances checkpoint strictly in order
    worker._last_tm_block_height = 100
    assert list(worker._fetch_latest_block_txs()) == []
    assert worker._last_tm_block_height == 104