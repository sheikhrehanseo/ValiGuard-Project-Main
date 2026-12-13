import { ArrowRight, CircleCheck, CircleX, Clock3, Pause, Play } from 'lucide-react';
import { observedStatuses } from '../lib/transactionFeed.mjs';

const icons = { pending: Clock3, confirmed: CircleCheck, failed: CircleX };

export function TransactionLifecycle({ tx }) {
    const steps = observedStatuses(tx);
    if (!steps.length) return <span className="text-xs text-slate-400">Status unknown</span>;
    return <ol className="transaction-lifecycle" aria-label="Observed transaction states">
        {steps.map((status, index) => {
            const Icon = icons[status];
            return <li key={index} data-status={status} aria-current={index === steps.length - 1 ? 'step' : undefined}>
                {index > 0 && <ArrowRight aria-hidden="true" />}
                <Icon aria-hidden="true" />{status}
            </li>;
        })}
    </ol>;
}

export function FeedToggle({ paused, arrivals, onToggle }) {
    const Icon = paused ? Play : Pause;
    return <div className="feed-toggle">
        {paused && <div role="status">
            <strong>Feed paused</strong> · {arrivals} new {arrivals === 1 ? 'transaction' : 'transactions'}
            <small>Only this list is paused.</small>
        </div>}
        <button type="button" onClick={onToggle}>
            <Icon aria-hidden="true" />{paused ? 'Resume feed' : 'Pause feed'}
        </button>
    </div>;
}
