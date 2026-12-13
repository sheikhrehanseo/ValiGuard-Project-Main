import assert from 'node:assert/strict';
import test from 'node:test';
import {
    appendInference, formatAmount, frequencyEvidence, inferenceStats, movementLabel, timingEvidence, volumeEvidence,
} from '../src/lib/inference.mjs';

const scored = ms => ({ anomaly_score: 0, inference_latency_ms: ms });

test('unscored, unavailable and untimed transactions do not create a reading', () => {
    const empty = [];
    for (const event of [
        { ...scored(3), model_unavailable: true }, { ...scored(2), anomaly_score: null },
        { inference_latency_ms: 300 }, { anomaly_score: 98, latency_ms: 90 },
        ...[undefined, null, -1, '2', NaN, Infinity].map(scored),
    ]) assert.equal(appendInference(empty, event), empty);
    assert.equal(inferenceStats(empty), null);
    assert.deepEqual(appendInference(empty, scored(0)), [0]);
});

test('statistics use nearest-rank P95 and the strict under-100 ms target', () => {
    const samples = [100, ...Array(17).fill(1), 110, 3];
    assert.deepEqual(inferenceStats(samples), {
        count: 20, latest: 3, average: 11.5, p95: 100, maximum: 110, violations: 2,
    });
    assert.equal(samples.at(-1), 3);
    assert.equal(inferenceStats([99.999]).violations, 0);
});

test('the session retains only the latest 100 measured events in arrival order', () => {
    let samples = [999];
    for (let i = 100; i >= 1; i--) samples = appendInference(samples, scored(i));
    assert.deepEqual(inferenceStats(samples), {
        count: 100, latest: 1, average: 50.5, p95: 95, maximum: 100, violations: 1,
    });
    assert.equal(inferenceStats(appendInference(samples, scored(5))).violations, 0);
});

test('movement labels distinguish a parent, log zero and indexed transfers', () => {
    assert.equal(movementLabel({ tx_hash: '0x123' }), null);
    assert.equal(movementLabel({ features_used: { token_log_index: 0 } }), 'Token log #0');
    assert.equal(movementLabel({ tx_hash: '0x123#log2' }), 'Token log #2');
    assert.equal(movementLabel({ tx_hash: '0x123#tt20' }), 'Token transfer index #20');
    assert.equal(movementLabel({ tx_hash: '0x123#msg4' }), 'Message index #4');
});

test('missing or cold-start volume history never becomes a measured multiplier', () => {
    const tx = { value: 50000, asset_symbol: 'USDC', features_used: { value_normalized: 2 } };
    assert.deepEqual(volumeEvidence(tx), { reference: 'Not recorded' });
    assert.deepEqual(volumeEvidence({ ...tx, value: null }), { reference: 'Amount unavailable' });
    assert.deepEqual(volumeEvidence({ ...tx, value: 0 }), { reference: 'No positive transfer' });
    tx.features_used.volume_comparison = { sample_count: 0 };
    assert.deepEqual(volumeEvidence(tx), { reference: 'No earlier positive transfers' });
});

test('volume evidence displays the stored reference, method, sample size and asset', () => {
    const comparison = { sample_count: 5, method: 'median', reference: 450, ratio: 12 };
    const tx = { value: 5400, asset_symbol: 'QIE', features_used: { volume_comparison: comparison } };
    assert.deepEqual(volumeEvidence(tx), {
        reference: '450 QIE', note: 'Median of 5 earlier positive transfers of this asset', ratio: '12×',
    });
    Object.assign(comparison, { sample_count: 12, method: 'percentile', percentile: 95 });
    assert.match(volumeEvidence(tx).note, /^P95 of 12 /);
    assert.equal(formatAmount(1e-15, 'QIE'), '1e-15 QIE');
    assert.equal(formatAmount(null, 'QIE'), 'Unavailable');
});

test('sender evidence preserves missing, rare and capped frequency values', () => {
    assert.equal(frequencyEvidence({}), 'Not recorded');
    assert.equal(frequencyEvidence({ sender_available: false, frequency_deviation: 0 }), 'Sender unavailable');
    assert.equal(frequencyEvidence({ frequency_deviation: -1 }), 'First or rare sender');
    assert.equal(frequencyEvidence({ frequency_deviation: 0 }), 'No deviation recorded');
    assert.equal(frequencyEvidence({ frequency_deviation: 1.5 }), '2.5× expected');
    assert.equal(frequencyEvidence({ frequency_deviation: 10 }), 'At least 11× expected');
});

test('time evidence recovers the saved UTC minute and weekday on either side of midnight', () => {
    const time = (day, minutes) => timingEvidence({
        hour_sin: Math.sin(2 * Math.PI * minutes / 1440), hour_cos: Math.cos(2 * Math.PI * minutes / 1440),
        day_sin: Math.sin(2 * Math.PI * day / 7), day_cos: Math.cos(2 * Math.PI * day / 7),
    });
    assert.equal(time(6, 1439), 'Sun · 23:59');
    assert.equal(time(0, 0), 'Mon · 00:00');
    assert.equal(time(2, 307), 'Wed · 05:07');
    assert.equal(timingEvidence({}), 'Not recorded');
    assert.equal(timingEvidence({ hour_sin: 0, hour_cos: 0, day_sin: 0, day_cos: 1 }), 'Not recorded');
});
