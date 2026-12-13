import { formatHumanReason } from './reasonFormat.mjs';

export function formatAlertReasons(alert) {
    // Manual and unidentified historical messages may contain model-like text.
    const automatic = alert.alert_origin === 'automatic' || !alert.alert_origin;
    const original = alert.trigger_reason || (automatic ? alert.initial_reason : alert.message) || alert.reason || alert.message;
    const trigger = automatic ? formatHumanReason(original) : original;
    const latest = alert.model_reason ?? (!alert.alert_origin ? alert.reason : null);
    const assessment = latest ? formatHumanReason(latest) : null;
    return {
        label: automatic ? 'Original trigger' : 'Alert reason',
        trigger: trigger || 'Reason unavailable',
        assessment: assessment !== trigger ? assessment : null,
    };
}

export function removeResolvedAlert(alerts, id) {
    return alerts.filter(alert => (alert.alert_id ?? alert.id) !== id);
}

export function updateAlertAssessments(alerts, tx) {
    if (!tx.tx_hash || tx.model_unavailable || !tx.reason) return alerts;
    return alerts.map(alert => alert.tx_hash === tx.tx_hash
        ? { ...alert, model_reason: tx.reason, anomaly_score: tx.anomaly_score }
        : alert);
}

export function activeAlertPreview(live, history) {
    const byId = new Map();
    for (const alert of [...live, ...history]) {
        const id = alert.alert_id ?? alert.id;
        if (!byId.has(id)) byId.set(id, alert);
    }
    return [...byId.values()].filter(alert => !alert.is_resolved);
}
