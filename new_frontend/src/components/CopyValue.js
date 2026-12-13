"use client";

import { useEffect, useState } from 'react';
import { Check, Copy } from 'lucide-react';
import { copyableValue, parentHash } from '../lib/dashboard.mjs';

export default function CopyValue({ value, label, hash = false, children }) {
    const [feedback, setFeedback] = useState('');
    const text = copyableValue(hash ? parentHash(value) : value);
    const display = children || (text.length > 16 ? `${text.slice(0, 8)}…${text.slice(-4)}` : text);
    useEffect(() => {
        if (feedback !== 'copied') return;
        const timer = setTimeout(() => setFeedback(''), 1800);
        return () => clearTimeout(timer);
    }, [feedback]);

    if (!text) return children || value || '—';
    async function copy() {
        try {
            await navigator.clipboard.writeText(text);
            setFeedback('copied');
        } catch {
            setFeedback('manual');
        }
    }

    if (feedback === 'manual') return (
        <label className="copy-manual">Copy manually
            <input readOnly autoFocus aria-label={label} value={text} onFocus={e => e.target.select()}
                onBlur={() => setFeedback('')} onKeyDown={e => { if (e.key === 'Escape') setFeedback(''); }} />
        </label>
    );
    return <button type="button" className="copy-value" onClick={copy}
        aria-label={`Copy ${label} ${text}`} title={`Copy ${label} · ${text}`}>
        <span>{display}{hash && text !== value && <small> · {value.slice(text.length + 1)}</small>}</span>
        {feedback === 'copied' ? <Check aria-hidden="true" /> : <Copy aria-hidden="true" />}
        <span className="copy-feedback" role="status">{feedback === 'copied' ? 'Copied' : ''}</span>
    </button>;
}
