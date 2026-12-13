// Movement suffixes identify a database record, not a separate on-chain transaction.
export function parentHash(hash) {
    return (hash || '').replace(/#(?:log|tt|msg)\d+$/, '');
}

export function copyableValue(value) {
    const text = typeof value === 'string' ? value.trim() : '';
    return !text || /\.\.\.|…|^—$/.test(text) ? '' : text;
}

const readings = {
    available: ['Available', 'ok'],
    empty: ['Monitoring · Empty', 'ok'],
    degraded: ['Degraded', 'warning'],
    unavailable: ['Unavailable', 'error'],
    unknown: ['Unknown', 'muted'],
};

export function feedReadings({ backend, node, feeds, model, transport, authenticated, demo }) {
    const online = backend === 'online';
    const unknown = backend === 'offline' ? readings.unavailable : readings.unknown;
    function source(name) {
        if (!online) return unknown;
        const state = feeds?.[name];
        return Object.hasOwn(readings, state) ? readings[state] : readings.unknown;
    }
    const items = [
        ['QIE RPC', !online || node == null ? unknown : node ? ['Connected', 'ok'] : ['Offline', 'error']],
        ['Tendermint mempool', source('tendermint_mempool')],
        ['EVM mempool', source('evm_mempool')],
        ['EVM receipts', source('evm_receipts')],
        ['WebSocket', !authenticated ? ['Sign in', 'muted'] : transport === 'websocket' ? ['Connected', 'ok']
            : transport === 'polling' ? ['Socket polling', 'warning']
            : online ? ['Polling API', 'warning'] : unknown],
        ['AI model', !online || model == null ? unknown : model ? ['Loaded', 'ok'] : readings.unavailable],
    ];
    return items.map(([label, reading]) => {
        const [status, tone] = demo ? ['Demo', 'muted'] : reading;
        return { label, status, tone };
    });
}
