const SCORE_PREFIX_RE = /^(?:Automatically resolved:\s*score below alert threshold\.\s*)?Anomaly score\s+[\d.]+\s*\([^)]+\):\s*/i;
const ORIGINAL_TRIGGER_RE = /\s*\[Original trigger:\s*[^\]]*\]\s*$/i;

function translateClause(clause) {
    const trimmed = String(clause || '').trim().replace(/\.+$/, '');
    if (!trimmed) return '';

    if (/Multivariate Isolation Forest outlier/i.test(trimmed)) {
        return 'Unusual combination of transfer amount, timing, and sender activity compared to normal traffic';
    }
    if (/^(?:Elevated anomaly risk score|Transaction pattern diverges from recent network baseline)/i.test(trimmed)) {
        return 'Transaction behavior diverges noticeably from the recent network baseline';
    }
    if (/^Multiple risk indicators detected$/i.test(trimmed)) {
        return 'Multiple unusual risk signals combined on this transaction';
    }

    const volSpike = trimmed.match(/^([\d.]+)x volume spike vs\. baseline$/i);
    if (volSpike) {
        return `${volSpike[1]}× higher transfer value than the recent network baseline`;
    }
    if (/^elevated transaction value$/i.test(trimmed)) {
        return 'Large transfer amount near the top of recent network activity';
    }
    if (/^(?:unverified transfer amount|raw entry \(volume unavailable\))$/i.test(trimmed)) {
        return 'Unverified transfer amount from a raw or pending transaction';
    }
    if (/^unusual late-night timing$/i.test(trimmed)) {
        return 'Executed during late-night off-peak hours (UTC)';
    }
    if (/^off-hours activity \(early morning\)$/i.test(trimmed)) {
        return 'Executed during early-morning off-peak hours (UTC)';
    }
    if (/^unusual weekend activity$/i.test(trimmed)) {
        return 'Executed during lower-volume weekend hours';
    }
    const freqBurst = trimmed.match(/^unusual transaction frequency \(([\d.]+)x baseline\)$/i);
    if (freqBurst) {
        return `Sender activity burst at ${freqBurst[1]}× its normal rate`;
    }
    if (/^moderately elevated activity$/i.test(trimmed)) {
        return 'Sender activity is higher than its normal pace';
    }
    if (/^first-time or rare sender address$/i.test(trimmed)) {
        return 'Sent from a first-time or rarely active wallet address';
    }

    return trimmed.charAt(0).toUpperCase() + trimmed.slice(1);
}

/**
 * Convert raw ML/backend alert reasons or messages into plain, analyst-ready English.
 */
export function formatHumanReason(rawText, fallback = 'Flagged as statistically unusual against recent network activity') {
    if (!rawText || typeof rawText !== 'string') return fallback;

    const autoResolved = /^Automatically resolved:\s*/i.test(rawText.trim());
    let cleaned = rawText
        .trim()
        .replace(ORIGINAL_TRIGGER_RE, '')
        .replace(SCORE_PREFIX_RE, '')
        .trim();

    if (!cleaned) return fallback;

    const parts = cleaned
        .split(';')
        .map(translateClause)
        .filter(Boolean);

    const unique = [];
    for (const part of parts) {
        if (!unique.includes(part)) unique.push(part);
    }
    if (unique.length === 0) return fallback;

    const summary = unique.join(' • ');
    return autoResolved ? `Auto-resolved (below threshold): ${summary}` : summary;
}

