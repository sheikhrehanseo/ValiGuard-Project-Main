"use client";

import { useEffect, useRef, useState } from 'react';
import { ArrowUpRight, X } from 'lucide-react';

const articles = [
    { title: 'QIE node protocol', topic: 'Consensus', summary: 'How block hashes and validator telemetry enter the monitoring feed.', body: 'The QIE consensus engine exposes Tendermint RPC endpoints. ValiGuard uses block hashes to associate validator telemetry with the blocks it observes.' },
    { title: 'Transaction anomaly scoring', topic: 'Security', summary: 'How the model interprets volume, timing and cross-chain routing.', body: 'ValiGuard applies an isolation forest to incoming transactions. Deviations in volume, timing and cross-chain routing contribute to a transaction’s anomaly score.' },
    { title: 'Validator voting power', topic: 'Governance', summary: 'Read stake and consensus participation alongside uptime.', body: 'Network validators participate in consensus with voting power measured by stake distribution and validator voting weight. The Validators view shows voting power alongside availability.' },
    { title: 'Verified bridge routes', topic: 'Infrastructure', summary: 'How contract addresses connect a transfer to its bridge.', body: 'ValiGuard matches smart contract addresses on the ledger to verified bridge routes. The liquidity view counts confirmed native QIE transfers on those routes.' },
];

export function NewsDesk() {
    const [article, setArticle] = useState(null);
    const dialog = useRef(null);
    useEffect(() => { if (article) dialog.current?.showModal(); }, [article]);
    return <div className="news-desk">
        {articles.map(item => <button className="article-row" key={item.title} onClick={() => setArticle(item)}>
            <small>{item.topic}</small><div><h2>{item.title}</h2><p>{item.summary}</p></div><ArrowUpRight />
        </button>)}
        <dialog ref={dialog} className="article-dialog" aria-labelledby="article-title" onClose={() => setArticle(null)} onClick={e => { if (e.target === dialog.current) dialog.current.close(); }}>
            {article && <div><div className="dialog-heading"><small>{article.topic}</small><button aria-label="Close article" onClick={() => dialog.current.close()}><X size={18} /></button></div>
                <h2 id="article-title">{article.title}</h2><p>{article.body}</p></div>}
        </dialog>
    </div>;
}
