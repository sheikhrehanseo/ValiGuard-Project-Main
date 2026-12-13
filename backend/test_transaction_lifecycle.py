"""Observed status changes in the worker, live feed, history and transaction details."""

from types import SimpleNamespace

import pytest

from ingestion.worker import IngestionWorker
from test_audit_regressions import context
from test_scoring import ConfigurableModel


@pytest.fixture
def feed(context, monkeypatch):
    app, db, headers = context
    client = app.app.test_client()
    client.environ_base["HTTP_AUTHORIZATION"] = headers["Authorization"]
    events = []
    monkeypatch.setattr(app.socket_manager, "_emit",
                        lambda name, payload, **kw: events.append((name, payload)))
    monkeypatch.setattr(app, "_dispatch_webhook", lambda data: None)
    model = ConfigurableModel(score_value=91)
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=db, anomaly_model=model,
                             on_new_transaction=app._emit_transaction_events)

    def ingest(status, tx_hash="transfer", **fields):
        return worker.process_raw_transaction({
            "hash": tx_hash, "sender": "alice", "receiver": "bob", "value": 35,
            "status": status, **fields,
        })

    def history(**params):
        reply = client.get("/api/v1/bridge/history", query_string=params)
        assert reply.status_code == 200
        return reply.json["data"]["transactions"]

    return SimpleNamespace(ingest=ingest, events=events, history=history, client=client, model=model)


@pytest.mark.parametrize("outcome", ["confirmed", "failed"])
def test_pending_transition_survives_reloads_and_same_status_updates(feed, outcome):
    pending = feed.ingest("pending", value=None)
    assert feed.events[0][1]["status_history"] == ["pending"]
    assert any(name == "new_alert" and data["severity"] == "critical" for name, data in feed.events)
    assert feed.ingest("pending", value=None) is None
    settled = feed.ingest(outcome, value=None)
    assert settled["transaction_id"] == pending["transaction_id"]
    enriched = feed.ingest(outcome)
    assert enriched["is_update"] and enriched["status_history"] == ["pending", outcome]
    assert feed.ingest("pending") is None
    assert [data["status_history"] for name, data in feed.events if name == "new_transaction"] == [
        ["pending"], ["pending", outcome], ["pending", outcome],
    ]
    item, = feed.history()
    detail, = feed.history(transaction_id=pending["transaction_id"])
    assert item["status_history"] == detail["status_history"] == ["pending", outcome]
    assert item["status"] == detail["status"] == outcome
    assert detail["features_used"]["automatic_alert_id"] == pending["alert_id"]


@pytest.mark.parametrize("outcome", ["confirmed", "failed"])
def test_direct_observation_and_sibling_transfer_have_no_fictitious_pending_step(feed, outcome):
    feed.ingest("pending", "parent")
    direct = feed.ingest(outcome, "parent#log2", value=None)
    assert direct["status_history"] == [outcome]
    assert feed.ingest(outcome, "parent#log2")["status_history"] == [outcome]
    assert {row["tx_hash"]: row["status_history"] for row in feed.history()} == {
        "parent": ["pending"], "parent#log2": [outcome],
    }


def test_manual_report_placeholder_is_not_a_pending_observation(feed):
    response = feed.client.post("/api/v1/bridge/alert", json={
        "transaction_hash": "reported", "reason": "Manual review", "severity": "medium",
    })
    assert response.status_code == 200
    assert feed.ingest("confirmed", "reported")["status_history"] == ["confirmed"]


def test_model_outage_does_not_erase_status_change_or_create_detection(feed):
    feed.ingest("pending")
    feed.model.model_unavailable = True
    feed.ingest("failed")
    item, = feed.history()
    assert item["status_history"] == ["pending", "failed"] and item["anomaly_score"] == 91
    feed.ingest("pending", "unscored")
    event = feed.ingest("confirmed", "unscored")
    assert event["status_history"] == ["pending", "confirmed"]
    detail, = feed.history(transaction_id=event["transaction_id"])
    assert detail["anomaly_score"] is None and detail["features_used"] == {}
