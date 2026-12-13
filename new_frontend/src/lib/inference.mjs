export const TARGET_MS = 100;
export const SAMPLE_LIMIT = 100;

// Only new_transaction events carry measured inference time. An alert or a
// refreshed history row for that same execution must not add another sample.
export function appendInference(samples, tx) {
    const time = tx.inference_latency_ms;
    if (tx.model_unavailable || !Number.isFinite(tx.anomaly_score) ||
        !Number.isFinite(time) || time < 0) return samples;
    return [...samples.slice(1 - SAMPLE_LIMIT), time];
}

export function inferenceStats(samples) {
    const count = samples.length;
    if (!count) return null;
    const ordered = [...samples].sort((a, b) => a - b);
    return {
        count, latest: samples.at(-1),
        average: samples.reduce((sum, time) => sum + time, 0) / count,
        p95: ordered[Math.ceil(count * 0.95) - 1],
        maximum: ordered.at(-1),
        violations: samples.filter(time => time >= TARGET_MS).length,
    };
}

export function movementLabel(tx) {
    const index = tx.features_used?.token_log_index;
    if (index != null) return `Token log #${index}`;
    const match = tx.tx_hash?.match(/#(log|tt|msg)(\d+)$/);
    if (!match) return null;
    const label = { log: 'Token log', tt: 'Token transfer index', msg: 'Message index' }[match[1]];
    return `${label} #${match[2]}`;
}

export function formatAmount(amount, symbol) {
    if (!Number.isFinite(amount)) return 'Unavailable';
    const value = amount !== 0 && Math.abs(amount) < 0.000001
        ? String(amount) : amount.toLocaleString('en-US', { maximumFractionDigits: 12 });
    return `${value} ${symbol || 'unknown asset'}`;
}

export function volumeEvidence(tx) {
    const comparison = tx.features_used?.volume_comparison;
    if (tx.value == null) return { reference: 'Amount unavailable' };
    if (tx.value === 0) return { reference: 'No positive transfer' };
    if (comparison?.sample_count === 0) return { reference: 'No earlier positive transfers' };
    if (!Number.isFinite(comparison?.reference) || !Number.isFinite(comparison.ratio)) {
        return { reference: 'Not recorded' };
    }
    const method = comparison.method === 'median' ? 'Median' : `P${comparison.percentile}`;
    return {
        reference: formatAmount(comparison.reference, tx.asset_symbol),
        note: `${method} of ${comparison.sample_count} earlier positive transfers of this asset`,
        ratio: comparison.ratio === 0 ? '<0.01×' : `${comparison.ratio}×`,
    };
}

export function frequencyEvidence(features) {
    const deviation = features.frequency_deviation;
    if (features.sender_available === false) return 'Sender unavailable';
    if (!Number.isFinite(deviation)) return 'Not recorded';
    if (deviation === -1) return 'First or rare sender';
    if (deviation === 0) return 'No deviation recorded';
    // The feature is a deviation from the expected count, capped at 10.
    if (deviation >= 10) return 'At least 11× expected';
    return `${Number((1 + deviation).toFixed(2))}× expected`;
}

// Recover the actual time inputs from the saved features. The transaction's
// displayed timestamp can change on confirmation after a pending score.
export function timingEvidence({ hour_sin, hour_cos, day_sin, day_cos }) {
    if (![hour_sin, hour_cos, day_sin, day_cos].every(Number.isFinite) ||
        (!hour_sin && !hour_cos) || (!day_sin && !day_cos)) return 'Not recorded';
    const position = (sin, cos, period) =>
        (Math.round(Math.atan2(sin, cos) * period / (2 * Math.PI)) + period) % period;
    const minutes = position(hour_sin, hour_cos, 1440);
    const weekday = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][position(day_sin, day_cos, 7)];
    const twoDigits = n => String(n).padStart(2, '0');
    return `${weekday} · ${twoDigits(Math.floor(minutes / 60))}:${twoDigits(minutes % 60)}`;
}
