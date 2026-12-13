"use client";

import { useState } from 'react';
import { Activity, CalendarDays, ChevronRight, LockKeyhole } from 'lucide-react';
import { Line } from 'react-chartjs-2';
import { feedReadings } from '../lib/dashboard.mjs';

const metrics = {
    count: { tab: 'Transactions', field: 'count', unit: 'transactions', detail: 'Distinct transactions per UTC day' },
    network: { tab: 'Network QIE', field: 'volume', unit: 'QIE', detail: 'Observed native QIE volume per UTC day' },
    bridge: { tab: 'Bridge QIE', field: 'bridgeVolume', unit: 'QIE', detail: 'Confirmed QIE on verified bridge and IBC routes' },
};
const risks = [
    { key: 'low', label: 'Normal', color: 'var(--color-emerald-400)' },
    { key: 'medium', label: 'Medium', color: 'var(--color-yellow-400)' },
    { key: 'high', label: 'High', color: 'var(--color-orange-400)' },
    { key: 'critical', label: 'Critical', color: 'var(--color-red-400)' },
];
// Canvas needs concrete colors rather than CSS custom property references.
export const chartPalettes = {
    dark: {
        line: '#ace4aa', fill: 'rgba(160,216,158,.085)', count: '#a2cfa5', liquidity: '#93aa9e',
        ticks: '#a4aaa6', grid: '#303633',
        tooltip: { backgroundColor: '#303b32', titleColor: '#fff', bodyColor: '#eff4ef' },
    },
    light: {
        line: '#29643c', fill: 'rgba(41,100,60,.09)', count: '#3e784c', liquidity: '#51715f',
        ticks: '#47594c', grid: '#d1dbd2',
        tooltip: { backgroundColor: '#24392b', titleColor: '#fff', bodyColor: '#f3faf3' },
    },
};
const number = new Intl.NumberFormat('en', { maximumFractionDigits: 2 });
const mono = 'Consolas, ui-monospace, monospace';

export function TrafficPanel({ history, accessible, metric, setMetric, sampleHistory, colors }) {
    const [preview, setPreview] = useState(false);
    const showingSample = !accessible && preview;
    const rows = accessible ? history : showingSample ? sampleHistory() : [];
    const config = metrics[metric];
    const values = rows.map(row => Number(row[config.field] || 0));
    const total = values.reduce((sum, value) => sum + value, 0);
    return <section className="panel traffic-panel" aria-labelledby="traffic-title">
        <div className="panel-heading"><h2 id="traffic-title"><Activity />Network traffic</h2><span className="period"><CalendarDays /> Last 7 days</span></div>
        <div className="traffic-summary">
            <div><strong>{rows.length ? number.format(total) : '—'}</strong> <span>{config.unit}</span></div>
            <div className="segments" aria-label="Traffic metric">{Object.entries(metrics).map(([key, option]) =>
                <button key={key} onClick={() => setMetric(key)} aria-pressed={metric === key}>{option.tab}</button>
            )}</div>
        </div>
        <div className={'plot' + (!rows.length ? ' empty-plot' : '')}>
            {rows.length ? <Line
                role="img" aria-label={config.detail + '. ' + rows.map((row, i) => row.date + ': ' + number.format(values[i])).join(', ')}
                data={{ labels: rows.map(row => row.date), datasets: [{
                    label: config.unit, data: values, borderColor: colors.line, backgroundColor: colors.fill,
                    fill: true, tension: 0.23, borderWidth: 2, pointRadius: rows.map((_, i) => i === rows.length - 1 ? 4 : 2),
                    pointBackgroundColor: colors.line, pointBorderWidth: 0, pointHitRadius: 12,
                }] }}
                options={{
                    responsive: true, maintainAspectRatio: false, animation: false, interaction: { mode: 'index', intersect: false },
                    plugins: { legend: { display: false }, tooltip: colors.tooltip },
                    scales: {
                        x: { border: { display: false }, grid: { display: false }, ticks: { color: colors.ticks, font: { family: mono, size: 11 } } },
                        y: { beginAtZero: true, border: { display: false }, grid: { color: colors.grid }, ticks: { maxTicksLimit: 5, precision: metric === 'count' ? 0 : undefined, color: colors.ticks, font: { family: mono, size: 11 } } },
                    },
                }}
            /> : <div className="plot-message">
                {accessible ? <Activity /> : <LockKeyhole />}
                <strong>{accessible ? 'No traffic history available' : 'Connect your wallet for live history'}</strong>
                {!accessible && <button className="quiet-link" onClick={() => setPreview(true)}>Preview sample history</button>}
            </div>}
        </div>
        <div className="plot-note"><span>{showingSample ? 'Sample history · ' : ''}{config.detail}</span>
            {showingSample && <button className="quiet-link" onClick={() => setPreview(false)}>Close sample</button>}
        </div>
    </section>;
}

export function FeedHealth(props) {
    return <dl className="feed-health" aria-label="Ingestion health">
        {feedReadings(props).map(({ label, status, tone }) =>
            <div key={label}>
                <dt>{label}</dt>
                <dd data-tone={tone}><i aria-hidden="true" />{status}</dd>
            </div>
        )}
    </dl>;
}

export function RiskPanel({ counts, total, accessible, openAlerts }) {
    const available = accessible && counts != null;
    return <section className="panel risk-panel" aria-labelledby="risk-title">
        <div className="panel-heading"><h2 id="risk-title">Risk distribution</h2></div>
        <div className="risk-total"><strong>{available ? number.format(total) : '—'}</strong><span>scored today</span></div>
        <div className="risk-bar">{available && total > 0 && risks.map(risk => {
            if (!counts[risk.key]) return null;
            const style = { width: (counts[risk.key] / total * 100) + '%', background: risk.color };
            return risk.key === 'low' ? <span key={risk.key} style={style} title="Normal transactions" /> :
                <button key={risk.key} type="button" tabIndex={-1} style={style}
                    aria-label={`Filter alerts by ${risk.label}`} title={`View ${risk.label} alerts`}
                    onClick={() => openAlerts({ severity: risk.key })} />;
        })}</div>
        <ul className="risk-legend">{risks.map(risk => {
            const count = counts?.[risk.key] || 0;
            const share = total ? Math.round(count / total * 100) : 0;
            const clickable = available && risk.key !== 'low';
            const row = <>
                <span><i aria-hidden="true" style={{ background: risk.color }} />{risk.label}</span>
                <span className="risk-share"><strong>{available ? number.format(count) : '—'}</strong>
                    <small>{available ? share + '%' : '—'}</small>
                    {clickable && <ChevronRight aria-hidden="true" />}
                </span>
            </>;
            return <li key={risk.key}>{clickable
                ? <button type="button" aria-label={`View ${risk.label} alerts, ${count} scored today`}
                    onClick={() => openAlerts({ severity: risk.key })}>{row}</button>
                : <div>{row}</div>}</li>;
        })}</ul>
        <button className="quiet-link" onClick={() => openAlerts()}>Inspect alerts <span aria-hidden="true">→</span></button>
    </section>;
}

export function MetricStrip({ stats }) {
    const items = [
        ['Active bridges', stats.activeBridges, 'Verified routes'],
        ['Open anomalies', stats.anomalies24h, 'Medium to critical · 24h'],
        ['Low-risk share', stats.validationRate, 'Scored today · UTC', '%'],
        ['Model accuracy', stats.modelAccuracy, 'Evaluation metric', '%'],
    ];
    return <dl className="metric-strip">{items.map(([label, value, detail, unit]) => <div key={label}>
        <dt>{label}</dt><dd>{value == null ? '—' : number.format(value)}{unit && value != null && <small>{unit}</small>}</dd><p>{detail}</p>
    </div>)}</dl>;
}
