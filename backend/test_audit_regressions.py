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
