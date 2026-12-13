"""Confirmed bridge payouts must survive busy Explorer pages and receipt retries."""

from pathlib import Path
from unittest.mock import Mock

import pytest

from database import Transaction, TransactionStatus
from database.models import Alert, AnomalyDetection
from ingestion.worker import IngestionWorker
from ml.anomaly_model import AnomalyModel
from qie_node_manager import QIENodeManager
from test_alert_thresholds import FixedScoreModel
from test_audit_regressions import context, mixed_bridge


@pytest.mark.parametrize("mixed", [False, True])
def test_worker_scores_entire_explorer_snapshot_once(context, mixed_bridge, mixed):
    _, db, _ = context
    case = mixed_bridge
    target = "0x" + "99" * 20
    case.transfers.clear()
    if mixed:
        case.parents.append(case.parent)
    for index in reversed(range(40)):
        parent = case.tx_hash if mixed else f"0x{index + 1:064x}"
        if not mixed:
            case.parents.append({**case.parent, "hash": parent, "value": "0"})
        case.transfers.append({
            **case.transfer, "transaction_hash": parent, "log_index": index,
            "to": {"hash": target} if index == 0 else case.transfer["to"],
            "total": {"value": str((50000 if index == 0 else 1) * 10**6)},
        })
    model = AnomalyModel(str(Path(__file__).parent / "ml" / "models"))
    model.flag_address(target, reason="Watchlisted beneficiary")
    worker = IngestionWorker(node_manager=QIENodeManager(), db_manager=db, anomaly_model=model)
    assert len(worker._ingest_feed(worker._fetch_explorer_recent_txs)) == 40 + int(mixed)
    assert not worker._ingest_feed(worker._fetch_explorer_recent_txs)
    with db.get_session() as session:
        row = session.query(Transaction).filter_by(receiver=target).one()
        assert (row.asset_symbol, row.value, row.is_flagged) == ("USDC", 50000, True)
        assert session.query(Alert).filter_by(transaction_id=row.id).count() == 1
        assert session.query(AnomalyDetection).count() == 40 + int(mixed)


def test_overlapping_explorer_feeds_keep_a_different_first_embedded_log(mixed_bridge):
    case = mixed_bridge
    case.parents.append({
        **case.parent, "value": "0",
        "token_transfers": [
            {**case.transfer, "log_index": "0x0", "total": {"value": "50000000000"}},
            {**case.transfer, "log_index": "0x2"},
        ],
    })
    rows = QIENodeManager().get_explorer_recent_transactions()
    assert [(row["hash"], row["value"]) for row in rows] == [
        (case.tx_hash, 1), (case.tx_hash + "#log0", 50000),
    ]


@pytest.fixture
def receipt_feed(mixed_bridge):
    case = mixed_bridge
    case.node = QIENodeManager()
    case.block = {"found": True, "height": 32, "transactions": [case.rpc]}
    case.node.get_evm_latest_block = lambda **_: case.block
    case.node.get_evm_block_by_number = lambda height, **_: case.block
    case.node.get_evm_transaction_receipt = lambda *args, **kwargs: case.receipt
    case.node.evm_rpc_call = Mock(side_effect=["0x6", "0x" + b"USDC".hex().ljust(64, "0")])
    case.logs = [{
        "address": case.token, "logIndex": hex(i), "transactionHash": case.tx_hash.upper(),
        "topics": [
            "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
            "0x" + case.rpc["to"][2:].zfill(64), "0x" + case.rpc["from"][2:].zfill(64),
        ],
        "data": f"0x{amount * 10**6:064x}",
    } for i, amount in [(0, 50000), (2, 1)]]
    case.receipt = {"status": "0x1", "blockNumber": "0x20", "logs": case.logs}
    return case


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("explorer_first", [False, True])
def test_receipt_fills_missing_log_across_reordered_feeds(context, receipt_feed, native, explorer_first):
    _, db, _ = context
    case = receipt_feed
    if not native:
        case.rpc["value"] = "0x0"
    worker = IngestionWorker(node_manager=case.node, db_manager=db, anomaly_model=FixedScoreModel())
    if explorer_first:
        worker._ingest_feed(worker._fetch_explorer_recent_txs)  # Explorer only knows log 2.
    worker._ingest_feed(worker._fetch_evm_latest_block_txs)
    case.transfers.append({**case.transfer, "log_index": 0, "total": {"value": "50000000000"}})
    assert not worker._ingest_feed(worker._fetch_explorer_recent_txs)
    assert case.node.evm_rpc_call.call_count == (0 if explorer_first else 2)
    with db.get_session() as session:
        rows = session.query(Transaction).all()
        assert sorted((row.asset_symbol, row.value) for row in rows) == (
            ([("QIE", 50000)] if native else []) + [("USDC", 1), ("USDC", 50000)]
        )
        assert session.query(AnomalyDetection).count() == len(rows)


def test_late_receipt_reconciles_all_payouts_once(context, receipt_feed):
    _, db, _ = context
    case = receipt_feed
    case.rpc.update(value="0x0", status="pending", input="0x12345678")
    worker = IngestionWorker(node_manager=case.node, db_manager=db, anomaly_model=FixedScoreModel())
    worker.evm_rpc_enabled = True
    worker.process_raw_transaction(case.rpc)
    assert len(worker.reconcile_pending_evm_receipts()) == 2
    assert not worker.reconcile_pending_evm_receipts()
    with db.get_session() as session:
        rows = session.query(Transaction).all()
        assert all(row.status == TransactionStatus.CONFIRMED for row in rows)
        assert {row.tx_hash: row.value for row in rows} == {case.tx_hash: 50000, case.tx_hash + "#log2": 1}


def test_receipt_without_token_units_is_enriched_by_explorer(context, receipt_feed):
    _, db, _ = context
    case = receipt_feed
    case.rpc["value"] = "0x0"
    case.node.evm_rpc_call = Mock(return_value=None)
    case.receipt["logs"] = [case.logs[1], case.logs[1]]
    worker = IngestionWorker(node_manager=case.node, db_manager=db, anomaly_model=FixedScoreModel())
    first, = worker._ingest_feed(worker._fetch_evm_latest_block_txs)
    with db.get_session() as session:
        row = session.query(Transaction).one()
        assert row.value is None and row.asset_address == case.token
    enriched, = worker._ingest_feed(worker._fetch_explorer_recent_txs)
    assert enriched["transaction_id"] == first["transaction_id"]
    with db.get_session() as session:
        row = session.query(Transaction).one()
        assert (row.asset_symbol, row.value) == ("USDC", 1)
        assert session.query(AnomalyDetection).count() == 1


@pytest.mark.parametrize("status", ["0x0", "0x1"])
def test_ignore_failed_removed_and_non_erc20_logs(context, receipt_feed, status):
    _, db, _ = context
    case = receipt_feed
    log = case.logs[0]
    case.receipt["status"] = status
    if status == "0x1":
        case.receipt["logs"] = [
            {**log, "removed": True}, {**log, "data": "0x"},
            {**log, "transactionHash": "0x" + "01" * 32},
            {**log, "topics": [*log["topics"], log["data"]]},
            {**log, "topics": [log["data"], *log["topics"][1:]]},
        ]
    worker = IngestionWorker(node_manager=case.node, db_manager=db, anomaly_model=FixedScoreModel())
    row, = worker._fetch_evm_latest_block_txs()
    assert row["hash"] == case.tx_hash
    assert row["status"] == ("failed" if status == "0x0" else "confirmed")
    case.node.evm_rpc_call.assert_not_called()


def test_interrupted_first_block_replays_receipt_before_next_checkpoint(context, receipt_feed, tmp_path):
    _, db, _ = context
    case = receipt_feed
    options = dict(node_manager=case.node, db_manager=db, anomaly_model=FixedScoreModel(),
                   checkpoint_path=str(tmp_path / "checkpoint.json"))
    worker = IngestionWorker(**options)
    stream = worker._fetch_evm_latest_block_txs()
    worker.process_raw_transaction(next(stream))
    stream.close()
    case.node.get_evm_latest_block = lambda **_: {"found": True, "height": 33, "transactions": []}
    restarted = IngestionWorker(**options)
    assert len(restarted._ingest_feed(restarted._fetch_evm_latest_block_txs)) == 2
    assert restarted._last_evm_block_height == 33
    with db.get_session() as session:
        assert session.query(Transaction).count() == 3
