"use client";

import { useMemo } from 'react';
import { Activity } from 'lucide-react';
import { inferenceStats, SAMPLE_LIMIT, TARGET_MS } from '../lib/inference.mjs';

const milliseconds = new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 });

export default function InferencePanel({ samples, demo, authenticated }) {
    const stats = useMemo(() => inferenceStats(samples), [samples]);
    const status = !stats ? 'No samples' : stats.violations ? 'Target missed' : 'Within target';
    return <section className="panel inference-panel" aria-labelledby="inference-title">
        <div className="panel-heading">
            <h2 id="inference-title"><Activity aria-hidden="true" />ML inference</h2>
            <span className={stats ? (stats.violations ? 'text-red-400' : 'text-emerald-400') : 'text-slate-400'}>
                {status}
            </span>
        </div>
        <p>Target under {TARGET_MS} ms per transaction · Last {SAMPLE_LIMIT} scored events in this session</p>
        {stats ? <dl>
            {['latest', 'average', 'p95', 'maximum'].map(key =>
                <div key={key}>
                    <dt>{key === 'p95' ? '95th percentile' : key}</dt>
                    <dd className={stats[key] >= TARGET_MS ? 'text-red-400' : ''}>
                        {milliseconds.format(stats[key])} <small>ms</small>
                    </dd>
                </div>
            )}
            <div>
                <dt>Target violations</dt>
                <dd className={stats.violations ? 'text-red-400' : 'text-emerald-400'}>
                    {stats.violations} <small>/ {stats.count}</small>
                </dd>
            </div>
        </dl> : <p className="inference-empty">{demo ? 'Live measurements are unavailable in demo mode.'
            : authenticated ? 'Waiting for the first scored transaction from the live feed.'
            : 'Connect your wallet to receive live inference measurements.'}</p>}
    </section>;
}
