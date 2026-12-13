export const TX_PAGE_SIZE = 15;
export const initialFeed = { rows: [], total: 0, snapshot: null, loaded: false };

// No synthetic pending step for a settled transaction, even for an update.
// An unscored movement can have live evidence but no stored detection yet.
const states = ['pending', 'confirmed', 'failed'];

export function observedStatuses(tx, prior) {
    const current = tx.status;
    if (!states.includes(current)) return [];
    const recorded = tx.status_history;
    if (Array.isArray(recorded) && recorded.length > 1 && recorded.at(-1) === current &&
        recorded.every(status => states.includes(status))) return recorded;
    if (tx.id != null && prior?.id === tx.id && prior.status_history?.at(-1) === current) {
        return prior.status_history;
    }
    return [current];
}

function sameMovement(a, b) {
    return a.id != null && b.id != null ? a.id === b.id : a.full_hash === b.full_hash;
}

function withHistory(row, previous) {
    return { ...row, status_history: observedStatuses(row, previous) };
}

// Only the visible snapshot freezes. The live page stays bounded and keeps
// receiving polling results, score changes and settlement events.
export function transactionFeed(state, action) {
    const { rows, total } = state;
    switch (action.type) {
        case 'pause':
            return { ...state, snapshot: { rows, total, at: action.at } };
        case 'resume':
            return { ...state, snapshot: null };
        case 'reset':
            return initialFeed;
        case 'seed':
            return state.loaded ? state : { ...state, rows: action.rows, total: action.rows.length, loaded: true };
        case 'history':
            // A poll started before an insert can finish after the socket event.
            if (state.snapshot && action.total < total) return state;
            return {
                ...state, loaded: true, total: action.total,
                rows: action.rows.map(row => withHistory(row, rows.find(old => sameMovement(row, old)))),
            };
        case 'event': {
            const previous = rows.find(old => sameMovement(action.row, old));
            const row = withHistory(action.row, previous);
            const count = action.isUpdate || previous ? total : total + 1;
            if (action.laterPage) return { ...state, total: count };
            const rest = rows.filter(old => !sameMovement(row, old));
            return { ...state, total: count, rows: [row, ...rest].slice(0, action.demo ? 60 : TX_PAGE_SIZE) };
        }
        case 'anomaly':
            return {
                ...state, rows: rows.map(tx => tx.full_hash === action.hash
                    ? { ...tx, severity: action.severity, model_unavailable: false } : tx),
            };
        default:
            return state;
    }
}
