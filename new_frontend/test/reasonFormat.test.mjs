import assert from 'node:assert/strict';
import test from 'node:test';
import { formatHumanReason } from '../src/lib/reasonFormat.mjs';
import { activeAlertPreview, formatAlertReasons, removeResolvedAlert, updateAlertAssessments } from '../src/lib/alerts.mjs';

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

test('manual explanations stay verbatim alongside the latest ML assessment', () => {
    const message = 'Bridge sender mismatch; check address aBC. [Original trigger: operator report]';
    const alert = {
        alert_origin: 'manual', message, trigger_reason: message,
        model_reason: 'Transaction within normal parameters',
    };
    assert.deepEqual(formatAlertReasons(alert), {
        label: 'Alert reason', trigger: message, assessment: 'Transaction within normal parameters',
    });
    assert.equal(formatAlertReasons({ ...alert, model_reason: null }).assessment, null);
    assert.equal(formatAlertReasons({ alert_origin: 'unknown', message }).trigger, message);
});

test('resolved automatic alerts lead with the original trigger and show the new assessment once', () => {
    const alert = {
        alert_origin: 'automatic', is_resolved: true,
        trigger_reason: '10.0x volume spike vs. baseline',
        model_reason: 'Transaction within normal parameters',
    };
    assert.deepEqual(formatAlertReasons(alert), {
        label: 'Original trigger',
        trigger: '10.0× higher transfer value than the recent network baseline',
        assessment: 'Transaction within normal parameters',
    });
    assert.equal(formatAlertReasons({ ...alert, model_reason: alert.trigger_reason }).assessment, null);
});

test('resolving one alert leaves other notifications for the same transaction visible', () => {
    const manual = { id: 1, tx_hash: 'tx' };
    const automatic = { alert_id: 2, tx_hash: 'tx' };
    assert.deepEqual(removeResolvedAlert([manual, automatic], 2), [manual]);
    assert.deepEqual(removeResolvedAlert([manual, automatic], 1), [automatic]);
    assert.deepEqual(activeAlertPreview([automatic], [automatic, manual]), [automatic, manual]);
});

test('live rescoring changes only the assessment shared by alerts on that transaction', () => {
    const manual = { tx_hash: 'tx', alert_origin: 'manual', trigger_reason: 'Sender mismatch', severity: 'high' };
    const other = { tx_hash: 'other' };
    const tx = { tx_hash: 'tx', reason: 'Within normal parameters', anomaly_score: 13 };
    const [updated, unchanged] = updateAlertAssessments([manual, other], tx);
    assert.equal(unchanged, other);
    assert.deepEqual(updated, { ...manual, model_reason: tx.reason, anomaly_score: 13 });
    assert.equal(formatAlertReasons(updated).trigger, manual.trigger_reason);
    assert.equal(updateAlertAssessments([updated], { ...tx, model_unavailable: true })[0], updated);
});
