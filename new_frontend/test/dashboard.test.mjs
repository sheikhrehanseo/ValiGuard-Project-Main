import test from 'node:test';
import assert from 'node:assert/strict';
import { copyableValue, parentHash, feedReadings } from '../src/lib/dashboard.mjs';

test('copy uses the parent on-chain hash for each movement type including zero', () => {
    const evm = '0x' + 'aB'.repeat(32);
    const ibc = 'FD'.repeat(32);
    assert.equal(parentHash(evm + '#log0'), evm);
    assert.equal(parentHash(evm + '#tt12'), evm);
    assert.equal(parentHash(ibc + '#msg1'), ibc);
    assert.equal(parentHash(evm), evm);
    assert.equal(parentHash(undefined), '');
});

test('copy controls withhold placeholders and shortened addresses', () => {
    for (const value of [undefined, '', '—', '0x123...45', 'qie12…abc']) {
        assert.equal(copyableValue(value), '');
    }
    assert.equal(copyableValue('0xAbCd'), '0xAbCd');
});

const live = {
    backend: 'online', node: true, model: true, transport: 'websocket', authenticated: true,
    feeds: { tendermint_mempool: 'empty', evm_mempool: 'unavailable', evm_receipts: 'degraded' },
};

test('health distinguishes empty mempools, unavailable sources and degraded receipts', () => {
    const rows = feedReadings(live);
    assert.deepEqual(rows.map(row => row.tone), ['ok', 'ok', 'error', 'warning', 'ok', 'ok']);
    assert.match(rows[1].status, /Empty/);
    assert.equal(rows[2].status, 'Unavailable');
    assert.equal(rows[3].status, 'Degraded');
});

test('missing telemetry, disconnected sockets and demo data never imply healthy monitoring', () => {
    const rows = feedReadings({ ...live, feeds: null, transport: null, node: null, model: false });
    assert.deepEqual(rows.map(row => row.status), [
        'Unknown', 'Unknown', 'Unknown', 'Unknown', 'Polling API', 'Unavailable',
    ]);
    assert.ok(feedReadings({ ...live, demo: true }).every(row => row.status === 'Demo'));
    assert.ok(feedReadings({ ...live, backend: 'offline', transport: null }).every(row => row.tone === 'error'));
    assert.equal(feedReadings({ ...live, transport: 'polling' })[4].status, 'Socket polling');
    assert.equal(feedReadings({ ...live, authenticated: false })[4].status, 'Sign in');
});
