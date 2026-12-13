"""Canonical transaction scoring, persistence, and outage-recovery shared by all entry points."""

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

from core.severity import is_alerting_severity, severity_from_score
from database.models import (
    Alert,
    AlertType,
    AnomalyDetection,
    Bridge,
    SeverityLevel,
    Transaction,
    TransactionStatus,
)


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _severity_enum(value: str) -> SeverityLevel:
    return SeverityLevel(str(value).lower())


def _truncate_text(text: Optional[str], max_len: int = 500) -> Optional[str]:
    """Cap text at max_len (default 500), truncating with an ellipsis if needed."""
    if text is None or len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def automatic_alert_for(detection: Optional[AnomalyDetection]) -> Optional[Alert]:
    """Find only the alert owned by this detection, including identifiable older rows."""
    if detection is None or not isinstance(detection.features_used, dict):
        return None
    features = detection.features_used
    if "automatic_alert_id" in features:
        alert_id = features["automatic_alert_id"]
        if alert_id is None:
            return None
        return next((row for row in detection.transaction.alerts
                     if row.id == alert_id and row.alert_type == AlertType.ANOMALY), None)

    # Older detections recorded the trigger but no alert ID. A score prefix alone
    # is insufficient evidence, especially when reviewers copied a model message.
    trigger = features.get("alert_trigger_reason")
    score = features.get("alert_trigger_score")
    severity = features.get("alert_trigger_severity")
    if not (isinstance(trigger, str) and trigger and isinstance(score, (int, float)) and severity):
        return None
    # Raw-entry markers were appended to detection reasons only.
    original_reason = trigger.removesuffix("; raw entry (volume unavailable)")
    original = _truncate_text(f"Anomaly score {score:.2f} ({severity}): {original_reason}")
    prefixes = ("Anomaly score ", "Automatically resolved: score below alert threshold. Anomaly score ")
    matches = [
        row for row in detection.transaction.alerts
        if row.alert_type == AlertType.ANOMALY and (
            row.message == original
            or (row.message.startswith(prefixes)
                and row.message.endswith(f" [Original trigger: {trigger}]"))
        )
    ]
    return matches[0] if len(matches) == 1 else None


def _status_history(previous, current, features=None):
    """Keep actual status changes separate from repeated scores and metadata updates."""
    history = list(features.get("status_history", [])) if isinstance(features, dict) else []
    for state in (previous, current):
        if state is not None and (not history or history[-1] != state.value):
            history.append(state.value)
    return history


def score_and_persist_transaction(
    *,
    session,
    anomaly_model,
    tx_hash: str,
    source_chain: Optional[str],
    destination_chain: Optional[str],
    value: Optional[float],
    sender: Optional[str],
    receiver: Optional[str],
    timestamp: datetime,
    status: TransactionStatus = TransactionStatus.PENDING,
    bridge_id: Optional[int] = None,
    asset_symbol: Optional[str] = "QIE",
    asset_address: Optional[str] = None,
) -> Dict[str, Any]:
    """Score and persist one transaction inside the caller's DB session.

    The caller owns the transaction. Events must be emitted only after the
    caller's session context exits successfully and commits.

    Re-score semantics & idempotency:
    - Unknown `value=None` is passed verbatim to the ML layer (never coerced
      to `0.0`), preserving honest distinction between missing amounts and
      genuine 0-QIE contract calls.
    - Transaction: If an existing transaction exists for `tx_hash`, its status
      and newly enriched fields are updated. If the model is unavailable on
      re-score, prior valid `anomaly_score` and `is_flagged` are preserved.
    - AnomalyDetection: Exactly one row per transaction, ever. On re-score, the
      existing row is updated in place while retaining the first alerting
      trigger (`alert_trigger_reason` / `initial_reason`) inside `features_used`
      for audit provenance.
    - Alert: If an UNRESOLVED automatic alert exists and the score
      remains alerting (Medium+), its severity and message are updated in place
      while retaining the original trigger reason. If the score drops below the
      alert threshold, the alert is auto-resolved while preserving its last
      alerting severity tier (Critical/High/Medium). If the existing alert is
      already RESOLVED, create NO new alert. Manual reports are independent.
    - Reason & Message truncation: Capped at 500 characters with ellipsis.
    - Bridge association: `bridge_id` is set ONLY on a real sender/receiver
      address match against known bridges, or NULL otherwise.
    """
    scoring_transaction = SimpleNamespace(
        value=float(value) if value is not None else None,
        sender=sender,
        receiver=receiver,
        timestamp=timestamp,
        tx_hash=tx_hash,
        asset_symbol=asset_symbol,
        asset_address=asset_address,
    )
    score_result = anomaly_model.score(scoring_transaction)
    model_unavailable = bool(
        score_result.get("model_unavailable")
        or score_result.get("risk_score") is None
    )

    transaction = session.query(Transaction).filter_by(tx_hash=tx_hash).first()
    previous_status = transaction.status if transaction is not None else None
    if (previous_status == TransactionStatus.PENDING and transaction.sender == transaction.receiver == "unknown"
            and transaction.destination_chain == "unknown" and transaction.value == 0):
        # Manual reports can create a placeholder without observing a pending transfer.
        previous_status = None

    if transaction is not None:
        for name, new_value in {
            "value": value,
            "sender": sender,
            "receiver": receiver,
            "source_chain": source_chain,
            "destination_chain": destination_chain,
            "bridge_id": bridge_id,
            "asset_symbol": asset_symbol,
            "asset_address": asset_address,
        }.items():
            if new_value is not None:
                setattr(transaction, name, new_value)
        if status != TransactionStatus.PENDING:
            transaction.timestamp = timestamp

    if model_unavailable:
        if transaction is not None and transaction.anomaly_score is not None:
            risk_score = transaction.anomaly_score
            flagged = transaction.is_flagged
            severity = severity_from_score(risk_score)
            transaction.status = status
            session.flush()

            existing_detection = session.query(AnomalyDetection).filter_by(
                transaction_id=transaction.id
            ).first()
            existing_alert = automatic_alert_for(existing_detection)
            features = existing_detection.features_used if existing_detection else None
            history = _status_history(previous_status, status, features)
            if existing_detection is not None and len(history) > 1:
                stored = features if isinstance(features, dict) else {}
                existing_detection.features_used = {**stored, "status_history": history}

            unavailable_score = dict(score_result)
            unavailable_score.update({
                "risk_score": risk_score,
                "severity": severity,
                "initial_reason": features.get("initial_reason") if isinstance(features, dict) else None,
                "reason": (
                    existing_detection.reason
                    if existing_detection
                    else score_result.get("reason")
                ),
                "model_unavailable": True,
            })
            return {
                "transaction": transaction,
                "detection": existing_detection,
                "alert": existing_alert,
                "automatic_alert": existing_alert,
                "score": unavailable_score,
                "status_history": history,
            }

        severity = "low"
        if transaction is None:
            if bridge_id is None and (sender or receiver):
                known_addresses = [a for a in (sender, receiver) if a]
                bridge = session.query(Bridge).filter(
                    Bridge.address.in_(known_addresses)
                ).first()
                bridge_id = bridge.id if bridge is not None else None
            transaction = Transaction(
                tx_hash=tx_hash,
                bridge_id=bridge_id,
                source_chain=source_chain,
                destination_chain=destination_chain,
                value=value,
                asset_symbol=asset_symbol,
                asset_address=asset_address,
                sender=sender,
                receiver=receiver,
                timestamp=timestamp,
                status=status,
            )
            session.add(transaction)
            session.flush()
            transaction.anomaly_score = None
            transaction.is_flagged = False
        else:
            transaction.status = status
            if transaction.anomaly_score is None:
                transaction.anomaly_score = None
                transaction.is_flagged = False

        session.flush()
        unavailable_reason = "model_unavailable"
        if sender is None:
            unavailable_reason += "; raw entry (volume unavailable)"
        unavailable_score = dict(score_result)
        unavailable_score.update({
            "risk_score": None,
            "severity": severity,
            "reason": unavailable_reason,
            "model_unavailable": True,
        })
        return {
            "transaction": transaction,
            "detection": None,
            "alert": None,
            "automatic_alert": None,
            "score": unavailable_score,
            "status_history": _status_history(previous_status, status),
        }

    # Model is available
    risk_score = float(score_result["risk_score"])
    severity = severity_from_score(risk_score)
    flagged = is_alerting_severity(severity)

    if transaction is None:
        if bridge_id is None and (sender or receiver):
            known_addresses = [a for a in (sender, receiver) if a]
            bridge = session.query(Bridge).filter(
                Bridge.address.in_(known_addresses)
            ).first()
            bridge_id = bridge.id if bridge is not None else None
        transaction = Transaction(
            tx_hash=tx_hash,
            bridge_id=bridge_id,
            source_chain=source_chain,
            destination_chain=destination_chain,
            value=value,
            asset_symbol=asset_symbol,
            asset_address=asset_address,
            sender=sender,
            receiver=receiver,
            timestamp=timestamp,
            status=status,
            anomaly_score=risk_score,
            is_flagged=flagged,
        )
        session.add(transaction)
    else:
        transaction.anomaly_score = risk_score
        transaction.is_flagged = flagged
        transaction.status = status

    session.flush()

    feature_names = (
        anomaly_model.feature_extractor.get_feature_names()
        if getattr(anomaly_model, "feature_extractor", None)
        else []
    )
    features = score_result.get("features") or []
    features_used: Dict[str, Any] = {
        name: float(feature_value)
        for name, feature_value in zip(feature_names, features)
    }
    raw_entry = sender is None
    features_used["volume_available"] = value is not None
    features_used["sender_available"] = sender is not None
    features_used["receiver_available"] = receiver is not None
    features_used["chains_available"] = (
        source_chain is not None and destination_chain is not None
    )
    if "flagged_wallet_match" in score_result:
        features_used["flagged_wallet_match"] = bool(score_result["flagged_wallet_match"])
    if score_result.get("traffic_sensitivity") is not None:
        features_used["traffic_sensitivity"] = float(score_result["traffic_sensitivity"])
    if score_result.get("volume_comparison") is not None:
        features_used["volume_comparison"] = score_result["volume_comparison"]

    reason = score_result.get("reason")
    if raw_entry:
        marker = "raw entry (volume unavailable)"
        reason = f"{reason}; {marker}" if reason else marker
    reason = _truncate_text(reason, 500)

    # AnomalyDetection: exactly one row per transaction, preserving real alert trigger provenance.
    detection = session.query(AnomalyDetection).filter_by(
        transaction_id=transaction.id
    ).first()
    existing_alert = automatic_alert_for(detection)
    history = _status_history(previous_status, status, detection.features_used if detection else None)
    if len(history) > 1:
        features_used["status_history"] = history
    features_used["automatic_alert_id"] = existing_alert.id if existing_alert else None
    if detection is None:
        prev_alert_triggered = False
        initial_reason = reason
        alert_trigger_reason = reason if flagged else None
        features_used["initial_reason"] = initial_reason
        features_used["initial_score"] = risk_score
        features_used["initial_severity"] = severity
        features_used["alert_triggered"] = flagged
        if alert_trigger_reason is not None:
            features_used["alert_trigger_reason"] = alert_trigger_reason
            features_used["alert_trigger_score"] = risk_score
            features_used["alert_trigger_severity"] = severity
        features_used["rescore_count"] = 0
        detection = AnomalyDetection(
            transaction_id=transaction.id,
            anomaly_score=risk_score,
            confidence=float(score_result.get("confidence", 0)),
            features_used=features_used,
            model_version=str(score_result.get("model_version", "unknown")),
            severity=_severity_enum(severity),
            reason=reason,
        )
        session.add(detection)
    else:
        prev_features = (
            dict(detection.features_used)
            if isinstance(detection.features_used, dict)
            else {}
        )
        prev_initial_severity = prev_features.get(
            "initial_severity",
            detection.severity.value if detection.severity else "low",
        )
        prev_alert_triggered = bool(
            prev_features.get("alert_triggered")
            or is_alerting_severity(str(prev_initial_severity))
        )
        prev_trigger_reason = prev_features.get("alert_trigger_reason")

        if prev_alert_triggered:
            alert_trigger_reason = (
                prev_trigger_reason
                or prev_features.get("initial_reason")
                or detection.reason
                or reason
            )
            initial_reason = alert_trigger_reason
            initial_score = prev_features.get(
                "alert_trigger_score",
                prev_features.get("initial_score", detection.anomaly_score),
            )
            initial_severity = prev_features.get(
                "alert_trigger_severity",
                prev_initial_severity,
            )
            alert_triggered = True
        elif flagged:
            # First time this transaction crosses into an alerting tier (e.g. 10 -> 85).
            # Capture the actual threshold-crossing reason instead of the earlier routine score.
            alert_trigger_reason = reason
            initial_reason = reason
            initial_score = risk_score
            initial_severity = severity
            alert_triggered = True
        else:
            alert_trigger_reason = None
            initial_reason = prev_features.get("initial_reason") or detection.reason or reason
            initial_score = prev_features.get("initial_score", detection.anomaly_score)
            initial_severity = prev_initial_severity
            alert_triggered = False

        features_used["initial_reason"] = initial_reason
        features_used["initial_score"] = initial_score
        features_used["initial_severity"] = initial_severity
        features_used["alert_triggered"] = alert_triggered
        if alert_trigger_reason is not None:
            features_used["alert_trigger_reason"] = alert_trigger_reason
            features_used["alert_trigger_score"] = initial_score
            features_used["alert_trigger_severity"] = initial_severity
        features_used["rescore_count"] = int(prev_features.get("rescore_count", 0)) + 1

        detection.anomaly_score = risk_score
        detection.confidence = float(score_result.get("confidence", 0))
        detection.features_used = features_used
        detection.model_version = str(score_result.get("model_version", "unknown"))
        detection.severity = _severity_enum(severity)
        detection.reason = reason

    raw_alert_message = (
        f"Anomaly score {risk_score:.2f} ({severity}): "
        f"{score_result.get('reason', 'flagged by ML model')}"
    )
    alert_message = _truncate_text(raw_alert_message, 500)

    alert = None
    if existing_alert is not None:
        if not existing_alert.is_resolved:
            prior_trigger = alert_trigger_reason or initial_reason or existing_alert.message
            if not flagged:
                # Preserve the last alerting tier (Critical/High/Medium) when auto-resolving.
                existing_alert.is_resolved = True
                existing_alert.resolved_at = _utc_now_naive()
                suffix = f" [Original trigger: {prior_trigger}]" if prior_trigger else ""
                existing_alert.message = _truncate_text(
                    f"Automatically resolved: score below alert threshold. {alert_message}{suffix}",
                    500,
                )
            else:
                existing_alert.severity = _severity_enum(severity)
                if prior_trigger and prior_trigger != reason:
                    existing_alert.message = _truncate_text(
                        f"{alert_message} [Original trigger: {prior_trigger}]",
                        500,
                    )
                else:
                    existing_alert.message = alert_message
            alert = existing_alert
        else:
            # Resolved alert: operator has already acted. Create NO new alert.
            alert = None
    elif flagged and (not prev_alert_triggered or not transaction.alerts):
        # An ambiguous historical trigger must not produce a duplicate on rescore.
        alert = Alert(
            transaction=transaction,
            alert_type=AlertType.ANOMALY,
            severity=_severity_enum(severity),
            message=alert_message,
        )
        session.add(alert)
        session.flush()
        # Assign a fresh dict so SQLAlchemy persists the generated ID in JSON.
        detection.features_used = {**features_used, "automatic_alert_id": alert.id}

    session.flush()

    canonical_score = dict(score_result)
    canonical_score.update({
        "risk_score": risk_score,
        "severity": severity,
        "reason": reason,
        "initial_reason": alert_trigger_reason or initial_reason,
        "model_unavailable": False,
    })
    return {
        "transaction": transaction,
        "detection": detection,
        "alert": alert,
        # The worker also publishes the state of previously resolved alerts.
        "automatic_alert": existing_alert or alert,
        "score": canonical_score,
        "status_history": history,
    }


def rescore_unscored_transactions(
    *,
    session,
    anomaly_model,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """
    Recover transactions that were persisted with `anomaly_score IS NULL`
    during an ML model outage once a trained model becomes available.
    """
    if hasattr(anomaly_model, "is_loaded") and not anomaly_model.is_loaded():
        return []

    unscored = (
        session.query(Transaction)
        .filter(Transaction.anomaly_score.is_(None))
        .order_by(Transaction.timestamp.asc(), Transaction.id.asc())
        .limit(limit)
        .all()
    )
    recovered: List[Dict[str, Any]] = []
    for tx in unscored:
        res = score_and_persist_transaction(
            session=session,
            anomaly_model=anomaly_model,
            tx_hash=tx.tx_hash,
            source_chain=tx.source_chain,
            destination_chain=tx.destination_chain,
            value=tx.value,
            sender=tx.sender,
            receiver=tx.receiver,
            timestamp=tx.timestamp,
            status=tx.status,
            bridge_id=tx.bridge_id,
            asset_symbol=tx.asset_symbol,
            asset_address=tx.asset_address,
        )
        if not res["score"].get("model_unavailable"):
            recovered.append(res)
    return recovered
