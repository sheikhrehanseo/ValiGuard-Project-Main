"use client";

import { useEffect, useRef, useState } from 'react';
import { ArrowRight, Bell, X } from 'lucide-react';
import { authedFetch } from '../lib/api';
import { parentHash } from '../lib/dashboard.mjs';
import { formatAmount, frequencyEvidence, movementLabel, timingEvidence, volumeEvidence } from '../lib/inference.mjs';
import { formatHumanReason } from '../lib/reasonFormat.mjs';
import CopyValue from './CopyValue';
import { TransactionLifecycle } from './TransactionFeed';
import { observedStatuses } from '../lib/transactionFeed.mjs';

const utc = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'UTC', weekday: 'short', day: 'numeric', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit', second: '2-digit',
});

function Field({ label, children, note }) {
    return <div><dt>{label}</dt><dd>{children}{note && <small>{note}</small>}</dd></div>;
}

function Assessment({ tx, demo }) {
    const features = tx.features_used || {};
    const comparison = volumeEvidence(tx);
    const watchlist = features.flagged_wallet_match;
    const scored = !tx.model_unavailable && Number.isFinite(tx.anomaly_score);
    const tier = tx.severity === 'low' ? 'Normal' : tx.severity;
    const tierOnly = demo && !scored && tier;
    const trigger = features.alert_trigger_reason;
    return <section aria-label="Risk assessment">
        <div className="assessment-summary" data-risk={scored ? tx.severity : 'unscored'}>
            <div>
                <h3>{tierOnly ? 'Sample risk tier' : demo ? 'Sample risk score' : 'Risk score'}</h3>
                <strong className="capitalize">{scored ? tx.anomaly_score : tierOnly || 'Unscored'}</strong>
                {scored && <span> / 100</span>}
            </div>
            {scored && tier && <span className="assessment-tier">{tier}</span>}
        </div>
        <p className="assessment-reason">{scored
            ? formatHumanReason(tx.reason, 'No assessment reason recorded.')
            : tierOnly ? 'This demo record only includes a risk tier.' : 'No model score is available for this transaction.'}</p>
        {scored && trigger && trigger !== tx.reason && (
            <p className="original-trigger"><strong>Original alert trigger</strong> {formatHumanReason(trigger)}</p>
        )}
        {scored && <>
            <h3 className="drawer-section-title">Risk evidence</h3>
            <dl className="drawer-fields">
                <Field label="Historical reference" note={comparison.note}>{comparison.reference}</Field>
                {comparison.ratio && <Field label="Amount vs. reference">{comparison.ratio}</Field>}
                <Field label="Sender activity · 5 min">{frequencyEvidence(features)}</Field>
                <Field label="Model time input (UTC)">{timingEvidence(features)}</Field>
                <Field label="Wallet watchlist">{typeof watchlist !== 'boolean' ? 'Not recorded'
                    : watchlist ? <strong className="text-red-400">Match</strong> : 'No match'}</Field>
                <Field label="Traffic sensitivity">{Number.isFinite(features.traffic_sensitivity)
                    ? `${features.traffic_sensitivity}×` : 'Not recorded'}</Field>
                {tx.model_version && <Field label="Model version">{tx.model_version}</Field>}
            </dl>
        </>}
    </section>;
}

function Transfer({ tx, parseDate }) {
    const hash = parentHash(tx.tx_hash);
    const movement = movementLabel(tx);
    const time = parseDate(tx.timestamp);
    return <section aria-label="Transfer">
        <h3 className="drawer-section-title">Transfer</h3>
        <dl className="drawer-fields">
            <Field label="Observed (UTC)">{time ? utc.format(time) : 'Not recorded'}</Field>
            <Field label="Source">{tx.source_chain || 'Unknown'}</Field>
            <Field label="Destination">{tx.destination_chain || 'Unknown'}</Field>
            {movement && <Field label="Movement">{movement}</Field>}
            <Field label="Transaction hash"><CopyValue label="transaction hash" value={hash}>{hash}</CopyValue></Field>
            <Field label="From"><CopyValue label="sender address" value={tx.sender}>{tx.sender}</CopyValue></Field>
            <Field label="To"><CopyValue label="receiver address" value={tx.receiver}>{tx.receiver}</CopyValue></Field>
            {tx.asset_address && <Field label="Asset identifier">
                <CopyValue label="asset identifier" value={tx.asset_address}>{tx.asset_address}</CopyValue>
            </Field>}
        </dl>
    </section>;
}

export default function TransactionDrawer({ selection, demo, parseDate, onClose, onInspect }) {
    const dialog = useRef(null);
    const [detail, setDetail] = useState(demo ? selection : null);
    const [error, setError] = useState('');
    const [retry, setRetry] = useState(0);

    useEffect(() => {
        const element = dialog.current;
        element.showModal();
        return () => element.close();
    }, []);

    useEffect(() => {
        if (demo) return;
        let disposed = false;
        let timer;
        async function refresh() {
            try {
                const response = await authedFetch(`/api/v1/bridge/history?transaction_id=${selection.id}&limit=1`);
                if (disposed) return;
                const result = response.ok && await response.json();
                if (disposed) return;
                const row = result?.data?.transactions?.[0];
                if (!result?.success || row?.id !== selection.id) throw new Error('Missing transaction');
                setDetail({ ...row, status_history: observedStatuses(row, selection) });
                setError('');
                if (row.status === 'pending' || row.model_unavailable) timer = setTimeout(refresh, 5000);
            } catch {
                if (!disposed) setError('Could not refresh transaction details.');
            }
        }
        // Strict Mode can immediately replay this effect. Only the surviving
        // mount starts a request, and late replies cannot restart polling.
        timer = setTimeout(refresh, 0);
        return () => {
            disposed = true;
            clearTimeout(timer);
        };
    }, [selection, demo, retry]);

    return <dialog ref={dialog} aria-labelledby="transaction-title" className="transaction-drawer"
        onCancel={onClose} onClick={event => { if (event.target === event.currentTarget) onClose(); }}>
        <div className="drawer-content">
            <header>
                <h2 id="transaction-title">Transaction details</h2>
                {demo && <span>Demo data</span>}
                <button type="button" aria-label="Close transaction details" onClick={onClose}><X /></button>
            </header>
            <div className="drawer-scroll">
                {error && <div className="notice" role="status">{error}
                    <button type="button" onClick={() => { setError(''); setRetry(n => n + 1); }}>Retry</button>
                </div>}
                {!detail && !error && <p role="status">Loading transaction…</p>}
                {detail && <>
                    <div className="transfer-heading">
                        <strong>{formatAmount(detail.value, detail.asset_symbol)}</strong>
                        <TransactionLifecycle tx={detail} />
                    </div>
                    <Assessment tx={detail} demo={demo} />
                    <Transfer tx={detail} parseDate={parseDate} />
                </>}
            </div>
            {detail && <footer>
                <button type="button" className="action-button" onClick={() => onInspect(detail)}>
                    <Bell aria-hidden="true" /> Inspect alerts <ArrowRight aria-hidden="true" />
                </button>
            </footer>}
        </div>
    </dialog>;
}
