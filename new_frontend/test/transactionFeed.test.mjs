import assert from 'node:assert/strict';
import test from 'node:test';
import { initialFeed, observedStatuses, transactionFeed, TX_PAGE_SIZE } from '../src/lib/transactionFeed.mjs';

const row = (id, status = 'pending') => ({ id, full_hash: 'tx-' + id, status, severity: 'low' });
const history = (rows, total = rows.length) => ({ type: 'history', rows, total });
const pause = { type: 'pause', at: 1000 };
const start = transactionFeed(initialFeed, history([row(1)]));

test('pause preserves visible rows, total and clock while the live feed advances', () => {
    const frozen = transactionFeed(start, pause);
    const settled = { ...row(1, 'confirmed'), status_history: ['pending', 'confirmed'] };
    const updated = transactionFeed(frozen, { type: 'event', row: settled, isUpdate: true });
    const alerted = transactionFeed(updated, { type: 'anomaly', hash: 'tx-1', severity: 'critical' });
    assert.equal(alerted.total, 1);
    assert.equal(alerted.rows[0].severity, 'critical');
    const incoming = transactionFeed(alerted, { type: 'event', row: row(2) });
    assert.deepEqual(incoming.snapshot, { rows: start.rows, total: 1, at: 1000 });
    assert.equal(incoming.snapshot.rows[0].severity, 'low');
    assert.equal(incoming.snapshot.rows[0].status, 'pending');
    assert.equal(incoming.total - incoming.snapshot.total, 1);
    const resumed = transactionFeed(incoming, { type: 'resume' });
    assert.equal(resumed.snapshot, null);
    assert.deepEqual(resumed.rows.map(item => item.status), ['pending', 'confirmed']);
    assert.equal(resumed.total, 2);
});

test('history and socket arrivals count the same movement once in either order', () => {
    const update = history([row(2), row(1)]);
    const event = { type: 'event', row: row(2) };
    for (const actions of [[update, event], [event, history([row(1)]), update], [event, event]]) {
        const state = [pause, ...actions].reduce(transactionFeed, start);
        assert.equal(state.total - state.snapshot.total, 1);
        assert.deepEqual(state.rows.map(item => item.id), [2, 1]);
    }
});

test('polling catches up on the count without shifting a frozen later page', () => {
    const state = [
        history([row(1)], 16), pause,
        { type: 'event', row: row(18), laterPage: true },
        { type: 'event', row: row(17), laterPage: true, isUpdate: true },
        history([row(5), row(4)], 20),
    ].reduce(transactionFeed, initialFeed);
    assert.equal(state.total - state.snapshot.total, 4);
    assert.equal(state.snapshot.rows[0].id, 1);
    assert.equal(state.rows[0].id, 5);
    assert.equal(transactionFeed(state, { type: 'reset' }), initialFeed);
});

test('a long pause retains one bounded page and counts beyond the demo buffer', () => {
    for (const demo of [true, false]) {
        let state = transactionFeed(start, pause);
        for (let id = 2; id <= 130; id++) state = transactionFeed(state, { type: 'event', demo, row: row(id) });
        assert.equal(state.rows.length, demo ? 60 : TX_PAGE_SIZE);
        assert.equal(state.snapshot.rows[0].id, 1);
        assert.equal(state.rows[0].id, 130);
        assert.equal(state.total - state.snapshot.total, 129);
    }
});

test('a rekeyed token keeps its movement ID and does not inherit a sibling lifecycle', () => {
    const token = { ...row(1, 'failed'), full_hash: 'tx-1#log0', status_history: ['pending', 'failed'] };
    const state = [
        pause, { type: 'event', row: token, isUpdate: true },
        { type: 'event', row: { ...row(2, 'confirmed'), full_hash: 'tx-1' } },
    ].reduce(transactionFeed, start);
    assert.deepEqual(state.rows.map(item => item.status_history), [['confirmed'], ['pending', 'failed']]);
    assert.equal(state.total - state.snapshot.total, 1);
});

test('only observed states are rendered, including after an unscored history refresh', () => {
    const known = { ...row(1, 'failed'), status_history: ['pending', 'failed'] };
    assert.deepEqual(observedStatuses(row(1, 'failed'), known), ['pending', 'failed']);
    assert.deepEqual(observedStatuses(row(2, 'failed'), known), ['failed']);
    assert.deepEqual(observedStatuses({ ...row(1, 'confirmed'), is_update: true }), ['confirmed']);
    assert.deepEqual(observedStatuses({ ...known, status: 'confirmed' }), ['confirmed']);
    assert.deepEqual(observedStatuses({ status: null }), []);
    assert.deepEqual(observedStatuses({}), []);
});
