"""Stage 4 honest raw-entry mempool tests."""

import base64
import hashlib
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from database.db import DatabaseConfig, DatabaseManager
from database.models import Alert, AnomalyDetection, Transaction, TransactionStatus
from ingestion.worker import IngestionWorker
from qie_node_manager import QIENodeManager
from test_alert_thresholds import FixedScoreModel


class FakeRpcNode:
    def __init__(self, mempool_pages, block_pages):
        self.rpc_url = "http://qie.test:26657"
        self._mempool_pages = iter(mempool_pages)
        self._block_pages = iter(block_pages)


class RawScoreModel(FixedScoreModel):
    def score(self, transaction):
        result = super().score(transaction)
        result["reason"] = "temporal burst"
        return result


class UnavailableModel:
    feature_extractor = None

    def score(self, transaction):
        return {
            "risk_score": None,
            "confidence": 0,
            "severity": "low",
            "reason": "model_unavailable",
            "model_version": "fallback",
            "features": [],
            "model_unavailable": True,
        }


def _worker(tmp_path, model=None):
    database = DatabaseManager(
        DatabaseConfig(f"sqlite:///{tmp_path / 'mempool.db'}")
    )
    database.init_db()
    node = FakeRpcNode([], [])
    worker = IngestionWorker(
        node_manager=node,
        db_manager=database,
        anomaly_model=model or RawScoreModel(),
    )
    return worker, database


def _patch_rpc(worker, mempool_pages, block_pages):
    mempool = iter(mempool_pages)
    blocks = iter(block_pages)

    def fast_rpc(method):
        if method == "unconfirmed_txs":
            return next(mempool)
        return next(blocks)

    worker._fast_rpc_call = fast_rpc


def _block(entry):
    return {
        "block": {
            "header": {"height": "12", "time": "2026-09-30T00:00:00Z"},
            "data": {"txs": [entry]},
        }
    }


_MINED = {
    "hash": "0x29654b124378e3527216cd5ae227836266fa67b4a23fad0cc5623dabea013b42",
    "blockNumber": "0xbf5367", "blockHash": "0x" + "a" * 64, "transactionIndex": "0x0",
}
_PENDING = {
    "hash": "0x" + "b" * 64, "from": "sender", "to": "receiver", "value": "0x1",
    "blockHash": None, "blockNumber": None, "transactionIndex": None,
}


def test_mined_pending_block_falls_back_to_filtered_txpool():
    node = QIENodeManager()
    node.evm_rpc_call = Mock(side_effect=[
        {"number": _MINED["blockNumber"], "hash": _MINED["blockHash"], "transactions": [_MINED]},
        {"pending": {"sender": {"0": _MINED, "1": _PENDING}}, "queued": {"sender": {"2": _PENDING}}},
    ])
    status = node.get_evm_pending_transactions_status()
    assert status == {"available": True, "source": "txpool", "count": 1, "transactions": [_PENDING]}
    assert node.last_evm_mempool_status == {"available": True, "source": "txpool", "count": 1}
    assert [call.args[0] for call in node.evm_rpc_call.call_args_list] == [
        "eth_getBlockByNumber", "txpool_content",
    ]


def test_pending_block_preserves_unmined_entries_with_a_proposed_height():
    node = QIENodeManager()
    proposed = {**_PENDING, "hash": "0x" + "c" * 64, "blockNumber": "0xbf5368",
                "blockHash": "0x" + "0" * 64}
    node.evm_rpc_call = Mock(return_value={"transactions": [
        _MINED, _PENDING, {**_MINED, "blockHash": None, "transactionIndex": 0}, proposed,
    ]})
    status = node.get_evm_pending_transactions_status()
    assert status == {"available": True, "source": "pending_block", "count": 2,
                      "transactions": [_PENDING, proposed]}
    node.evm_rpc_call.assert_called_once()


@pytest.mark.parametrize("block, pool, expected", [
    ({"transactions": [_MINED]}, None, "unavailable"),
    ({"transactions": [_MINED]}, {"pending": {}}, "empty"),
    ({"transactions": []}, None, "empty"),
    (None, None, "unavailable"),
])
def test_mined_only_feed_never_creates_pending_alert(tmp_path, block, pool, expected):
    worker, database = _worker(tmp_path)
    worker.anomaly_model.score_value = 85
    worker.node_manager = QIENodeManager()
    worker.node_manager.evm_rpc_call = Mock(side_effect=[block, pool])
    worker.on_new_transaction = Mock()
    for tx in worker._fetch_evm_mempool_txs():
        worker.process_raw_transaction(tx)
    assert worker.feed_health["evm_mempool"] == expected
    worker.on_new_transaction.assert_not_called()
    with database.get_session() as session:
        assert session.query(Transaction).count() == session.query(Alert).count() == 0


@pytest.mark.parametrize("legacy", [False, True])
def test_worker_rechecks_pending_feed_from_custom_node(tmp_path, legacy):
    worker, _ = _worker(tmp_path)
    txs = [_MINED, {**_PENDING, "status": "failed"}, {**_PENDING, "status": "confirmed"}, _PENDING]
    if legacy:
        worker.node_manager.get_evm_pending_transactions = Mock(return_value=txs)
    else:
        worker.node_manager.get_evm_pending_transactions_status = Mock(
            return_value={"available": True, "transactions": txs}
        )
    assert list(worker._fetch_evm_mempool_txs()) == [
        {**_PENDING, "_source": "mempool", "status": "pending"}
    ]
    assert worker.feed_health["evm_mempool"] == "available"


def test_raw_entry_hash_nulls_pending_and_confirmation(tmp_path):
    raw_bytes = b"raw-qie-transaction"
    encoded = base64.b64encode(raw_bytes).decode()
    expected_hash = hashlib.sha256(raw_bytes).hexdigest()
    worker, database = _worker(tmp_path)
    _patch_rpc(
        worker,
        [{"txs": [encoded]}, {"txs": []}],
        [{"block": {"header": {}, "data": {"txs": []}}}, _block(encoded)],
    )

    first = worker.poll_once()
    assert len(first) == 1
    with database.get_session() as session:
        transaction = session.query(Transaction).one()
        assert transaction.tx_hash == expected_hash
        assert transaction.sender is None
        assert transaction.receiver is None
        assert transaction.value is None
        assert transaction.source_chain is None
        assert transaction.destination_chain is None
        assert transaction.bridge_id is None
        assert transaction.status == TransactionStatus.PENDING
        detection = session.query(AnomalyDetection).one()
        assert "raw entry (volume unavailable)" in detection.reason
        assert detection.features_used["volume_available"] is False

    confirmed = worker.poll_once()
    assert len(confirmed) == 1
    assert confirmed[0]["status"] == "confirmed"
    assert worker.poll_once() == []
    with database.get_session() as session:
        assert session.query(Transaction).count() == 1
        confirmed_tx = session.query(Transaction).one()
        assert confirmed_tx.status == TransactionStatus.CONFIRMED
        assert confirmed_tx.bridge_id is None
        assert session.query(AnomalyDetection).count() == 1


def test_empty_mempool_creates_zero_records(tmp_path):
    worker, database = _worker(tmp_path)
    _patch_rpc(
        worker,
        [{"txs": []}],
        [{"block": {"header": {}, "data": {"txs": []}}}],
    )

    assert worker.poll_once() == []
    with database.get_session() as session:
        assert session.query(Transaction).count() == 0


def test_model_unavailable_persists_no_score_or_detection(tmp_path):
    encoded = base64.b64encode(b"model-unavailable").decode()
    worker, database = _worker(tmp_path, model=UnavailableModel())
    _patch_rpc(
        worker,
        [{"txs": [encoded]}],
        [{"block": {"header": {}, "data": {"txs": []}}}],
    )

    assert len(worker.poll_once()) == 1
    with database.get_session() as session:
        transaction = session.query(Transaction).one()
        assert transaction.anomaly_score is None
        assert session.query(AnomalyDetection).count() == 0
        assert session.query(Alert).count() == 0


def test_rpc_down_creates_no_records_and_worker_can_continue(tmp_path):
    worker, database = _worker(tmp_path)

    def down(method):
        raise TimeoutError(f"{method} unavailable")

    worker._fast_rpc_call = down
    assert worker.poll_once() == []
    assert worker.poll_once() == []
    with database.get_session() as session:
        assert session.query(Transaction).count() == 0


def test_slow_bridge_sync_allows_repeated_polls_and_alert_before_confirmation(tmp_path):
    worker, database = _worker(tmp_path)
    worker.poll_interval = 0.01
    worker.anomaly_model.score_value = 85
    syncing = threading.Event()
    release = threading.Event()
    alerted = threading.Event()
    settled = threading.Event()
    events = []
    polls = []

    def slow_bridges(**kwargs):
        syncing.set()
        release.wait(10)
        return {}

    def tendermint(method):
        if method == "unconfirmed_txs" and syncing.is_set() and not release.is_set():
            polls.append("tm")
        return {"txs": []}

    def evm_pending(**kwargs):
        if syncing.is_set() and not release.is_set():
            polls.append("evm")
            if polls.count("evm") >= 2 and polls.count("tm") >= 2:
                return [_PENDING]
        return []

    def publish(event):
        events.append(event)
        if event["status"] == "pending":
            alerted.set()
        elif event["status"] == "confirmed":
            settled.set()

    worker.node_manager.get_live_network_bridges = slow_bridges
    worker._fast_rpc_call = tendermint
    worker.node_manager.get_evm_pending_transactions = evm_pending
    worker.node_manager.get_evm_latest_block = Mock(return_value={
        "found": True, "height": 12, "transactions": [{**_PENDING, "blockNumber": "0xc"}],
    })
    worker.node_manager.get_evm_transaction_receipt = Mock(return_value={"status": "0x1"})
    worker.on_new_transaction = publish
    worker.start()
    try:
        assert syncing.wait(2)
        assert alerted.wait(2)
        assert polls.count("tm") >= 2 and polls.count("evm") >= 2
        assert events[0]["severity"] == "critical" and events[0]["is_flagged"]
        worker.node_manager.get_evm_latest_block.assert_not_called()
        with database.get_session() as session:
            assert session.query(Transaction).one().status == TransactionStatus.PENDING
            assert session.query(Alert).one().id == events[0]["alert_id"]
        release.set()
        assert settled.wait(2)
    finally:
        release.set()
        worker.stop()
    assert [event["status"] for event in events] == ["pending", "confirmed"]
    assert events[0]["alert_id"] == events[1]["alert_id"]
    with database.get_session() as session:
        assert session.query(Transaction).one().status == TransactionStatus.CONFIRMED
        assert session.query(AnomalyDetection).count() == session.query(Alert).count() == 1


@pytest.mark.parametrize("settled", ["confirmed", "failed"])
def test_concurrent_pending_and_settled_observations_share_one_transaction(tmp_path, settled):
    worker, database = _worker(tmp_path)
    worker.anomaly_model.score_value = 85
    events = []
    worker.on_new_transaction = events.append
    start = threading.Barrier(2, timeout=3)

    def observe(status):
        start.wait()
        worker.process_raw_transaction({**_PENDING, "status": status})

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(observe, ["pending", settled]))
    assert worker.process_raw_transaction({**_PENDING, "status": "pending"}) is None
    assert [event["status"] for event in events] in ([settled], ["pending", settled])
    with database.get_session() as session:
        assert session.query(Transaction).one().status.value == settled
        assert session.query(AnomalyDetection).count() == session.query(Alert).count() == 1


@pytest.mark.parametrize("blocked", ["tendermint", "evm"])
def test_live_mempool_keeps_sampling_while_other_rpc_is_blocked(tmp_path, blocked):
    worker, _ = _worker(tmp_path)
    worker.poll_interval = 0.01
    reading = threading.Event()
    release = threading.Event()
    published = threading.Event()
    samples = iter([[], [{**_PENDING, "status": "pending"}]])

    def slow_read():
        reading.set()
        release.wait(10)
        return []

    def fast_read():
        return next(samples, []) if reading.wait(2) else []

    worker._fetch_mempool_txs = slow_read if blocked == "tendermint" else fast_read
    worker._fetch_evm_mempool_txs = slow_read if blocked == "evm" else fast_read
    worker._fetch_latest_block_txs = Mock(return_value=[])
    worker.on_new_transaction = lambda event: published.set()
    worker.start()
    try:
        assert reading.wait(3)
        assert published.wait(2)
    finally:
        release.set()
        worker.stop()


def test_worker_start_stop_manages_all_feeds_and_timeout(tmp_path):
    worker, _ = _worker(tmp_path)
    started = threading.Event()
    polling = threading.Event()
    release = threading.Event()

    def slow_block():
        started.set()
        release.wait(10)
        return []

    worker._fetch_latest_block_txs = slow_block
    worker._fetch_mempool_txs = lambda: polling.set() or []
    worker.start()
    try:
        assert started.wait(2) and polling.wait(2)
        chain, pending = worker._thread, tuple(worker._mempool_threads)
        assert len(pending) == 2 and all(thread.is_alive() for thread in pending)
        worker.start()
        assert (worker._thread, tuple(worker._mempool_threads)) == (chain, pending)
        worker.stop(timeout=0)
        worker.start()
        assert worker._thread is chain and worker._stop_event.is_set()
    finally:
        release.set()
        worker.stop()
    assert not chain.is_alive() and not any(thread.is_alive() for thread in pending)
    polling.clear()
    worker.start()
    try:
        assert polling.wait(2)
    finally:
        worker.stop()


def test_disabled_mempool_starts_no_pending_loop(tmp_path, monkeypatch):
    monkeypatch.setenv("MEMPOOL_ENABLED", "0")
    worker, _ = _worker(tmp_path)
    block = threading.Event()
    worker._fetch_latest_block_txs = lambda: block.set() or []
    worker._fetch_mempool_txs = Mock(return_value=[])
    worker._fetch_evm_mempool_txs = Mock(return_value=[])
    worker.start()
    try:
        assert block.wait(2)
        assert not worker._mempool_threads
    finally:
        worker.stop()
    worker._fetch_mempool_txs.assert_not_called()
    worker._fetch_evm_mempool_txs.assert_not_called()


def test_stop_during_block_replays_unfinished_height_without_duplicate_alerts(tmp_path):
    worker, database = _worker(tmp_path)
    worker.mempool_enabled = False
    worker.anomaly_model.score_value = 85
    worker._last_evm_block_height = 11
    worker._fetch_latest_block_txs = Mock(return_value=[])
    worker.node_manager.get_evm_latest_block = Mock(return_value={
        "found": True, "height": 12,
        "transactions": [{"hash": "0xfirst"}, {"hash": "0xsecond"}],
    })
    first_committed = threading.Event()

    def stop_after_first(event):
        worker.stop()
        first_committed.set()

    worker.on_new_transaction = stop_after_first
    worker.start()
    try:
        assert first_committed.wait(2)
    finally:
        worker.stop()
    assert worker._last_evm_block_height == 11
    worker.on_new_transaction = None
    assert [tx["tx_hash"] for tx in worker.poll_once()] == ["0xsecond"]
    assert worker._last_evm_block_height == 12
    with database.get_session() as session:
        assert session.query(Transaction).count() == session.query(Alert).count() == 2


def test_migration_upgrade_and_downgrade(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'migration.db'}"
    root = Path(__file__).parent.parent
    backend = root / "backend"
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    environment["PYTHONPATH"] = str(root)

    upgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", "upgrade", "head"],
        cwd=backend,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert upgrade.returncode == 0, upgrade.stderr

    downgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", "downgrade", "a1f2c3d4e5b6"],
        cwd=backend,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert downgrade.returncode == 0, downgrade.stderr
