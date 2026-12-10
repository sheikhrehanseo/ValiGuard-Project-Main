import assert from 'node:assert/strict';
import test from 'node:test';
import { formatHumanReason } from '../src/lib/reasonFormat.mjs';

test('translates raw Isolation Forest debug strings into plain English', () => {
    const out = formatHumanReason(
        'Anomaly score 52.00 (medium): Multivariate Isolation Forest outlier (decision=-0.030, score=52 >= 40)'
    );
    assert.doesNotMatch(out, /decision=/);
    assert.doesNotMatch(out, />= 40/);
    assert.doesNotMatch(out, /Anomaly score/);
    assert.match(out, /Unusual combination of transfer amount, timing, and sender activity/i);
});

test('formats multi-clause reasons cleanly without redundant score wrappers', () => {
    const out = formatHumanReason(
        '12.4x volume spike vs. baseline; off-hours activity (early morning); unusual transaction frequency (4.2x baseline)'
    );
    assert.equal(
        out,
        '12.4× higher transfer value than the recent network baseline • Executed during early-morning off-peak hours (UTC) • Sender activity burst at 4.2× its normal rate'
    );
});

test('handles weekend, rare sender, and auto-resolved alerts cleanly', () => {
    const weekend = formatHumanReason('elevated transaction value; unusual weekend activity; first-time or rare sender address');
    assert.match(weekend, /Large transfer amount/);
    assert.match(weekend, /weekend hours/);
    assert.match(weekend, /first-time or rarely active/i);

    const resolved = formatHumanReason(
        'Automatically resolved: score below alert threshold. Anomaly score 15.00 (low): Transaction within normal parameters [Original trigger: unusual late-night timing]'
    );
    assert.match(resolved, /^Auto-resolved \(below threshold\):/);
    assert.doesNotMatch(resolved, /Original trigger/);
});

