"""Behavioral regressions from the live-dashboard review."""

from datetime import datetime
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text

from auth.jwt_auth import create_token
from database import DatabaseConfig, DatabaseManager, Transaction, TransactionStatus
from ingestion.worker import IngestionWorker
from qie_node_manager import QIENodeManager
from test_alert_thresholds import FixedScoreModel
from test_mempool import UnavailableModel


@pytest.fixture
def context(tmp_path, monkeypatch):
    import app
    db = DatabaseManager(DatabaseConfig(f"sqlite:///{tmp_path / 'review.db'}"))
    db.init_db()
    monkeypatch.setattr(app, "db_manager", db)
    monkeypatch.setattr(app, "ingestion_worker", None)
    monkeypatch.setattr(app, "anomaly_model", FixedScoreModel())
    headers = {"Authorization": "Bearer " + create_token("0x" + "2" * 40)}
    return app, db, headers


def test_anonymous_writes_and_socket_are_rejected(context):
    app, db, _ = context
    for path in ("anomaly-score", "validate-cross-chain"):
        assert app.app.test_client().post("/api/v1/bridge/" + path, json={}).status_code == 401
    socket = app.socketio.test_client(app.app)
    assert not socket.is_connected()
    with db.get_session() as session:
        assert session.query(Transaction).count() == 0


def test_http_cannot_overwrite_existing_transaction(context):
    app, db, headers = context
    with db.get_session() as session:
        session.add(Transaction(tx_hash="stored", value=500000, anomaly_score=95,
                                is_flagged=True, status=TransactionStatus.CONFIRMED))
    response = app.app.test_client().post("/api/v1/bridge/anomaly-score",
        json={"transaction_hash": "stored", "amount": 1}, headers=headers)
    assert response.status_code == 409
    with db.get_session() as session:
        tx = session.query(Transaction).one()
        assert (tx.value, tx.anomaly_score, tx.is_flagged, tx.status) == (
            500000, 95, True, TransactionStatus.CONFIRMED)


def test_missing_model_does_not_validate_transaction(context, monkeypatch):
    app, db, headers = context
    monkeypatch.setattr(app, "anomaly_model", UnavailableModel())
    response = app.app.test_client().post("/api/v1/bridge/validate-cross-chain", headers=headers,
        json={"transaction_hash": "unscored", "amount": 100, "source_chain": "QIE", "dest_chain": "Ethereum"})
    assert response.status_code == 503
    assert response.get_json()["data"]["valid"] is None
    assert response.get_json()["data"]["model_available"] is False
    with db.get_session() as session:
        assert session.query(Transaction).one().status == TransactionStatus.PENDING


def test_pending_can_become_failed_without_duplicates(context):
    _, db, _ = context
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=db, anomaly_model=FixedScoreModel())
    tx = {"hash": "reverted", "sender": "sender", "value": 1}
    worker.process_raw_transaction({**tx, "status": "pending"})
    result = worker.process_raw_transaction({**tx, "status": "failed", "height": 1})
    assert result["status"] == "failed"
    assert worker.process_raw_transaction({**tx, "status": "pending"}) is None
    with db.get_session() as session:
        assert session.query(Transaction).one().status == TransactionStatus.FAILED


def test_backfill_retries_missing_block_and_advances_after_consumption(context):
    _, db, _ = context
    def block(height):
        return {"found": True, "height": height, "transactions": [{"hash": str(height)}]}
    node = SimpleNamespace(get_evm_latest_block=lambda **_: block(110),
                           get_evm_block_by_number=Mock(side_effect=lambda h, **_: block(h)))
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=FixedScoreModel())
    worker._last_evm_block_height = 100
    stream = worker._fetch_evm_latest_block_txs()
    assert next(stream)["height"] == 101
    assert worker._last_evm_block_height == 100  # No checkpoint before caller commits.
    stream.close()
    node.get_evm_block_by_number.side_effect = lambda h, **_: {"found": False} if h == 103 else block(h)
    assert [tx["height"] for tx in worker._fetch_evm_latest_block_txs()] == [101, 102]
    assert worker._last_evm_block_height == 102
    node.get_evm_block_by_number.side_effect = lambda h, **_: block(h)
    assert [tx["height"] for tx in worker._fetch_evm_latest_block_txs()] == list(range(103, 111))


def test_populated_legacy_migration_converts_empty_addresses():
    versions = Path(__file__).parent / "database" / "versions"
    def load(filename):
        spec = importlib.util.spec_from_file_location("migration_test", versions / filename)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    initial = load("20260928_73004a4a6ea8_initial_schema.py")
    nullable = load("20260930_b2c3d4e5f6a7_raw_entry_nullable.py")
    with create_engine("sqlite:///:memory:").begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            initial.upgrade()
            connection.execute(text("INSERT INTO bridges (id,address,chain_name,status,created_at) VALUES (1,'bridge','QIE','ACTIVE',CURRENT_TIMESTAMP)"))
            connection.execute(text("INSERT INTO transactions (tx_hash,bridge_id,source_chain,destination_chain,value,sender,receiver,timestamp,status,created_at) VALUES ('raw',1,'QIE','QIE',0,'','',CURRENT_TIMESTAMP,'PENDING',CURRENT_TIMESTAMP)"))
            nullable.upgrade()
            assert connection.execute(text("SELECT sender,receiver FROM transactions")).one() == (None, None)


def test_token_volume_is_excluded_from_native_total(context):
    app, db, headers = context
    with db.get_session() as session:
        session.add_all([
            Transaction(tx_hash="native", value=2, asset_symbol="QIE", source_chain="QIE"),
            Transaction(tx_hash="token", value=100, asset_symbol="USDC", asset_address="0xtoken", source_chain="USDC"),
        ])
    response = app.app.test_client().get("/api/v1/analytics/daily-stats", headers=headers)
    data = response.get_json()["data"]
    assert data["total_volume"] == 2
    assert data["total_transactions"] == 2
    token_route = next(route for route in data["bridge_routes"] if route["chain"] == "USDC")
    assert token_route["volume"] == 0
    assert token_route["asset_volumes"][0]["volume"] == 100


def test_bridge_liquidity_counts_settlement_once_in_history_and_routes(context):
    app, db, headers = context
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=db, anomaly_model=FixedScoreModel())
    day = "2026-11-01"
    route = "IBC (channel-1)"

    def observe(tx_hash, source, amount, status):
        return worker.process_raw_transaction({
            "hash": tx_hash, "source_chain": source, "destination_chain": "QIE",
            "value": amount, "asset_symbol": "QIE", "sender": "alice", "receiver": "bob",
            "status": status, "timestamp": f"{day}T03:00:00Z",
        })

    def check_snapshot(expected_settled):
        response = app.app.test_client().get(f"/api/v1/analytics/daily-stats?date={day}", headers=headers)
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["traffic_history"][-1] == {
            "date": day, "total_transactions": 4, "tx_count": 4, "total_volume": 27, "bridge_volume": expected_settled,
        }
        assert data["bridge_volume"] == expected_settled
        routes = {r["chain"]: r for r in data["bridge_routes"]}
        assert routes[route]["volume"] == 15
        assert routes[route]["settled_volume"] == expected_settled
        assert routes["QIE Native Transfer"]["settled_volume"] == 0

    observe("ordinary", "QIE Native Transfer", 12, "confirmed")
    observe("settled", route, 4, "confirmed")
    observe("reverted", route, 9, "failed")
    observe("awaiting", route, 2, "pending")
    check_snapshot(4)
    observe("awaiting", route, 2, "confirmed")
    assert observe("awaiting", route, 2, "confirmed") is None
    check_snapshot(6)


def test_verified_evm_and_outbound_ibc_volume_exclude_tokens_and_unverified_routes(context, monkeypatch):
    app, db, headers = context
    contract = "0x" + "AB" * 20
    monkeypatch.setenv("VALIGUARD_BRIDGE_CONTRACTS", contract.lower())
    with db.get_session() as session:
        for tx_hash, receiver, destination, symbol, value in [
            ("evm", contract, "QIE", "QIE", 7),
            ("ibc", "other", "IBC (channel-2)", "QIE", 0.25),
            ("token", contract, "QIE", "USDC", 100),
            ("token#log3", contract, "QIE", "USDC", 25),
            ("label-only", "other", "Ethereum", "QIE", 3),
        ]:
            session.add(Transaction(
                tx_hash=tx_hash, receiver=receiver, source_chain="QIE", destination_chain=destination,
                asset_symbol=symbol, asset_address="0xtoken" if symbol == "USDC" else None,
                value=value, status=TransactionStatus.CONFIRMED, timestamp=datetime(2026, 11, 1),
            ))
    response = app.app.test_client().get("/api/v1/analytics/daily-stats?date=2026-11-02", headers=headers)
    data = response.get_json()["data"]
    assert data["traffic_history"][-2] == {
        "date": "2026-11-01", "total_transactions": 5, "tx_count": 4, "total_volume": 10.25, "bridge_volume": 7.25,
    }
    assert data["bridge_volume"] == 0
    assert sum(r["settled_volume"] for r in data["bridge_routes"]) == 7.25


def test_evm_tls_failure_is_not_retried_without_verification(monkeypatch):
    post = Mock(side_effect=requests.exceptions.SSLError("untrusted certificate"))
    monkeypatch.setattr("qie_node_manager.requests.post", post)
    assert QIENodeManager().evm_rpc_call("eth_chainId") is None
    assert post.call_count == 1
    assert post.call_args.kwargs.get("verify", True) is True


def test_expired_socket_session_receives_no_telemetry(context):
    app, _, _ = context
    socket = app.socketio.test_client(app.app, auth={"token": create_token("0x" + "2" * 40)})
    assert socket.is_connected()
    for sid in app.socket_manager._sessions:
        app.socket_manager._sessions[sid] = 0
    app.socket_manager.emit_node_status({"height": 1})
    assert not socket.is_connected()


def test_relative_database_url_is_independent_of_working_directory(tmp_path, monkeypatch):
    original = DatabaseConfig("sqlite:///./valiguard.db").db_url
    monkeypatch.chdir(tmp_path)
    assert DatabaseConfig("sqlite:///./valiguard.db").db_url == original


def test_token_metadata_preserves_zero_decimals(monkeypatch):
    transfer = {
        "transaction_hash": "token-transfer",
        "from": {"hash": "sender"}, "to": {"hash": "receiver"},
        "token": {"symbol": "UNIT", "address_hash": "0xasset", "decimals": 0},
        "total": {"value": "123", "decimals": 0}, "block_number": 1,
    }
    def get(url, **kwargs):
        payload = {"items": [transfer]} if url.endswith("/token-transfers") else {"items": []}
        return SimpleNamespace(ok=True, json=lambda: payload)
    monkeypatch.setattr("qie_node_manager.requests.get", get)
    tx = QIENodeManager().get_explorer_recent_transactions()[0]
    assert (tx["value"], tx["asset_symbol"], tx["asset_address"]) == (123, "UNIT", "0xasset")


@pytest.fixture
def mixed_bridge(monkeypatch):
    tx_hash = "0x" + "ab" * 32
    sender, bridge, token = ("0x" + part * 20 for part in ("11", "22", "33"))
    monkeypatch.setenv("VALIGUARD_BRIDGE_CONTRACTS", bridge)
    timestamp = "2026-11-15T12:00:00Z"
    rpc = {
        "hash": tx_hash, "from": sender, "to": bridge, "chainId": "0x7c6",
        "value": hex(50000 * 10**18), "blockNumber": "0x20", "timestamp": timestamp,
        "status": "confirmed",
    }
    parent = {
        "hash": tx_hash, "from": {"hash": sender}, "to": {"hash": bridge},
        "value": str(50000 * 10**18), "block_number": 32, "timestamp": timestamp,
    }
    transfer = {
        "transaction_hash": tx_hash, "log_index": 2,
        "from": {"hash": bridge}, "to": {"hash": sender},
        "token": {"symbol": "USDC", "address_hash": token, "decimals": 6},
        "total": {"value": "1000000"}, "block_number": 32, "timestamp": timestamp,
    }
    parents, transfers = [], [transfer]

    def get(url, **kwargs):
        items = transfers if url.endswith("/token-transfers") else parents
        return SimpleNamespace(ok=True, json=lambda: {"items": items})

    monkeypatch.setattr("qie_node_manager.requests.get", get)
    return SimpleNamespace(rpc=rpc, parent=parent, transfer=transfer, parents=parents,
                           transfers=transfers, token=token, tx_hash=tx_hash)


@pytest.mark.parametrize("source", ["separate", "embedded", "both"])
@pytest.mark.parametrize("index,suffix", [(0, "#log0"), (None, "#tt0")])
def test_explorer_keeps_native_and_token_movements(mixed_bridge, source, index, suffix):
    case = mixed_bridge
    case.transfer["log_index"] = index
    case.parents.append(case.parent)
    if source != "separate":
        case.parent["token_transfers"] = [case.transfer]
    if source == "embedded":
        case.transfers.clear()
    rows = QIENodeManager().get_explorer_recent_transactions()
    assert len(rows) == 2
    assert {row["hash"]: (row["asset_symbol"], row["value"]) for row in rows} == {
        case.tx_hash: ("QIE", 50000), case.tx_hash + suffix: ("USDC", 1),
    }


def test_mixed_bridge_embedded_echo_without_index_is_not_another_transfer(mixed_bridge):
    case = mixed_bridge
    case.parent["token_transfers"] = [{**case.transfer, "log_index": None}]
    case.parents.append(case.parent)
    rows = QIENodeManager().get_explorer_recent_transactions()
    assert {row["hash"] for row in rows} == {case.tx_hash, case.tx_hash + "#log2"}


def test_mixed_bridge_reserves_parent_on_full_explorer_page(mixed_bridge):
    case = mixed_bridge
    case.parents.append(case.parent)
    case.transfers.append({**case.transfer, "log_index": 3})
    rows = QIENodeManager().get_explorer_recent_transactions(limit=2)
    assert {row["hash"] for row in rows} == {case.tx_hash, case.tx_hash + "#log2"}


@pytest.mark.parametrize("token_first", [True, False])
def test_zero_native_call_keeps_token_only_parent(context, mixed_bridge, token_first):
    _, db, _ = context
    case = mixed_bridge
    case.parents.append({**case.parent, "value": "0"})
    node = QIENodeManager()
    token, = node.get_explorer_recent_transactions()
    rpc = {**case.rpc, "value": "0x0"}
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=FixedScoreModel())
    for raw in ((token, rpc) if token_first else (rpc, token)):
        worker.process_raw_transaction(raw)
    with db.get_session() as session:
        row = session.query(Transaction).one()
        assert (row.tx_hash, row.asset_symbol, row.value) == (case.tx_hash, "USDC", 1)


def test_mixed_bridge_replay_with_multiple_logs_and_case_variants(context, mixed_bridge):
    app, db, _ = context
    case = mixed_bridge
    case.parent["hash"] = case.tx_hash.upper()
    case.parents.append(case.parent)
    case.transfers.append({**case.transfer, "log_index": 5, "total": {"value": "3000000"}})
    worker = IngestionWorker(node_manager=QIENodeManager(), db_manager=db, anomaly_model=FixedScoreModel())
    for raw in worker._fetch_explorer_recent_txs():
        assert worker.process_raw_transaction(raw)
    case.parents.clear()
    case.transfers.reverse()
    for raw in worker._fetch_explorer_recent_txs():
        assert worker.process_raw_transaction(raw) is None
    with db.get_session() as session:
        assert {t.tx_hash: t.value for t in session.query(Transaction)} == {
            case.tx_hash: 50000, case.tx_hash + "#log2": 1, case.tx_hash + "#log5": 3,
        }
        assert app._traffic_history(session, datetime(2026, 11, 15))[-1]["tx_count"] == 1


def test_mixed_bridge_keeps_different_first_logs_across_explorer_pages(context, mixed_bridge):
    _, db, _ = context
    case = mixed_bridge
    worker = IngestionWorker(node_manager=QIENodeManager(), db_manager=db, anomaly_model=FixedScoreModel())
    for index in (2, 5):
        case.transfer["log_index"] = index
        row, = worker._fetch_explorer_recent_txs()
        assert worker.process_raw_transaction(row)
    worker.process_raw_transaction(case.rpc)
    with db.get_session() as session:
        assert {t.tx_hash for t in session.query(Transaction)} == {
            case.tx_hash, case.tx_hash + "#log2", case.tx_hash + "#log5",
        }


@pytest.mark.parametrize("parent_first", [True, False])
def test_mixed_bridge_replay_when_first_token_has_no_detection(context, mixed_bridge, parent_first):
    _, db, _ = context
    case = mixed_bridge
    node = QIENodeManager()
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=UnavailableModel())
    token, = node.get_explorer_recent_transactions()
    original = worker.process_raw_transaction(token)
    assert original["model_unavailable"]
    case.parents.append(case.parent)
    observations = node.get_explorer_recent_transactions()
    for raw in (reversed(observations) if parent_first else observations):
        worker.process_raw_transaction(raw)
    for raw in observations:
        assert worker.process_raw_transaction(raw) is None
    with db.get_session() as session:
        assert session.query(Transaction).count() == 2
        assert session.get(Transaction, original["transaction_id"]).asset_symbol == "USDC"
        assert session.query(Transaction).filter_by(tx_hash=case.tx_hash).one().value == 50000


@pytest.mark.parametrize("explorer_first", [True, False], ids=["explorer-first", "rpc-first"])
@pytest.mark.parametrize("log_index,suffix", [(2, "#log2"), (None, "#tt0")])
def test_mixed_bridge_spike_survives_either_arrival_order(context, mixed_bridge, explorer_first, log_index, suffix):
    from database.models import Alert, AnomalyDetection
    from ml.anomaly_model import AnomalyModel

    app, db, _ = context
    case = mixed_bridge
    case.transfer["log_index"] = log_index
    model = AnomalyModel(str(Path(__file__).parent / "ml" / "models"))
    day = datetime(2026, 11, 15)
    model.hydrate_from_transactions([
        SimpleNamespace(tx_hash=f"seed{i}", sender=f"user{i}", value=100,
                        timestamp=day.replace(hour=11, minute=i), asset_symbol="QIE")
        for i in range(25)
    ])
    node = QIENodeManager()
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=model)
    token, = node.get_explorer_recent_transactions()
    assert token["hash"] == case.tx_hash  # No native movement known to Explorer yet.
    first, second = (token, case.rpc) if explorer_first else (case.rpc, token)
    assert worker.process_raw_transaction(first)
    assert worker.process_raw_transaction(second)
    for raw in (token, case.rpc):
        assert worker.process_raw_transaction(raw) is None
    case.parents.append(case.parent)
    for raw in node.get_explorer_recent_transactions():
        assert worker.process_raw_transaction(raw) is None

    with db.get_session() as session:
        rows = {t.tx_hash: t for t in session.query(Transaction)}
        assert set(rows) == {case.tx_hash, case.tx_hash + suffix}
        native, usdc = rows[case.tx_hash], rows[case.tx_hash + suffix]
        assert native.asset_symbol == "QIE" and native.value == pytest.approx(50000)
        assert native.anomaly_score >= 80 and native.is_flagged
        assert "500.0x volume spike" in native.anomalies[0].reason
        assert (usdc.asset_symbol, usdc.value, usdc.asset_address) == ("USDC", 1, case.token)
        assert usdc.anomaly_score is not None
        assert session.query(AnomalyDetection).count() == 2
        alert = session.query(Alert).filter_by(transaction_id=native.id).one()
        assert alert.severity.value == "critical" and not alert.is_resolved
        stats = app._traffic_history(session, day)[-1]
        assert stats["tx_count"] == 1
        assert stats["bridge_volume"] == pytest.approx(50000)
        assert stats["total_volume"] == 50000
    assert list(model._asset_extractors[case.token]._history_hashes) == [case.tx_hash + suffix]


def test_mixed_bridge_keeps_existing_token_alert_across_restart(context, mixed_bridge):
    from database.models import Alert, AnomalyDetection

    _, db, _ = context
    model = FixedScoreModel()
    model.score_value = 85
    case = mixed_bridge
    node = QIENodeManager()
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=model)
    token, = node.get_explorer_recent_transactions()
    saved = worker.process_raw_transaction(token)
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=model)
    model.score_value = 10
    worker.process_raw_transaction(case.rpc)
    with db.get_session() as session:
        usdc = session.get(Transaction, saved["transaction_id"])
        assert usdc.tx_hash == case.tx_hash + "#log2"
        assert usdc.anomaly_score == 85
        alert = session.query(Alert).one()
        assert alert.id == saved["alert_id"] and alert.transaction_id == usdc.id
        assert not alert.is_resolved
        assert session.query(AnomalyDetection).filter_by(transaction_id=usdc.id).one().anomaly_score == 85


def test_mixed_bridge_failed_parent_write_rolls_back_token_rename(context, mixed_bridge, monkeypatch):
    _, db, _ = context
    node = QIENodeManager()
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=FixedScoreModel())
    token, = node.get_explorer_recent_transactions()
    worker.process_raw_transaction(token)
    monkeypatch.setattr(worker.anomaly_model, "score", Mock(side_effect=RuntimeError("forced failure")))
    with pytest.raises(RuntimeError, match="forced failure"):
        worker.process_raw_transaction(mixed_bridge.rpc)
    with db.get_session() as session:
        row = session.query(Transaction).one()
        assert (row.tx_hash, row.asset_symbol) == (mixed_bridge.tx_hash, "USDC")


def test_block_receipt_failure_is_persisted_as_failed(context):
    _, db, _ = context
    node = SimpleNamespace(
        get_evm_latest_block=lambda **_: {"found": True, "height": 10, "transactions": [{"hash": "bad-tx"}]},
        get_evm_transaction_receipt=lambda *args, **kwargs: {"status": "0x0"},
    )
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=FixedScoreModel())
    for tx in worker._fetch_evm_latest_block_txs():
        worker._handle_raw(tx)
    with db.get_session() as session:
        assert session.query(Transaction).one().status == TransactionStatus.FAILED


def test_assets_use_separate_ml_histories(tmp_path):
    import numpy as np
    from ml.anomaly_model import AnomalyModel
    model = AnomalyModel(str(tmp_path))
    model.model = SimpleNamespace(predict=lambda _: np.array([1]), decision_function=lambda _: np.array([0.2]))
    for symbol, address, value in [("QIE", None, 2), ("USDC", "0xasset", 1000000)]:
        model.score(SimpleNamespace(sender="sender", timestamp=datetime.utcnow(), value=value,
                                    asset_symbol=symbol, asset_address=address))
    assert list(model._asset_extractors["native:QIE"]._value_history) == [2]
    assert list(model._asset_extractors["0xasset"]._value_history) == [1000000]


# QIE mainnet 12,265,646. Retain the original wire bytes for an offline dual-feed replay.
_MAINNET_WRAPPER = (
    "CuQFCrAFCh8vZXRoZXJtaW50LmV2bS52MS5Nc2dFdGhlcmV1bVR4EowFCsUECh4vZXRoZXJtaW50LmV2bS52MS5EeW5hbW"
    "ljRmVlVHgSogQKBDE5OTAQsnEaCjE1MDAwMDAwMDAiCjM1MDAwMDAwMDAowIQ9MioweDFENjlkNzVBRDdiNzdiOTFDMzc2"
    "MEY4NGZhQzUyRTY1MTcxMGY2MmU6ATBChAO8lts/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAACBmn23pHFfRn8IhPme7tTabv1fjAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAANxaWUAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIaXhkaXgzNzMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA3FpZQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAUgEBWiD5wjjj"
    "Rl+2Udfj9MI5jnzJl/uJq0CMV/Io7TKPTLimGmIgLJITMb7wXSjlwQyfJR9QFy9V5Z3qz16Xng4OIMvqFaAaQjB4Y2Q0NT"
    "AzMmJiNzVhMjZlYmU1NzIxYWFlMzU3NTAxZmY5ZDE2MjA0YTNhMTc1YjM3ZDFiYjJhZDVhNGVhZjdjNfo/LgosL2V0aGVy"
    "bWludC5ldm0udjEuRXh0ZW5zaW9uT3B0aW9uc0V0aGVyZXVtVHgSIBIeChgKBGFxaWUSEDM1MDAwMDAwMDAwMDAwMDAQwI"
    "Q9"
)
_MAINNET_EVM_HASH = "0xcd45032bb75a26ebe5721aae357501ff9d16204a3a175b37d1bb2ad5a4eaf7c5"


@pytest.mark.parametrize("wrapper_first", [True, False])
def test_mainnet_ethermint_pending_and_settled_share_one_identity(context, wrapper_first):
    from database.models import Alert, AnomalyDetection
    from ingestion.worker import deterministic_raw_hash

    app, db, _ = context
    assert deterministic_raw_hash(_MAINNET_WRAPPER) == "40c4c340d95100099aaa363f5ee25cb7f67bd407b6a5367e48c822385cab9572"
    model = FixedScoreModel()
    model.score_value = 85
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=db, anomaly_model=model)
    wrapped = {"_source": "mempool", "_raw_entry": _MAINNET_WRAPPER,
               "hash": deterministic_raw_hash(_MAINNET_WRAPPER)}
    timestamp = "2026-11-29T20:46:34Z"
    evm = {"hash": _MAINNET_EVM_HASH, "from": "from-address", "to": "to-address",
           "value": "0x0", "chainId": "0x7c6", "timestamp": timestamp, "status": "pending"}
    for raw in ((wrapped, evm) if wrapper_first else (evm, wrapped)):
        worker.process_raw_transaction(raw)
    with db.get_session() as session:
        tx = session.query(Transaction).one()
        assert (tx.tx_hash, tx.sender, tx.status) == (_MAINNET_EVM_HASH, "from-address", TransactionStatus.PENDING)
        alert_id = session.query(Alert).one().id

    block = {"block": {"header": {"height": "12265646", "time": timestamp}, "data": {"txs": [_MAINNET_WRAPPER]}}}
    result = {"code": 0, "events": [{"type": "ethereum_tx", "attributes": [
        {"key": "ethereumTxHash", "value": _MAINNET_EVM_HASH}, {"key": "txGasUsed", "value": "500000"},
    ]}]}
    worker.node_manager.rpc_call = lambda method, **kw: (block if method == "block" else
        {"height": "12265646", "txs_results": [result]})
    for raw in worker._fetch_latest_block_txs():
        worker.process_raw_transaction(raw)
    worker.process_raw_transaction({**evm, "status": "confirmed"})
    with db.get_session() as session:
        tx = session.query(Transaction).one()
        assert (tx.status, tx.sender, tx.value) == (TransactionStatus.CONFIRMED, "from-address", 0)
        assert session.query(Alert).one().id == alert_id
        assert session.query(AnomalyDetection).count() == 1
        assert app._traffic_history(session, datetime(2026, 11, 29))[-1]["tx_count"] == 1


def test_ibc_batch_uses_indexed_results_and_retries_after_restart(context, tmp_path):
    import base64
    from test_proposal_hardening import _pb_ld
    from ingestion.worker import deterministic_raw_hash

    app, db, _ = context

    def message(amount, channel):
        coin = _pb_ld(1, b"uqie") + _pb_ld(2, str(amount * 10**6).encode())
        transfer = (_pb_ld(2, channel.encode()) + _pb_ld(3, coin) +
                    _pb_ld(4, b"qie1sender") + _pb_ld(5, b"cosmos1receiver"))
        return _pb_ld(1, _pb_ld(1, b"/ibc.applications.transfer.v1.MsgTransfer") + _pb_ld(2, transfer))

    def encode(*messages):
        return base64.b64encode(_pb_ld(1, b"".join(messages))).decode("ascii")

    ignored = _pb_ld(1, _pb_ld(1, b"/other.Msg") + _pb_ld(2, b"unknown"))
    batch = encode(message(2, "channel-1"), ignored, message(9, "channel-2"))
    failed = encode(message(5, "channel-3"))
    block = {"header": {"height": "75", "time": "2026-11-01T02:00:00Z"}, "data": {"txs": [failed, batch]}}
    head = block
    results = {}
    def rpc(method, params=None, **kwargs):
        if method == "block_results":
            assert params == {"height": "75"}
            return results
        return {"block": block if params else head}
    node = SimpleNamespace(rpc_call=Mock(side_effect=rpc))
    config = dict(node_manager=node, db_manager=db, anomaly_model=FixedScoreModel(),
                  checkpoint_path=str(tmp_path / "ibc-checkpoint.json"))
    worker = IngestionWorker(**config)
    worker.process_raw_transaction({"_raw_entry": batch, "_source": "mempool"})
    for raw in worker._fetch_latest_block_txs():
        worker.process_raw_transaction(raw)
    with db.get_session() as session:
        assert session.query(Transaction).filter_by(status=TransactionStatus.PENDING).count() == 3
        assert app._traffic_history(session, datetime(2026, 11, 1))[-1]["bridge_volume"] == 0

    results = {"height": "75", "txs_results": [{"code": 5}, {"code": 0}]}
    head = {"header": {"height": "76"}, "data": {"txs": []}}
    worker = IngestionWorker(**config)
    for raw in worker._fetch_latest_block_txs():
        worker.process_raw_transaction(raw)
    assert worker._last_tm_block_height == 76
    assert len([c for c in node.rpc_call.call_args_list if c.args[0] == "block_results"]) == 2
    with db.get_session() as session:
        rows = {t.tx_hash: t for t in session.query(Transaction)}
        assert rows[deterministic_raw_hash(failed)].status == TransactionStatus.FAILED
        assert rows[deterministic_raw_hash(batch) + "#msg2"].destination_chain == "IBC (channel-2)"
        day = app._traffic_history(session, datetime(2026, 11, 1))[-1]
        assert (day["tx_count"], day["total_volume"], day["bridge_volume"]) == (2, 16, 11)
        routes = {r["chain"]: r["settled_volume"] for r in app._compute_bridge_analytics(session)["bridge_routes"]}
        assert routes == {"IBC (channel-1)": 2, "IBC (channel-2)": 9, "IBC (channel-3)": 0}


def test_live_bridge_discovery_and_liveness_probing(monkeypatch):
    qie_bridge = "0x" + "11" * 20
    paused_bridge = "0x" + "22" * 20
    dead_bridge = "0x" + "33" * 20
    oracle_contract = "0x" + "44" * 20

    def fake_get(url, **kwargs):
        if "/ibc/core/channel/v1/channels?" in url:
            return SimpleNamespace(
                ok=True,
                json=lambda: {
                    "channels": [
                        {"channel_id": "channel-0", "port_id": "transfer", "state": "STATE_OPEN"},
                        {"channel_id": "channel-1", "port_id": "transfer", "state": "STATE_CLOSED"},
                    ]
                },
            )
        if "/channel-0/ports/transfer/client_state" in url:
            return SimpleNamespace(
                ok=True,
                json=lambda: {"identified_client_state": {"client_state": {"chain_id": "cosmoshub-4"}}},
            )
        if "/smart-contracts" in url:
            return SimpleNamespace(
                ok=True,
                json=lambda: {
                    "items": [
                        {"address": {"hash": qie_bridge}, "name": "QIEBridge", "type": "contract"},
                        {"address": {"hash": paused_bridge}, "name": "QIEStablecoinBridge", "type": "contract"},
                        {"address": {"hash": oracle_contract}, "name": "SimplePushOracle", "type": "contract"},
                    ]
                },
            )
        return SimpleNamespace(ok=False, json=lambda: {})

    def fake_evm_rpc(method, params=None, **kwargs):
        if method == "eth_getCode":
            addr = (params or [""])[0].lower()
            return "0x" if addr == dead_bridge else "0x60806040"
        if method == "eth_call":
            target = ((params or [{}])[0] or {}).get("to", "").lower()
            if target == paused_bridge:
                return "0x" + "0" * 63 + "1"
            return "0x" + "0" * 64
        return None

    monkeypatch.setattr("qie_node_manager.requests.get", fake_get)
    manager = QIENodeManager(rpc_url="https://rpc.cosmos.directory/qie", evm_rpc_url="https://rpc1mainnet.qie.digital")
    monkeypatch.setattr(manager, "evm_rpc_call", fake_evm_rpc)

    res = manager.get_live_network_bridges(known_addresses=[dead_bridge])
    assert res["ibc_checked"] is True
    assert res["explorer_checked"] is True
    assert res["evm_checked"] is True

    by_addr = {item["address"]: item for item in res["bridges"]}
    assert oracle_contract not in by_addr
    assert by_addr["ibc:transfer:channel-0"] == {
        "address": "ibc:transfer:channel-0",
        "chain_name": "IBC (channel-0 -> cosmoshub-4)",
        "status": "active",
        "source": "ibc",
    }
    assert by_addr["ibc:transfer:channel-1"]["status"] == "inactive"
    assert by_addr[qie_bridge]["status"] == "active"
    assert by_addr[paused_bridge]["status"] == "paused"
    assert by_addr[dead_bridge]["status"] == "inactive"


def test_worker_live_bridge_sync_updates_offline_bridges_and_analytics(context):
    from database.models import Bridge, BridgeStatus

    app, db, _ = context
    qie_bridge = "0x" + "aa" * 20
    oracle_contract = "0x" + "bb" * 20

    with db.get_session() as session:
        session.add_all([
            Bridge(address="bridge:qie:native-transfer", chain_name="QIE Native Transfer", status=BridgeStatus.ACTIVE),
            Bridge(address=oracle_contract, chain_name="SimplePushOracle", status=BridgeStatus.ACTIVE),
        ])

    sync_payloads = [
        {
            "bridges": [
                {"address": qie_bridge, "chain_name": "QIEBridge", "status": "active", "source": "evm"},
                {"address": "ibc:transfer:channel-0", "chain_name": "IBC (channel-0 -> cosmoshub-4)", "status": "active", "source": "ibc"},
            ],
            "ibc_checked": True,
            "explorer_checked": True,
            "evm_checked": True,
        },
        {
            "bridges": [
                {"address": qie_bridge, "chain_name": "QIEBridge", "status": "paused", "source": "evm"},
            ],
            "ibc_checked": True,
            "explorer_checked": True,
            "evm_checked": True,
        },
        {
            "bridges": [],
            "ibc_checked": False,
            "explorer_checked": False,
            "evm_checked": False,
        },
    ]

    node = SimpleNamespace(
        is_public_qie_gateway=lambda: True,
        get_live_network_bridges=Mock(side_effect=sync_payloads),
    )
    worker = IngestionWorker(node_manager=node, db_manager=db, anomaly_model=FixedScoreModel())

    # 1. Initial sync cleans stale non-bridge rows and marks discovered live bridges active.
    worker._sync_live_qie_bridges()
    with db.get_session() as session:
        rows = {b.address: b for b in session.query(Bridge).all()}
        assert "bridge:qie:native-transfer" not in rows
        assert oracle_contract not in rows
        assert rows[qie_bridge].status == BridgeStatus.ACTIVE
        assert rows["ibc:transfer:channel-0"].status == BridgeStatus.ACTIVE
        analytics = app._compute_bridge_analytics(session)
        assert analytics["active_bridges"] == 2

    # 2. Next sync reflects paused EVM contract + closed/missing IBC channel immediately.
    worker._sync_live_qie_bridges()
    with db.get_session() as session:
        rows = {b.address: b for b in session.query(Bridge).all()}
        assert rows[qie_bridge].status == BridgeStatus.PAUSED
        assert rows["ibc:transfer:channel-0"].status == BridgeStatus.INACTIVE
        analytics = app._compute_bridge_analytics(session)
        assert analytics["bridges_total"] == 2
        assert analytics["active_bridges"] == 0

    # 3. Network outage does not drop previously synced bridge registry.
    worker._sync_live_qie_bridges()
    with db.get_session() as session:
        assert session.query(Bridge).count() == 2


def test_bech32_derivation_and_live_validator_activity(monkeypatch):
    from qie_node_manager import derive_validator_addresses

    blackrock_valoper = "qievaloper1kqkhyzttq6xwqtlqf7zx377mxfg4rckrekkhvp"
    derived = derive_validator_addresses(blackrock_valoper)
    assert derived["valoper"] == blackrock_valoper
    assert derived["evm"] == "0xb02d72096b068ce02fe04f8468fbdb325151e2c3"
    assert derived["account"] and derived["account"].startswith("qie1")

    # Dummy test strings fail Bech32 checksum cleanly with zero HTTP calls.
    assert derive_validator_addresses("qie1valone") == {"valoper": None, "account": None, "evm": None}

    manager = QIENodeManager(
        rpc_url="https://rpc.cosmos.directory/qie",
        evm_rpc_url="https://rpc1mainnet.qie.digital",
    )

    def fake_get(url, **kwargs):
        if url.endswith("/validators"):
            return SimpleNamespace(
                ok=True,
                raise_for_status=lambda: None,
                json=lambda: {
                    "result": {
                        "block_height": "12317043",
                        "total": "1",
                        "validators": [
                            {"address": "0C65329AA950A99B2481D62660D9131B4EC92C3B", "voting_power": "4999000"}
                        ],
                    }
                },
            )
        if "validators.cosmos.directory" in url:
            return SimpleNamespace(
                ok=True,
                json=lambda: {
                    "validators": [
                        {
                            "operator_address": blackrock_valoper,
                            "hex_address": "0C65329AA950A99B2481D62660D9131B4EC92C3B",
                            "moniker": "Blackrock",
                            "tokens": "4999000000000000000000000",
                            "status": "BOND_STATUS_BONDED",
                            "jailed": False,
                            "missed_blocks_periods": [{"blocks": 100, "missed": 2}, {"blocks": 10000, "missed": 120}],
                            "slashes": [{"validator_period": "5", "fraction": "0.0001"}],
                        }
                    ]
                },
            )
        if f"/addresses/{derived['evm']}/counters" in url:
            return SimpleNamespace(
                ok=True,
                json=lambda: {"transactions_count": "14", "token_transfers_count": "3", "validations_count": "1725300"},
            )
        return SimpleNamespace(ok=False, json=lambda: {})

    monkeypatch.setattr("qie_node_manager.requests.get", fake_get)

    vset = manager.get_validator_set()
    assert vset["success"] is True
    assert vset["validators"][0]["operator_address"] == blackrock_valoper

    activity = manager.get_validator_onchain_activity([blackrock_valoper, "qie1valone"])
    assert "qie1valone" not in activity
    assert activity[blackrock_valoper]["transactions"] == 17
    # 1 historical slash + 1 recent missed-blocks downtime warning
    assert activity[blackrock_valoper]["alerts"] == 2


def test_validator_stats_merges_live_transactions_alerts_and_rpc_power(context, monkeypatch):
    from database.models import Alert, AlertType, SeverityLevel, TransactionStatus, Validator

    app, db, headers = context
    blackrock_valoper = "qievaloper1kqkhyzttq6xwqtlqf7zx377mxfg4rckrekkhvp"
    evm_addr = "0xb02d72096b068ce02fe04f8468fbdb325151e2c3"

    with db.get_session() as session:
        session.add(
            Validator(
                address=blackrock_valoper,
                name="Blackrock",
                stake_amount=4999000.0,
                uptime_percentage=98.8,
                is_active=True,
            )
        )
        tx = Transaction(
            tx_hash="0xvaltx1",
            source_chain="QIE",
            destination_chain="QIE",
            value=10.0,
            sender=evm_addr,
            receiver="0xdst",
            timestamp=datetime(2026, 12, 2, 12, 0, 0),
            status=TransactionStatus.CONFIRMED,
            anomaly_score=70.0,
            is_flagged=True,
        )
        session.add(tx)
        session.flush()
        session.add(
            Alert(
                transaction_id=tx.id,
                alert_type=AlertType.ANOMALY,
                severity=SeverityLevel.HIGH,
                message="flagged evm tx",
            )
        )

    monkeypatch.setattr(
        app.qie_manager,
        "get_validator_set",
        lambda: {
            "success": True,
            "validators": [
                {
                    "address": "0C65329AA950A99B2481D62660D9131B4EC92C3B",
                    "operator_address": blackrock_valoper,
                    "voting_power": "4999000",
                }
            ],
        },
    )
    monkeypatch.setattr(
        app.qie_manager,
        "get_validator_onchain_activity",
        lambda _addrs: {blackrock_valoper: {"transactions": 19, "alerts": 2}},
    )

    resp = app.app.test_client().get("/api/v1/analytics/validator-stats", headers=headers)
    assert resp.status_code == 200
    top = resp.get_json()["data"]["top_validators"][0]
    assert top["source"] == "rpc"
    assert top["voting_power"] == 100.0
    assert top["transactions"] == 19
    assert top["alerts"] == 3  # 1 DB ML alert (matched via derived EVM sender) + 2 live on-chain validator alerts
