"""FR6 regression tests for per-alert triggers and transaction-level ML assessments."""

from types import SimpleNamespace

import pytest

from database.models import Alert, AnomalyDetection
from ingestion.worker import IngestionWorker
from test_audit_regressions import context
from test_scoring import ConfigurableModel


MANUAL = "Manual review: bridge sender mismatch"
NORMAL = "Transaction within normal parameters"
SPIKE = "10.0x volume spike vs. baseline"
TX = {"hash": "audit-alert", "sender": "sender", "value": 50}


@pytest.fixture
def audit(context, monkeypatch):
    app, database, headers = context
    client = app.app.test_client()
    client.environ_base["HTTP_AUTHORIZATION"] = headers["Authorization"]
    events = []
    webhooks = []
    monkeypatch.setattr(app, "_dispatch_webhook", webhooks.append)
    monkeypatch.setattr(app.socket_manager, "_emit",
                        lambda name, payload, **kw: events.append((name, payload)))
    model = ConfigurableModel(score_value=13, reason=NORMAL)
    worker = IngestionWorker(node_manager=SimpleNamespace(), db_manager=database,
                             anomaly_model=model, on_new_transaction=app._emit_transaction_events)

    def submit(reason=MANUAL):
        response = client.post("/api/v1/bridge/alert", json={
            "transaction_hash": TX["hash"], "severity": "high", "reason": reason,
        })
        assert response.status_code == 200
        return response.json["data"]["alert_id"]

    def history(**filters):
        response = client.get("/api/v1/alerts", query_string={"tx_hash": TX["hash"], **filters})
        assert response.status_code == 200
        return {item["id"]: item for item in response.json["data"]["alerts"]}

    return SimpleNamespace(worker=worker, model=model, db=database, client=client,
                           events=events, webhooks=webhooks, submit=submit, history=history)


def test_manual_alert_preserves_reason_on_scored_transaction(audit):
    audit.worker.process_raw_transaction(TX)
    manual = audit.submit()
    history = audit.history()[manual]
    name, notification = audit.events[-1]
    assert name == "new_alert"
    assert audit.webhooks[-1]["trigger_reason"] == MANUAL
    assert audit.webhooks[-1]["model_reason"] == NORMAL
    for item in (history, notification):
        assert item["reason"] == item["initial_reason"] == item["message"] == MANUAL
        assert item["trigger_reason"] == MANUAL
        assert item["alert_origin"] == "manual"
        assert item["model_reason"] == NORMAL
        assert item["anomaly_score"] == 13


def test_inspect_distinguishes_alerts_for_the_same_transaction(audit):
    target = audit.submit()
    other = audit.submit("Another review of the same transaction")
    assert target != other
    result = audit.client.get("/api/v1/alerts", query_string={"alert_id": target, "limit": 1})
    assert result.json["data"]["total"] == 1
    assert result.json["data"]["alerts"][0]["trigger_reason"] == MANUAL
    assert not audit.history(alert_id=other, resolved="true")
    for bad_id in ("", "wrong", "0", "-1", str(2**64)):
        assert audit.client.get("/api/v1/alerts", query_string={"alert_id": bad_id}).status_code == 400


def test_bridge_routes_only_offer_registered_contracts_for_copying(context):
    from database.models import Bridge

    app, db, _ = context
    contracts = ["0x" + "1" * 40, "0x" + "2" * 40]
    with db.get_session() as session:
        for address in [*contracts, "ibc:transfer:channel-7", "bridge:example:default"]:
            session.add(Bridge(address=address, chain_name="Example"))
        session.flush()
        route, = app._compute_bridge_analytics(session)["bridge_routes"]
        assert sorted(route["contract_addresses"]) == contracts


def test_manual_alert_survives_confirmation_rescore(audit):
    audit.worker.process_raw_transaction(TX)
    manual = audit.submit()
    audit.events.clear()
    audit.model.reason = "Normal after confirmation"
    result = audit.worker.process_raw_transaction({**TX, "status": "confirmed"})
    assert result["alert_id"] is None
    assert [name for name, _ in audit.events] == ["new_transaction"]
    row = audit.history(resolved="false")[manual]
    assert row["reason"] == row["message"] == MANUAL
    assert row["severity"] == "high" and row["model_reason"] == audit.model.reason
    assert audit.client.patch(f"/api/v1/alerts/{manual}/resolve").status_code == 200
    assert audit.history(resolved="true")[manual]["trigger_reason"] == MANUAL


@pytest.mark.parametrize("manual_first", [True, False])
def test_manual_and_automatic_alerts_remain_independent(audit, manual_first):
    if manual_first:
        manual = audit.submit()
        assert audit.history()[manual]["model_reason"] is None
    audit.model.score_value, audit.model.reason = 85, SPIKE
    auto = audit.worker.process_raw_transaction({**TX, "status": "confirmed" if manual_first else "pending"})
    auto_id = auto["alert_id"]
    if not manual_first:
        manual = audit.submit()
    assert auto_id and manual != auto_id
    # Even a manual message copied verbatim from an automatic alert is independent.
    copied = audit.submit(audit.history()[auto_id]["message"])
    assert audit.client.patch(f"/api/v1/alerts/{copied}/resolve").status_code == 200
    audit.events.clear()
    audit.model.score_value, audit.model.reason = 13, NORMAL
    result = audit.worker.process_raw_transaction({**TX, "status": "failed"})
    assert result["alert_id"] == auto_id and result["is_resolved"]
    assert [e["alert_id"] for name, e in audit.events if name == "alert_resolved"] == [auto_id]
    assert list(audit.history(resolved="false")) == [manual]
    rows = audit.history()
    assert rows[manual]["message"] == MANUAL and rows[manual]["model_reason"] == NORMAL
    assert rows[copied]["alert_origin"] == "manual" and rows[copied]["is_resolved"]
    assert rows[auto_id]["trigger_reason"] == SPIKE and rows[auto_id]["severity"] == "critical"
    assert rows[auto_id]["features_used"]["automatic_alert_id"] == auto_id


def test_alert_history_returns_original_trigger_after_escalation_and_resolution(audit):
    audit.model.score_value, audit.model.reason = 45, SPIKE
    auto_id = audit.worker.process_raw_transaction(TX)["alert_id"]
    audit.model.score_value, audit.model.reason = 85, "Unusual transaction frequency"
    audit.worker.process_raw_transaction({**TX, "status": "confirmed"})
    name, notification = audit.events[-1]
    assert name == "new_alert"
    for item in (notification, audit.history()[auto_id], audit.webhooks[-1]):
        assert item["alert_origin"] == "automatic"
        assert item["reason"] == item["trigger_reason"] == item["initial_reason"] == SPIKE
        assert item["model_reason"] == audit.model.reason
        assert item["severity"] == "critical"
    assert audit.client.patch(f"/api/v1/alerts/{auto_id}/resolve").status_code == 200
    audit.model.score_value, audit.model.reason = 13, NORMAL
    audit.worker.process_raw_transaction({**TX, "status": "failed"})
    assert list(audit.history()) == [auto_id]
    row = audit.history(resolved="true")[auto_id]
    assert row["trigger_reason"] == SPIKE and row["model_reason"] == NORMAL


def test_legacy_automatic_alert_resolution_still_works(audit):
    audit.model.score_value, audit.model.reason = 85, SPIKE
    auto_id = audit.worker.process_raw_transaction(TX)["alert_id"]
    manual = audit.submit()
    with audit.db.get_session() as session:
        detection = session.query(AnomalyDetection).one()
        detection.features_used = {k: v for k, v in detection.features_used.items()
                                   if k != "automatic_alert_id"}
    assert audit.history()[auto_id]["trigger_reason"] == SPIKE
    audit.model.score_value, audit.model.reason = 13, NORMAL
    audit.worker.process_raw_transaction({**TX, "status": "confirmed"})
    assert list(audit.history(resolved="false")) == [manual]
    resolved = audit.history(resolved="true")[auto_id]
    assert resolved["trigger_reason"] == SPIKE and resolved["model_reason"] == NORMAL
    assert resolved["features_used"]["automatic_alert_id"] == auto_id


@pytest.mark.parametrize("score", [13, 85])
def test_ambiguous_legacy_alerts_are_not_overwritten_or_duplicated(audit, score):
    audit.model.score_value, audit.model.reason = 85, SPIKE
    auto_id = audit.worker.process_raw_transaction(TX)["alert_id"]
    message = audit.history()[auto_id]["message"]
    copied = audit.submit(message)
    with audit.db.get_session() as session:
        detection = session.query(AnomalyDetection).one()
        detection.features_used = {k: v for k, v in detection.features_used.items()
                                   if k != "automatic_alert_id"}
    audit.model.score_value, audit.model.reason = score, "Latest assessment"
    audit.worker.process_raw_transaction({**TX, "status": "confirmed"})
    with audit.db.get_session() as session:
        alerts = session.query(Alert).all()
        assert {a.id for a in alerts} == {auto_id, copied}
        assert all(a.message == message and not a.is_resolved for a in alerts)
    assert all(item["trigger_reason"] == message for item in audit.history().values())


def test_model_outage_does_not_attach_a_manual_alert_to_the_worker(audit):
    audit.worker.process_raw_transaction(TX)
    manual = audit.submit()
    audit.model.model_unavailable = True
    audit.events.clear()
    event = audit.worker.process_raw_transaction({**TX, "status": "confirmed"})
    assert event["alert_id"] is None and event["model_unavailable"]
    assert [name for name, _ in audit.events] == ["new_transaction"]
    row = audit.history()[manual]
    assert row["trigger_reason"] == MANUAL and row["model_reason"] == NORMAL
    assert not row["is_resolved"]


def test_first_model_breach_after_manual_alert_uses_its_own_trigger(audit):
    audit.worker.process_raw_transaction(TX)
    manual = audit.submit()
    audit.model.score_value, audit.model.reason = 85, SPIKE
    auto_id = audit.worker.process_raw_transaction({**TX, "status": "confirmed"})["alert_id"]
    assert auto_id != manual
    rows = audit.history()
    assert rows[manual]["trigger_reason"] == MANUAL and rows[manual]["model_reason"] == SPIKE
    assert rows[auto_id]["trigger_reason"] == SPIKE
    assert rows[manual]["severity"] == "high" and rows[auto_id]["severity"] == "critical"
