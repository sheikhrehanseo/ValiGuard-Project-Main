"use client";

import { useState, useEffect, useCallback, useMemo, useReducer, useRef, useSyncExternalStore } from 'react';
import {
    Shield,
    Activity,
    AlertTriangle,
    CheckCircle,
    BarChart3,
    Bell,
    ChevronRight,
    ChevronLeft,
    Filter,
    Search,
    RefreshCw,
    X,
    Lock,
    Wallet,
    CheckSquare
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

import ConsoleNavigation, { sections } from '../components/ConsoleNavigation';
import { FeedHealth, MetricStrip, TrafficPanel, RiskPanel, chartPalettes } from '../components/TelemetryPanels';
import CopyValue from '../components/CopyValue';
import TransactionDrawer from '../components/TransactionDrawer';
import { FeedToggle, TransactionLifecycle } from '../components/TransactionFeed';
import { initialFeed, transactionFeed, TX_PAGE_SIZE } from '../lib/transactionFeed.mjs';
import InferencePanel from '../components/InferencePanel';
import { appendInference } from '../lib/inference.mjs';
import { getTheme, subscribeToDisplayPreferences } from '../lib/displayPreferences';
import { NewsDesk } from '../components/NewsDesk';
import { authedFetch, isAuthenticated, getToken } from '../lib/api';
import { activeAlertPreview, formatAlertReasons, removeResolvedAlert, updateAlertAssessments } from '../lib/alerts.mjs';
import { io } from 'socket.io-client';
import { Bar } from 'react-chartjs-2';
import {
    Chart as ChartJS,
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    BarElement,
    Title,
    Tooltip,
    Legend,
    Filler
} from 'chart.js';

ChartJS.register(
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    BarElement,
    Title,
    Tooltip,
    Legend,
    Filler
);

function AlertReasons({ alert, compact = false }) {
    const { label, trigger, assessment } = formatAlertReasons(alert);
    return (
        <dl className="mt-1 space-y-1.5 [overflow-wrap:anywhere]">
            <div>
                <dt className="text-[11px] font-medium text-slate-400">{label}</dt>
                <dd className={compact ? 'text-xs text-slate-200 line-clamp-2' : 'text-sm text-slate-200 whitespace-pre-wrap'}
                    title={alert.trigger_reason || trigger}>{trigger}</dd>
            </div>
            {assessment && (
                <div>
                    <dt className="text-[11px] font-medium text-slate-400">Latest ML assessment</dt>
                    <dd className={compact ? 'text-xs text-slate-300 line-clamp-2' : 'text-sm text-slate-300'}
                        title={alert.model_reason || assessment}>{assessment}</dd>
                </div>
            )}
        </dl>
    );
}

// 4-tier transaction styling with green Normal cue, red/orange/amber threat cues, and honest Unscored state
const SEVERITY_STYLES = {
    critical: { bg: 'bg-red-500/10', border: 'border-red-500/50', text: 'text-red-400', icon: AlertTriangle, label: 'Critical' },
    high: { bg: 'bg-orange-500/10', border: 'border-orange-500/50', text: 'text-orange-400', icon: AlertTriangle, label: 'High' },
    medium: { bg: 'bg-yellow-500/10', border: 'border-yellow-500/50', text: 'text-yellow-400', icon: Activity, label: 'Medium' },
    low: { bg: 'bg-emerald-500/10', border: 'border-emerald-500/50', text: 'text-emerald-400', icon: CheckCircle, label: 'Normal' },
    unscored: { bg: 'bg-slate-700/60', border: 'border-slate-600', text: 'text-slate-300', icon: Activity, label: 'Unscored' },
};

const BRIDGE_PAGE_SIZE = 5;
const VALIDATOR_PAGE_SIZE = 6;

function parseUtcDate(timestamp) {
    if (!timestamp) return null;
    if (timestamp instanceof Date) return timestamp;
    let str = String(timestamp).trim();
    // SQLite/Python isoformat() omits 'Z' on UTC datetimes; append 'Z' so browser parses as UTC
    if (/^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}/.test(str) && !str.endsWith('Z') && !/[+-]\d{2}:?\d{2}$/.test(str)) {
        str = str.replace(' ', 'T') + 'Z';
    }
    const parsed = new Date(str);
    return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function formatTimeAgo(timestamp, now = Date.now()) {
    const parsed = parseUtcDate(timestamp);
    if (!parsed) return '—';

    const seconds = Math.max(0, Math.floor((now - parsed.getTime()) / 1000));
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    return `${Math.floor(hours / 24)}d ago`;
}

function deriveOnChainTxType(tx) {
    if (tx.raw_entry) return 'Raw Consensus Tx';
    const src = String(tx.source_chain || '').trim();
    const s = src.toLowerCase();
    const dst = String(tx.destination_chain || 'QIE').trim();
    const val = Number(tx.value ?? tx.amount ?? 0);

    if (s.includes('bridge') || s.startsWith('ibc')) return 'Cross-Chain Bridge';
    if (src in { Ethereum: 1, BSC: 1, Polygon: 1, Avalanche: 1 }) {
        return `${src} → ${dst}`;
    }
    if (s.includes('approval')) return 'ERC-20 Approval';
    if (s.includes('oracle')) return 'Oracle Update';
    if (s.includes('prediction') || s.includes('broq')) return 'Prediction Contract';
    if (s.includes('qiedex') || s.includes('qidex') || s.includes('liquidity') || s.includes('-lp') || s.includes('swap')) return 'DEX Swap / LP';
    if (s.includes('erc-20') || s.includes('token') || s.includes('weth') || s.includes('wbnb') || s.includes('usdt') || s.includes('usdc') || s.includes('wqie') || s.includes('qusd')) {
        return 'Token Transfer';
    }
    if (s.includes('native')) return val > 0 ? 'Native Transfer' : 'Smart Contract Call';
    if (s.includes('contract')) return 'Smart Contract Call';
    return val > 0 ? 'Token Transfer' : 'Smart Contract Call';
}

function formatTxAmount(value, rawEntry = false, assetSymbol = null) {
    if (rawEntry || value == null) return '—';
    const num = Number(value);
    if (Number.isNaN(num)) return '—';
    const unit = assetSymbol || 'unknown asset';
    if (num === 0) return `0 ${unit}`;
    if (num < 0.01) return `${num.toFixed(4)} ${unit}`;
    return `${num.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 4 })} ${unit}`;
}

function transactionRow(tx) {
    const unscored = Boolean(tx.model_unavailable || tx.anomaly_score == null);
    return {
        id: tx.id,
        full_hash: tx.tx_hash || tx.transaction_hash,
        type: deriveOnChainTxType(tx),
        timestamp: tx.timestamp || tx.created_at,
        sender: tx.sender,
        receiver: tx.receiver,
        amt: formatTxAmount(tx.value ?? tx.amount, tx.raw_entry, tx.asset_symbol),
        severity: unscored ? null : tx.severity,
        model_unavailable: unscored,
        raw_entry: tx.raw_entry,
        status: tx.status,
        status_history: tx.status_history,
    };
}

function TransactionKey({ tx, onView }) {
    return <div className="transaction-key">
        <button type="button" onClick={() => onView(tx)} title="View transaction details"
            aria-label={`View transaction details for ${tx.full_hash}`}>
            <ChevronRight aria-hidden="true" />
        </button>
        <CopyValue hash label="transaction hash" value={tx.full_hash} />
    </div>;
}

function resolveRiskBadgeStyle(tx) {
    if (tx.model_unavailable || !tx.severity) {
        return SEVERITY_STYLES.unscored;
    }
    const sev = String(tx.severity).toLowerCase();
    return SEVERITY_STYLES[sev] || SEVERITY_STYLES.unscored;
}

function mapTrafficHistory(historyRows) {
    if (!Array.isArray(historyRows)) return [];
    return historyRows.map((item) => {
        const fullDate = String(item.date || '');
        return {
            date: fullDate.length >= 10 ? fullDate.slice(5, 10) : fullDate,
            fullDate,
            count: Number(item.tx_count ?? item.total_transactions ?? 0),
            volume: Number(item.total_volume ?? 0),
            bridgeVolume: Number(item.bridge_volume ?? 0),
        };
    });
}

function generateLast7DaysVolumeHistory() {
    const history = [];
    const baseCounts = [180, 210, 195, 240, 220, 265, 310];
    const baseVolumes = [24500, 31200, 28900, 42100, 36800, 48400, 55900];
    const baseBridgeVolumes = [14200, 18900, 16400, 25300, 21500, 29800, 34100];

    for (let i = 6; i >= 0; i--) {
        const d = new Date();
        d.setUTCDate(d.getUTCDate() - i);
        const yyyy = d.getUTCFullYear();
        const mm = String(d.getUTCMonth() + 1).padStart(2, '0');
        const dd = String(d.getUTCDate()).padStart(2, '0');
        history.push({
            date: `${mm}-${dd}`,
            fullDate: `${yyyy}-${mm}-${dd}`,
            count: baseCounts[6 - i],
            volume: baseVolumes[6 - i],
            bridgeVolume: baseBridgeVolumes[6 - i],
        });
    }
    return history;
}

export default function Dashboard() {
    const theme = useSyncExternalStore(subscribeToDisplayPreferences, getTheme, () => 'dark');
    const chartColors = chartPalettes[theme];
    const isDemoModeEnabled = process.env.NEXT_PUBLIC_DEMO_MODE === 'true';

    const [mounted, setMounted] = useState(false);
    const [activeSection, setActiveSection] = useState('dashboard');
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const scrollArea = useRef(null);
    useEffect(() => { scrollArea.current?.scrollTo(0, 0); }, [activeSection]);

    const dataSource = isDemoModeEnabled ? 'MOCK' : 'REAL';
    const [walletAddress, setWalletAddress] = useState(null);
    const [isOperator, setIsOperator] = useState(isDemoModeEnabled);
    const [backendStatus, setBackendStatus] = useState('unknown');
    const [modelLoaded, setModelLoaded] = useState(null);
    const [feedHealth, setFeedHealth] = useState(null);
    const statusRequest = useRef(0);
    const [socketTransport, setSocketTransport] = useState(null);
    const [trafficMetric, setTrafficMetric] = useState('count'); // 'count' | 'network' | 'bridge'
    const [toastAlerts, setToastAlerts] = useState([]);

    // Validator & Node State (synced: true | false | null for unknown)
    const [stats, setStats] = useState({
        activeBridges: null,
        anomalies24h: null,
        validationRate: null,
        modelAccuracy: null
    });

    const [nodeStatus, setNodeStatus] = useState({
        online: null,
        synced: null,
        height: null,
        moniker: null,
        network: null
    });

    // Daily Stats & Real Analytics
    const [dailyStats, setDailyStats] = useState(null);
    const [volumeHistory, setVolumeHistory] = useState([]);
    const [bridgeRoutes, setBridgeRoutes] = useState([]);
    const [validatorStats, setValidatorStats] = useState({
        total_validators: null,
        active_validators: null,
        avg_uptime: null,
        top_validators: []
    });

    // Live WebSocket & Paginated Transaction State
    const [liveAlerts, setLiveAlerts] = useState([]);
    const [feed, dispatchFeed] = useReducer(transactionFeed, initialFeed);
    const { rows: transactions, total: txTotal } = feed.snapshot ?? feed;
    const [txPage, setTxPage] = useState(1);

    // Pagination for Bridge Routes & Validators
    const [bridgePage, setBridgePage] = useState(1);
    const [validatorPage, setValidatorPage] = useState(1);

    const [inferenceSamples, setInferenceSamples] = useState([]);
    const [drawerSelection, setDrawerSelection] = useState(null);
    const [alertTransactionId, setAlertTransactionId] = useState(null);
    const [wsDeliveryLatency, setWsDeliveryLatency] = useState(null);
    const [peakTps, setPeakTps] = useState(null);
    const [, setAgeTick] = useState(Date.now());

    // Alerts Tab Search, History & Multi-Select State
    const [alertHistory, setAlertHistory] = useState([]);
    const [alertPage, setAlertPage] = useState(1);
    const [alertTotal, setAlertTotal] = useState(0);
    const alertRequest = useRef(0);
    const anomalyRequest = useRef(0);
    const dailyStatsRequest = useRef(0);
    const txHistoryRequest = useRef(0);
    const refreshAlertDataRef = useRef(null);
    const refreshDailyStatsRef = useRef(null);
    const refreshTxPageRef = useRef(null);
    const txPageRef = useRef(txPage);
    txPageRef.current = txPage;
    const toastTimersRef = useRef(new Map());
    const ALERT_PAGE_SIZE = 50;
    const [alertFilterSeverity, setAlertFilterSeverity] = useState('');
    const [alertFilterResolved, setAlertFilterResolved] = useState('');
    const [alertFilterTxHash, setAlertFilterTxHash] = useState('');
    const [alertFilterFrom, setAlertFilterFrom] = useState('');
    const [alertFilterTo, setAlertFilterTo] = useState('');
    const [alertsLoading, setAlertsLoading] = useState(false);
    const [selectedAlertIds, setSelectedAlertIds] = useState([]);
    const [inspectedAlertId, setInspectedAlertId] = useState(null);
    const [alertsError, setAlertsError] = useState(false);
    const viewingAlerts = activeSection === 'alerts';

    function showTransaction(tx) {
        if (isDemoModeEnabled) {
            const hash = tx.tx_hash || tx.full_hash;
            const row = transactions.find(item => item.full_hash === hash);
            setDrawerSelection({ ...tx, ...row, tx_hash: hash });
        } else {
            const id = tx.transaction_id ?? tx.id;
            const liveRow = feed.rows.find(row => row.id === id);
            setDrawerSelection({ id, status_history: liveRow?.status_history ?? tx.status_history });
        }
    }

    function selectRow(event, tx) {
        if (!event.target.closest('button, input, label')) showTransaction(tx);
    }

    function openAlerts({ severity = '', alert = null, transaction = null } = {}) {
        const id = alert?.alert_id ?? alert?.id ?? null;
        setDrawerSelection(null);
        setAlertTransactionId(isDemoModeEnabled ? null : transaction?.id ?? null);
        setInspectedAlertId(id);
        setAlertFilterSeverity(severity);
        setAlertFilterResolved('');
        setAlertFilterTxHash(transaction?.tx_hash || (id == null ? alert?.tx_hash || '' : ''));
        setAlertFilterFrom('');
        setAlertFilterTo('');
        setSelectedAlertIds([]);
        setAlertPage(1);
        setActiveSection('alerts');
        scrollArea.current?.scrollTo(0, 0);
    }

    useEffect(() => {
        setMounted(true);
        if (typeof window !== 'undefined' && window.innerWidth < 768) {
            setSidebarOpen(false);
        }
    }, []);

    useEffect(() => {
        const interval = setInterval(() => setAgeTick(Date.now()), 1000);
        return () => clearInterval(interval);
    }, []);

    useEffect(() => {
        return () => {
            toastTimersRef.current.forEach(timerId => clearTimeout(timerId));
            toastTimersRef.current.clear();
        };
    }, []);

    const handleWalletConnect = (address) => {
        if (address !== walletAddress) {
            ++txHistoryRequest.current;
            dispatchFeed({ type: 'reset' });
            setTxPage(1);
            setDrawerSelection(null);
            setInferenceSamples([]);
            setWsDeliveryLatency(null);
        }
        setWalletAddress(address);
        if (!address) {
            setSocketTransport(null);
            setIsOperator(dataSource === 'MOCK');
            if (dataSource === 'REAL') {
                ++alertRequest.current;
                setLiveAlerts([]);
                setAlertHistory([]);
                setInspectedAlertId(null);
                setAlertTransactionId(null);
                setToastAlerts([]);
            }
        }
    };

    // Refresh operator authorization flag from /api/v1/auth/me
    const fetchAuthProfile = useCallback(async () => {
        if (dataSource === 'MOCK') {
            setIsOperator(true);
            return;
        }
        const authed = typeof window !== 'undefined' && (!!walletAddress || isAuthenticated());
        if (!authed) {
            setIsOperator(false);
            return;
        }
        try {
            const res = await authedFetch('/api/v1/auth/me');
            if (res.ok) {
                const body = await res.json();
                if (body.success && body.data) {
                    setIsOperator(body.data.is_operator !== false);
                }
            }
        } catch (err) {
            console.warn('Auth profile check failed:', err);
        }
    }, [dataSource, walletAddress]);

    useEffect(() => {
        fetchAuthProfile();
    }, [fetchAuthProfile]);

    // Open endpoint node status fetch (public, no auth needed)
    const fetchPublicNodeStatus = useCallback(async () => {
        const requestId = ++statusRequest.current;
        try {
            const statusRes = await fetch('/api/v1/qie/node/status');
            const body = statusRes.ok && await statusRes.json();
            if (!body?.success || !body.data) throw new Error('Node status unavailable');
            if (requestId !== statusRequest.current) return;
            const { node, model_loaded, feed_health } = body.data;
            setBackendStatus('online');
            setFeedHealth(feed_health ?? null);
            setModelLoaded(typeof model_loaded === 'boolean' ? model_loaded : null);
            setNodeStatus(prev => ({
                ...prev,
                online: node?.online ?? null,
                height: node?.height ?? null,
                synced: node?.healthy ?? null,
            }));
        } catch {
            const healthRes = await fetch('/health').catch(() => null);
            if (requestId !== statusRequest.current) return;
            setBackendStatus(healthRes?.ok ? 'online' : 'offline');
            setFeedHealth(null);
            setModelLoaded(null);
            setNodeStatus(prev => ({ ...prev, online: null, synced: null, height: null }));
        }
    }, []);

    // Fetch paginated transaction history from backend
    const fetchTransactionPage = useCallback(async (pageToFetch = txPage) => {
        if (dataSource === 'MOCK') return;
        const authed = typeof window !== 'undefined' && (!!walletAddress || isAuthenticated());
        if (!authed) return;

        const requestId = ++txHistoryRequest.current;
        try {
            const offset = (pageToFetch - 1) * TX_PAGE_SIZE;
            const histRes = await authedFetch(`/api/v1/bridge/history?limit=${TX_PAGE_SIZE}&offset=${offset}&sort=recent`);
            if (histRes.ok) {
                const histData = await histRes.json();
                if (
                    histData.success &&
                    Array.isArray(histData.data?.transactions) &&
                    requestId === txHistoryRequest.current
                ) {
                    const rows = histData.data.transactions.map(transactionRow);
                    dispatchFeed({ type: 'history', rows, total: histData.data.total ?? rows.length });
                }
            }
        } catch (err) {
            console.warn("Transaction history fetch failed:", err);
        }
    }, [dataSource, walletAddress, txPage]);

    const fetchAnomalyCount = useCallback(async () => {
        if (dataSource !== 'REAL' || !(walletAddress || isAuthenticated())) return;
        const requestId = ++anomalyRequest.current;
        try {
            const res = await authedFetch('/api/v1/analytics/open-anomalies');
            if (!res.ok) return;
            const body = await res.json();
            if (body.success && requestId === anomalyRequest.current) {
                setStats(prev => ({ ...prev, anomalies24h: body.data.open_anomalies_24h }));
            }
        } catch (error) { console.warn('Anomaly count refresh failed:', error); }
    }, [dataSource, walletAddress]);

    // Refresh canonical daily stats, 7-day traffic_history, and bridge route aggregates
    const fetchDailyStatsOnly = useCallback(async () => {
        if (dataSource !== 'REAL' || !(walletAddress || isAuthenticated())) return;
        const requestId = ++dailyStatsRequest.current;
        try {
            const statsRes = await authedFetch('/api/v1/analytics/daily-stats');
            if (!statsRes.ok) return;
            const statsData = await statsRes.json();
            if (statsData.success && statsData.data && requestId === dailyStatsRequest.current) {
                const payload = statsData.data;
                setDailyStats(payload);
                setPeakTps(payload.peak_tps ?? null);
                if (Array.isArray(payload.traffic_history)) {
                    setVolumeHistory(mapTrafficHistory(payload.traffic_history));
                }
                if (Array.isArray(payload.bridge_routes)) {
                    setBridgeRoutes(payload.bridge_routes);
                }
                setStats(prev => ({
                    ...prev,
                    activeBridges: payload.active_bridges ?? prev.activeBridges,
                    validationRate: payload.low_risk_rate ?? null
                }));
            }
        } catch (error) {
            console.warn('Daily stats refresh failed:', error);
        }
    }, [dataSource, walletAddress]);

    // Authenticated data fetcher (runs only when wallet is connected)
    const fetchProtectedRealData = useCallback(async () => {
        const authed = typeof window !== 'undefined' && (!!walletAddress || isAuthenticated());
        if (!authed) return;

        const fetchModelAccuracy = async () => {
            try {
                const modelRes = await authedFetch('/api/v1/analytics/model-accuracy');
                if (modelRes.ok) {
                    const modelData = await modelRes.json();
                    if (modelData.success && modelData.data) {
                        const rawAcc = modelData.data.accuracy;
                        const normalizedAcc = rawAcc == null
                            ? null
                            : (rawAcc <= 1 ? Number((rawAcc * 100).toFixed(2)) : Number(Number(rawAcc).toFixed(2)));
                        setStats(prev => ({
                            ...prev,
                            modelAccuracy: normalizedAcc,
                        }));
                    }
                }
            } catch (err) {
                console.warn("Model accuracy fetch failed:", err);
            }
        };

        const fetchValidatorStats = async () => {
            try {
                const valRes = await authedFetch('/api/v1/analytics/validator-stats');
                if (valRes.ok) {
                    const valData = await valRes.json();
                    if (valData.success && valData.data) {
                        setValidatorStats(valData.data);
                        if (Array.isArray(valData.data.bridge_routes) && valData.data.bridge_routes.length > 0) {
                            setBridgeRoutes(valData.data.bridge_routes);
                        }
                        setStats(prev => ({
                            ...prev,
                            activeBridges: valData.data.active_bridges ?? prev.activeBridges
                        }));
                    }
                }
            } catch (err) {
                console.warn("Validator stats fetch failed:", err);
            }
        };

        await Promise.allSettled([
            fetchAnomalyCount(),
            fetchDailyStatsOnly(),
            fetchModelAccuracy(),
            fetchValidatorStats(),
            fetchTransactionPage(txPage),
        ]);
    }, [walletAddress, txPage, fetchTransactionPage, fetchAnomalyCount, fetchDailyStatsOnly]);

    // When user clicks a transaction page number in REAL mode, fetch immediately
    useEffect(() => {
        if (dataSource === 'REAL' && (walletAddress || isAuthenticated())) {
            fetchTransactionPage(txPage);
        }
    }, [txPage, dataSource, walletAddress, fetchTransactionPage]);

    // Fetch Alerts with filter criteria
    const fetchFilteredAlerts = useCallback(async ({ silent = false } = {}) => {
        if (dataSource === 'MOCK') return;
        const authed = typeof window !== 'undefined' && (!!walletAddress || isAuthenticated());
        if (!authed) return;

        const requestId = ++alertRequest.current;
        if (!silent) setAlertsLoading(true);
        try {
            const params = new URLSearchParams();
            // Dashboard previews always request the latest alerts across all tiers.
            if (viewingAlerts) {
                if (inspectedAlertId != null) params.set('alert_id', String(inspectedAlertId));
                if (alertFilterSeverity) params.set('severity', alertFilterSeverity);
                if (alertFilterResolved) params.set('resolved', alertFilterResolved);
                if (alertTransactionId != null) params.set('transaction_id', String(alertTransactionId));
                else if (alertFilterTxHash.trim()) params.set('tx_hash', alertFilterTxHash.trim());
                if (alertFilterFrom) params.set('from', alertFilterFrom);
                if (alertFilterTo) params.set('to', alertFilterTo);
            }
            params.set('limit', String(ALERT_PAGE_SIZE));
            params.set('offset', String(viewingAlerts ? (alertPage - 1) * ALERT_PAGE_SIZE : 0));

            const res = await authedFetch(`/api/v1/alerts?${params.toString()}`);
            const data = res.ok && await res.json();
            const items = data?.data?.alerts ?? data?.data?.items;
            if (!data?.success || !Array.isArray(items)) throw new Error('Alert history unavailable');
            if (requestId !== alertRequest.current) return;
            setAlertsError(false);
            if (viewingAlerts) {
                setAlertHistory(items);
                setAlertTotal(data.data.total);
                const lastPage = Math.max(1, Math.ceil(data.data.total / ALERT_PAGE_SIZE));
                if (alertPage > lastPage) setAlertPage(lastPage);
            } else {
                setLiveAlerts(items.filter(item => !item.is_resolved));
            }
        } catch (error) {
            if (requestId === alertRequest.current && !silent) {
                setAlertsError(true);
                setAlertHistory([]);
                setAlertTotal(0);
            }
            console.warn("Failed to query alerts:", error);
        } finally {
            if (requestId === alertRequest.current) setAlertsLoading(false);
        }
    }, [dataSource, walletAddress, viewingAlerts, inspectedAlertId, alertTransactionId, alertPage, alertFilterSeverity, alertFilterResolved, alertFilterTxHash, alertFilterFrom, alertFilterTo]);

    useEffect(() => {
        setAlertPage(1);
        setSelectedAlertIds([]);
    }, [alertFilterSeverity, alertFilterResolved, alertFilterTxHash, alertFilterFrom, alertFilterTo]);

    refreshAlertDataRef.current = () => Promise.all([fetchAnomalyCount(), fetchFilteredAlerts({ silent: true })]);
    refreshDailyStatsRef.current = () => fetchDailyStatsOnly();
    refreshTxPageRef.current = () => fetchTransactionPage(txPageRef.current);

    // Handle Single Alert Resolution
    const handleResolveAlert = async (alertId) => {
        if (!alertId || !isOperator) return;
        if (dataSource === 'MOCK') {
            setLiveAlerts(prev => prev.map(a => (a.id === alertId || a.alert_id === alertId) ? { ...a, is_resolved: true } : a));
            setAlertHistory(prev => prev.map(a => (a.id === alertId || a.alert_id === alertId) ? { ...a, is_resolved: true } : a));
            setSelectedAlertIds(prev => prev.filter(id => id !== alertId));
            return;
        }
        try {
            const res = await authedFetch(`/api/v1/alerts/${alertId}/resolve`, { method: 'PATCH' });
            if (res.ok) {
                ++anomalyRequest.current;
                ++alertRequest.current;
                setLiveAlerts(prev => prev.map(a => (a.id === alertId || a.alert_id === alertId) ? { ...a, is_resolved: true } : a));
                setAlertHistory(prev => prev.map(a => (a.id === alertId || a.alert_id === alertId) ? { ...a, is_resolved: true } : a));
                setSelectedAlertIds(prev => prev.filter(id => id !== alertId));
                await refreshAlertDataRef.current();
            }
        } catch (err) {
            console.warn("Failed to resolve alert:", err);
        }
    };

    // Handle Multi-Select Bulk Alert Resolution
    const handleBulkResolveAlerts = async () => {
        if (selectedAlertIds.length === 0 || !isOperator) return;
        const idsToResolve = [...selectedAlertIds];

        if (dataSource === 'MOCK') {
            setLiveAlerts(prev => prev.map(a => idsToResolve.includes(a.id ?? a.alert_id) ? { ...a, is_resolved: true } : a));
            setAlertHistory(prev => prev.map(a => idsToResolve.includes(a.id ?? a.alert_id) ? { ...a, is_resolved: true } : a));
            setSelectedAlertIds([]);
            return;
        }

        try {
            const res = await authedFetch('/api/v1/alerts/resolve-bulk', {
                method: 'POST',
                body: JSON.stringify({ alert_ids: idsToResolve }),
            });
            if (res.ok) {
                ++anomalyRequest.current;
                ++alertRequest.current;
                setLiveAlerts(prev => prev.map(a => idsToResolve.includes(a.id ?? a.alert_id) ? { ...a, is_resolved: true } : a));
                setAlertHistory(prev => prev.map(a => idsToResolve.includes(a.id ?? a.alert_id) ? { ...a, is_resolved: true } : a));
                setSelectedAlertIds([]);
                await refreshAlertDataRef.current();
            }
        } catch (err) {
            console.warn("Bulk alert resolution failed:", err);
        }
    };

    // Periodic Polling Effect
    useEffect(() => {
        let interval;

        if (dataSource === 'MOCK' && isDemoModeEnabled) {
            setBackendStatus('online');
            setModelLoaded(true);
            setIsOperator(true);
            setNodeStatus({
                online: true,
                synced: true,
                height: 1245032,
                moniker: 'ValiGuard AI Validator (demo)',
                network: 'demo'
            });
            setStats(prev => prev.activeBridges ? prev : {
                activeBridges: 4,
                anomalies24h: 1,
                validationRate: 98.5,
                modelAccuracy: 95.12
            });
            setDailyStats(prev => prev ? prev : {
                total_transactions: 1420,
                validation_success_rate: 98.5,
                avg_anomaly_score: 18.4,
                critical_alerts: 0,
                high_alerts: 1,
                severity_counts: { low: 950, medium: 340, high: 120, critical: 10 }
            });
            setVolumeHistory(prev => prev.length > 0 ? prev : generateLast7DaysVolumeHistory());
            setBridgeRoutes(prev => prev.length > 0 ? prev : [
                { chain: 'Ethereum', status: 'active', transactions: 620, volume: 145200.5, settled_volume: 138400.0, flagged: 1, is_verified_bridge: true },
                { chain: 'BSC', status: 'active', transactions: 410, volume: 68400.0, settled_volume: 65100.0, flagged: 0, is_verified_bridge: true },
                { chain: 'Polygon', status: 'active', transactions: 290, volume: 41200.0, settled_volume: 39800.0, flagged: 0, is_verified_bridge: true },
                { chain: 'Avalanche', status: 'active', transactions: 100, volume: 13000.0, settled_volume: 12400.0, flagged: 0, is_verified_bridge: true }
            ]);
            setValidatorStats(prev => prev.total_validators ? prev : {
                total_validators: 6,
                active_validators: 5,
                avg_uptime: 99.4,
                top_validators: [
                    { address: 'qie1valoper1...89a', name: 'Demo Validator Alpha', stake_amount: 45000, voting_power: 32.5, uptime: 99.9, source: 'demo', is_active: true, transactions: 520, alerts: 0 },
                    { address: 'qie1valoper2...bc4', name: 'Demo Validator Beta', stake_amount: 32000, voting_power: 23.1, uptime: 99.8, source: 'demo', is_active: true, transactions: 410, alerts: 1 },
                    { address: 'qie1valoper3...3ef', name: 'Demo Validator Gamma', stake_amount: 28000, voting_power: 20.2, uptime: 99.7, source: 'demo', is_active: true, transactions: 340, alerts: 0 },
                    { address: 'qie1valoper4...0d1', name: 'Demo Validator Delta', stake_amount: 15000, voting_power: 10.8, uptime: 99.5, source: 'demo', is_active: true, transactions: 150, alerts: 0 },
                    { address: 'qie1valoper5...7a2', name: 'Demo Validator Epsilon', stake_amount: 12000, voting_power: 8.7, uptime: 98.9, source: 'demo', is_active: true, transactions: 95, alerts: 0 },
                    { address: 'qie1valoper6...9c3', name: 'Demo Standby Node', stake_amount: 6500, voting_power: 4.7, uptime: 89.2, source: 'demo', is_active: false, transactions: 20, alerts: 0 },
                ]
            });
            const demoSender = '0x' + '7ef02'.repeat(8);
            const demoReceiver = '0x' + 'a48c9'.repeat(8);
            const demoAlerts = [
                {
                    id: 901,
                    alert_id: 901,
                    tx_hash: '0x' + '9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4c'.repeat(2),
                    sender: demoReceiver, receiver: demoSender,
                    severity: 'critical',
                    anomaly_score: 92.4,
                    model_confidence: 96,
                    reason: '12.4x volume spike vs. baseline; off-hours activity (early morning)',
                    initial_reason: '12.4x volume spike vs. baseline; off-hours activity (early morning)',
                    message: 'Anomaly score 92.40 (critical): 12.4x volume spike vs. baseline',
                    is_resolved: false,
                    timestamp: new Date(Date.now() - 120000).toISOString()
                },
                {
                    id: 902,
                    alert_id: 902,
                    tx_hash: '0x' + '8b4c2e1f9a0b1c2d3e4f5a6b7c8d9e0f'.repeat(2),
                    sender: demoSender, receiver: demoReceiver,
                    severity: 'high',
                    anomaly_score: 74.5,
                    model_confidence: 89,
                    reason: 'unusual transaction frequency (4.2x baseline)',
                    initial_reason: 'unusual transaction frequency (4.2x baseline)',
                    message: 'Anomaly score 74.50 (high): unusual transaction frequency (4.2x baseline)',
                    is_resolved: false,
                    timestamp: new Date(Date.now() - 360000).toISOString()
                },
                {
                    id: 903,
                    alert_id: 903,
                    tx_hash: '0x' + '4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a'.repeat(2),
                    severity: 'medium',
                    anomaly_score: 48.0,
                    model_confidence: 78,
                    reason: 'elevated transaction value',
                    initial_reason: 'elevated transaction value',
                    message: 'Anomaly score 48.00 (medium): elevated transaction value',
                    is_resolved: true,
                    timestamp: new Date(Date.now() - 900000).toISOString()
                }
            ];
            setLiveAlerts(prev => prev.length > 0 ? prev : demoAlerts.filter(a => !a.is_resolved));
            setAlertHistory(prev => prev.length > 0 ? prev : demoAlerts);
            dispatchFeed({ type: 'seed', rows: [
                {
                    full_hash: '0x' + '3a9f1b2c7e8d9a0b1c2d3e4f5a6b7c8d'.repeat(2),
                    type: 'Native Transfer',
                    timestamp: new Date().toISOString(),
                    sender: demoReceiver, receiver: demoSender,
                    value: 125.5, asset_symbol: 'QIE', source_chain: 'QIE', destination_chain: 'QIE',
                    amt: '125.50 QIE',
                    severity: 'low',
                    model_unavailable: false,
                    status: 'confirmed'
                },
                {
                    full_hash: demoAlerts[1].tx_hash,
                    type: 'Cross-Chain Bridge',
                    timestamp: new Date(Date.now() - 4000).toISOString(),
                    sender: demoSender, receiver: demoReceiver,
                    value: 1420, asset_symbol: 'QIE', source_chain: 'Ethereum', destination_chain: 'QIE',
                    anomaly_score: demoAlerts[1].anomaly_score, reason: demoAlerts[1].reason,
                    amt: '1,420.00 QIE',
                    severity: 'high',
                    model_unavailable: false,
                    status: 'pending'
                },
                {
                    full_hash: '0x' + '1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f'.repeat(2),
                    type: 'Oracle Update',
                    timestamp: new Date(Date.now() - 9000).toISOString(),
                    sender: '0x' + 'bc814'.repeat(8), receiver: demoSender,
                    value: 0, asset_symbol: 'QIE', source_chain: 'QIE', destination_chain: 'QIE',
                    amt: '0 QIE',
                    severity: 'low',
                    model_unavailable: false,
                    status: 'confirmed'
                }
            ] });

            const mockTxTypes = [
                'Native Transfer',
                'Cross-Chain Bridge',
                'Token Transfer',
                'Oracle Update',
                'DEX Swap / LP',
                'Smart Contract Call'
            ];

            interval = setInterval(() => {
                setNodeStatus(prev => ({ ...prev, height: (prev.height || 1245000) + 1 }));
                const mockSevList = ['low', 'low', 'low', 'medium', 'high', 'critical'];
                const mockSev = mockSevList[Math.floor(Math.random() * mockSevList.length)];
                const chosenType = mockTxTypes[Math.floor(Math.random() * mockTxTypes.length)];
                const isZeroValCall = chosenType === 'Oracle Update' || chosenType === 'Smart Contract Call';
                const amtNum = isZeroValCall ? 0 : parseFloat((Math.random() * 450 + 10).toFixed(2));
                const randomHex = Array.from(crypto.getRandomValues(new Uint8Array(32)),
                    byte => byte.toString(16).padStart(2, '0')).join('');
                const mockStatus = Math.random() < 0.25 ? 'pending' : 'confirmed';
                const isSettledBridge = chosenType === 'Cross-Chain Bridge' && mockStatus === 'confirmed';
                const mockScore = mockSev === 'critical' ? +(88 + Math.random() * 10).toFixed(1)
                    : mockSev === 'high' ? +(70 + Math.random() * 9).toFixed(1) : null;
                const mockReason = mockSev === 'critical' ? 'Volume spike detected vs baseline'
                    : mockSev === 'high' ? 'Unusual frequency pattern (3.8x baseline)' : null;

                const newTx = {
                    full_hash: `0x${randomHex}`,
                    type: chosenType,
                    timestamp: new Date().toISOString(),
                    sender: '0x' + randomHex.slice(0, 40),
                    receiver: demoReceiver,
                    value: amtNum, asset_symbol: 'QIE', destination_chain: 'QIE',
                    anomaly_score: mockScore, reason: mockReason,
                    amt: amtNum === 0 ? '0 QIE' : `${amtNum.toFixed(2)} QIE`,
                    severity: mockSev,
                    model_unavailable: false,
                    status: mockStatus
                };
                dispatchFeed({ type: 'event', row: newTx, demo: true });

                setDailyStats(prev => {
                    if (!prev) return prev;
                    const prevCounts = prev.severity_counts || { low: 0, medium: 0, high: 0, critical: 0 };
                    return {
                        ...prev,
                        total_transactions: (prev.total_transactions || 0) + 1,
                        severity_counts: {
                            ...prevCounts,
                            [mockSev]: (prevCounts[mockSev] || 0) + 1
                        }
                    };
                });

                if (mockSev === 'high' || mockSev === 'critical') {
                    setStats(prev => ({
                        ...prev,
                        anomalies24h: (prev.anomalies24h || 0) + 1
                    }));
                    const reason = mockReason;
                    const alertId = Date.now();
                    const newAlert = {
                        id: alertId,
                        alert_id: alertId,
                        tx_hash: newTx.full_hash,
                        sender: newTx.sender, receiver: newTx.receiver,
                        severity: mockSev,
                        anomaly_score: mockScore,
                        model_confidence: Math.floor(88 + Math.random() * 10),
                        reason,
                        initial_reason: reason,
                        message: `Anomaly score (${mockSev}): ${reason}`,
                        is_resolved: false,
                        timestamp: new Date().toISOString()
                    };
                    setLiveAlerts(prev => [newAlert, ...prev].slice(0, 20));
                    setAlertHistory(prev => [newAlert, ...prev].slice(0, 50));
                }

                setVolumeHistory(prev => {
                    if (!prev || prev.length === 0) return prev;
                    const updated = [...prev];
                    const lastIdx = updated.length - 1;
                    updated[lastIdx] = {
                        ...updated[lastIdx],
                        count: (updated[lastIdx].count || 0) + 1,
                        volume: Math.round((updated[lastIdx].volume || 0) + amtNum),
                        bridgeVolume: Math.round((updated[lastIdx].bridgeVolume || 0) + (isSettledBridge ? amtNum : 0)),
                    };
                    return updated;
                });

                if (chosenType === 'Cross-Chain Bridge') {
                    setBridgeRoutes(prev => {
                        if (!prev || prev.length === 0) return prev;
                        const idx = Math.floor(Math.random() * prev.length);
                        const updated = [...prev];
                        updated[idx] = {
                            ...updated[idx],
                            transactions: (updated[idx].transactions || 0) + 1,
                            volume: Math.round((updated[idx].volume || 0) + amtNum),
                            settled_volume: Math.round((updated[idx].settled_volume || 0) + (isSettledBridge ? amtNum : 0)),
                            flagged: (mockSev === 'high' || mockSev === 'critical') ? updated[idx].flagged + 1 : updated[idx].flagged
                        };
                        return updated;
                    });
                }
            }, 3000);
        } else {
            fetchPublicNodeStatus();

            if (walletAddress || isAuthenticated()) {
                fetchProtectedRealData();
            }

            interval = setInterval(() => {
                fetchPublicNodeStatus();
                if (walletAddress || isAuthenticated()) {
                    fetchProtectedRealData();
                }
            }, 5000);
        }

        return () => clearInterval(interval);
    }, [dataSource, isDemoModeEnabled, walletAddress, fetchPublicNodeStatus, fetchProtectedRealData]);

    // Keep alert queries independent of node polling and demo feed timers.
    useEffect(() => {
        fetchFilteredAlerts();
    }, [fetchFilteredAlerts]);

    // When switching to Transactions tab in REAL mode, refresh current page immediately
    useEffect(() => {
        if (dataSource === 'REAL' && activeSection === 'transactions' && (walletAddress || isAuthenticated())) {
            fetchTransactionPage(txPage);
        }
    }, [activeSection, dataSource, walletAddress, txPage, fetchTransactionPage]);

    // WebSocket live feed
    useEffect(() => {
        if (dataSource !== 'REAL' || !(walletAddress || isAuthenticated())) return;


        let disposed = false;
        let refreshTimer = null;
        let statsRefreshTimer = null;
        const scheduleAlertRefresh = () => {
            if (refreshTimer !== null) return;
            refreshTimer = setTimeout(() => {
                refreshTimer = null;
                if (!disposed) refreshAlertDataRef.current?.();
            }, 150);
        };
        const scheduleStatsRefresh = () => {
            if (statsRefreshTimer !== null) return;
            statsRefreshTimer = setTimeout(() => {
                statsRefreshTimer = null;
                if (!disposed) refreshDailyStatsRef.current?.();
            }, 250);
        };
        const socket = io({
            transports: ['websocket', 'polling'],
            auth: callback => callback({ token: getToken() }),
        });
        const recoverSocketAuth = async () => {
            if (disposed || !getToken()) return;
            const response = await authedFetch('/api/v1/auth/me').catch(() => null);
            if (!disposed && response?.ok) socket.connect();
        };
        socket.on('connect_error', error => {
            setSocketTransport(null);
            if (error.message === 'Connection rejected by server') recoverSocketAuth();
        });
        socket.on('disconnect', reason => {
            setSocketTransport(null);
            if (reason === 'io server disconnect') recoverSocketAuth();
        });

        socket.on('connect', () => {
            setBackendStatus('online');
            const engine = socket.io.engine;
            setSocketTransport(engine.transport.name);
            engine.once('upgrade', transport => {
                if (!disposed && socket.connected && socket.io.engine === engine) setSocketTransport(transport.name);
            });
            refreshTxPageRef.current?.();
        });

        function observeDelivery(event) {
            if (socket.io.engine.transport.name !== 'websocket' || !Number.isFinite(event.emitted_at_ms)) return;
            const difference = Date.now() - event.emitted_at_ms;
            setWsDeliveryLatency(difference >= 0 ? difference : null);
        }

        socket.on('new_transaction', (tx) => {
            if (disposed) return;
            observeDelivery(tx);
            setInferenceSamples(prev => appendInference(prev, tx));
            setDrawerSelection(prev => prev && prev.id === tx.id
                ? { id: tx.id, status_history: tx.status_history } : prev);
            scheduleAlertRefresh();
            scheduleStatsRefresh();
            if (tx.is_update) {
                setLiveAlerts(prev => updateAlertAssessments(prev, tx));
                setToastAlerts(prev => updateAlertAssessments(prev, tx));
                setAlertHistory(prev => updateAlertAssessments(prev, tx));
            }
            dispatchFeed({
                type: 'event', row: transactionRow(tx), isUpdate: tx.is_update,
                laterPage: txPageRef.current !== 1,
            });
        });

        socket.on('new_anomaly', (anomaly) => {
            scheduleAlertRefresh();
            scheduleStatsRefresh();
            dispatchFeed({ type: 'anomaly', hash: anomaly.tx_hash, severity: anomaly.severity });
        });

        socket.on('new_alert', (alert) => {
            observeDelivery(alert);
            const incoming = {
                ...alert,
                id: alert.id ?? alert.alert_id,
                alert_id: alert.alert_id ?? alert.id,
                initial_reason: alert.initial_reason || alert.reason || alert.message,
                timestamp: alert.timestamp || alert.created_at,
            };
            setLiveAlerts(prev => [incoming, ...prev.filter(item => item.alert_id !== incoming.alert_id)].slice(0, ALERT_PAGE_SIZE));
            const toastKey = String(incoming.alert_id ?? incoming.tx_hash ?? Date.now());
            setToastAlerts(prev => [{ ...incoming, _toastKey: toastKey }, ...prev.filter(t => t._toastKey !== toastKey)].slice(0, 3));
            const existingTimer = toastTimersRef.current.get(toastKey);
            if (existingTimer) clearTimeout(existingTimer);
            const timerId = setTimeout(() => {
                setToastAlerts(prev => prev.filter(t => t._toastKey !== toastKey));
                toastTimersRef.current.delete(toastKey);
            }, 8000);
            toastTimersRef.current.set(toastKey, timerId);
            scheduleAlertRefresh();
        });

        socket.on('alert_resolved', (resolved) => {
            scheduleAlertRefresh();
            setLiveAlerts(prev => removeResolvedAlert(prev, resolved.alert_id));
            setToastAlerts(prev => removeResolvedAlert(prev, resolved.alert_id));
            setAlertHistory(prev => prev.map(alert => (
                (alert.id === resolved.alert_id || alert.alert_id === resolved.alert_id)
                    ? { ...alert, is_resolved: true }
                    : alert
            )));
            setSelectedAlertIds(prev => prev.filter(id => id !== resolved.alert_id));
        });

        socket.on('node_status', (ns) => {
            setNodeStatus(prev => ({
                ...prev,
                online: typeof ns.online === 'boolean' ? ns.online : prev.online,
                height: ns.height ?? prev.height,
                synced: typeof ns.healthy === 'boolean' ? ns.healthy : null,
            }));
        });

        return () => {
            disposed = true;
            setSocketTransport(null);
            clearTimeout(refreshTimer);
            clearTimeout(statsRefreshTimer);
            socket.disconnect();
        };
    }, [dataSource, walletAddress]);

    const isAuthed = mounted && (dataSource === 'MOCK' || (typeof window !== 'undefined' && (!!walletAddress || isAuthenticated())));

    const severityCounts = dailyStats?.severity_counts || { low: 0, medium: 0, high: 0, critical: 0 };
    const totalSeverityDetections = (severityCounts.low || 0) + (severityCounts.medium || 0) + (severityCounts.high || 0) + (severityCounts.critical || 0);

    const hasTrafficCount = volumeHistory.some(v => (v.count || 0) > 0);
    const verifiedBridgeRoutes = useMemo(
        () => bridgeRoutes.filter(r => r.is_verified_bridge),
        [bridgeRoutes]
    );
    const hasSettledRouteLiquidity = verifiedBridgeRoutes.some(r => Number(r.settled_volume || 0) > 0);

    const nodeSyncMeta = backendStatus === 'offline'
        ? { label: 'Status unavailable', dot: 'bg-red-400' }
        : nodeStatus.synced === true
        ? { label: 'Synced', dot: 'bg-green-400 ', text: 'text-green-400' }
        : nodeStatus.synced === false
            ? { label: 'Syncing', dot: 'bg-yellow-400 ', text: 'text-yellow-400' }
            : nodeStatus.online === false
                ? { label: 'Offline', dot: 'bg-red-400', text: 'text-red-400' }
                : { label: 'Sync unknown', dot: 'bg-slate-400', text: 'text-slate-400' };

    useEffect(() => {
        if (dataSource !== 'MOCK') return;
        const now = Date.now();
        const open = new Set(alertHistory.filter(alert => {
            const created = parseUtcDate(alert.created_at || alert.timestamp)?.getTime();
            return !alert.is_resolved && ['medium', 'high', 'critical'].includes(alert.severity)
                && created >= now - 86400000 && created <= now;
        }).map(alert => alert.tx_hash || alert.id || alert.alert_id));
        setStats(prev => ({ ...prev, anomalies24h: open.size }));
    }, [dataSource, alertHistory]);

    // Paginated slices for Transactions (in MOCK mode), Bridge Routes, and Validators
    const feedToggle = isAuthed && feed.loaded && (
        <FeedToggle paused={!!feed.snapshot} arrivals={Math.max(0, feed.total - txTotal)}
            onToggle={() => {
                if (!feed.snapshot) {
                    dispatchFeed({ type: 'pause', at: Date.now() });
                    return;
                }
                dispatchFeed({ type: 'resume' });
                if (txPage !== 1) setTxPage(1);
                else fetchTransactionPage(1);
            }} />
    );
    const totalTxPages = Math.max(1, Math.ceil((dataSource === 'MOCK' ? transactions.length : txTotal) / TX_PAGE_SIZE));
    const displayedTransactions = dataSource === 'MOCK'
        ? transactions.slice((txPage - 1) * TX_PAGE_SIZE, txPage * TX_PAGE_SIZE)
        : transactions;

    const totalBridgePages = Math.max(1, Math.ceil(bridgeRoutes.length / BRIDGE_PAGE_SIZE));
    const displayedBridgeRoutes = bridgeRoutes.slice(
        (bridgePage - 1) * BRIDGE_PAGE_SIZE,
        bridgePage * BRIDGE_PAGE_SIZE
    );

    const allValidators = validatorStats.top_validators || [];
    const totalValidatorPages = Math.max(1, Math.ceil(allValidators.length / VALIDATOR_PAGE_SIZE));
    const displayedValidators = allValidators.slice(
        (validatorPage - 1) * VALIDATOR_PAGE_SIZE,
        validatorPage * VALIDATOR_PAGE_SIZE
    );

    // Active Filtered Alerts for UI display
    const displayedAlerts = useMemo(() => {
        if (viewingAlerts && inspectedAlertId != null) {
            return alertHistory.filter(a => (a.alert_id ?? a.id) === inspectedAlertId);
        }
        if (dataSource === 'REAL') return alertHistory;
        const base = alertHistory.length > 0 ? alertHistory : liveAlerts;
        return base.filter(alert => {
            if (alertFilterSeverity && (alert.severity || '').toLowerCase() !== alertFilterSeverity.toLowerCase()) {
                return false;
            }
            if (alertFilterResolved !== '') {
                const isResolved = !!alert.is_resolved;
                const wantResolved = alertFilterResolved === 'true';
                if (isResolved !== wantResolved) {
                    return false;
                }
            }
            if (alertFilterTxHash.trim()) {
                const term = alertFilterTxHash.trim().toLowerCase();
                const hash = (alert.tx_hash || alert.transaction_hash || '').toLowerCase();
                if (!hash.includes(term)) {
                    return false;
                }
            }
            if (alertFilterFrom) {
                const alertDate = parseUtcDate(alert.timestamp || alert.created_at);
                const fromDate = new Date(alertFilterFrom);
                if (alertDate && !isNaN(fromDate.getTime()) && alertDate < fromDate) {
                    return false;
                }
            }
            if (alertFilterTo) {
                const alertDate = parseUtcDate(alert.timestamp || alert.created_at);
                const toDate = new Date(alertFilterTo);
                toDate.setHours(23, 59, 59, 999);
                if (alertDate && !isNaN(toDate.getTime()) && alertDate > toDate) {
                    return false;
                }
            }
            return true;
        });
    }, [dataSource, viewingAlerts, inspectedAlertId, alertHistory, liveAlerts, alertFilterSeverity, alertFilterResolved, alertFilterTxHash, alertFilterFrom, alertFilterTo]);

    const unresolvedDisplayedIds = useMemo(
        () => displayedAlerts.filter(a => !a.is_resolved && (a.id ?? a.alert_id)).map(a => a.id ?? a.alert_id),
        [displayedAlerts]
    );

    const toggleSelectAlert = (alertId) => {
        setSelectedAlertIds(prev =>
            prev.includes(alertId) ? prev.filter(id => id !== alertId) : [...prev, alertId]
        );
    };

    const toggleSelectAllUnresolved = () => {
        if (unresolvedDisplayedIds.length === 0) return;
        const allSelected = unresolvedDisplayedIds.every(id => selectedAlertIds.includes(id));
        if (allSelected) {
            setSelectedAlertIds(prev => prev.filter(id => !unresolvedDisplayedIds.includes(id)));
        } else {
            setSelectedAlertIds(prev => Array.from(new Set([...prev, ...unresolvedDisplayedIds])));
        }
    };

    const activeAlerts = isAuthed
        ? activeAlertPreview(liveAlerts, dataSource === 'MOCK' ? alertHistory : [])
        : [];
    const feedStatus = dataSource === 'MOCK' ? 'Demo feed' : backendStatus === 'offline' ? 'API offline'
        : socketTransport === 'websocket' ? 'Socket connected' : socketTransport ? 'Socket polling'
        : backendStatus === 'online' ? 'API polling' : 'Connecting';
    const current = sections[activeSection];

    return (
        <div className="console-shell">
            <ConsoleNavigation theme={theme} active={activeSection}
                navigate={section => section === 'alerts' && inspectedAlertId != null ? openAlerts() : setActiveSection(section)}
                open={sidebarOpen} setOpen={setSidebarOpen} height={nodeStatus.height} sync={nodeSyncMeta}
                demo={dataSource === 'MOCK'} onConnect={handleWalletConnect}
                alertCount={activeAlerts.length} />
            <main className="workspace" ref={scrollArea} id="main-content" tabIndex={-1}>
                <div className="workspace-inner">
                    <div className="page-heading">
                        <div><h1>{current.title}</h1><p>{current.description}</p></div>
                        <span className="feed-status"><span className={'status-dot ' + (backendStatus === 'offline' ? 'bg-red-400' : socketTransport ? 'bg-green-400' : 'bg-slate-400')} />{feedStatus}</span>
                    </div>
                    {backendStatus === 'offline' && <div className="notice" role="status"><AlertTriangle /><span>The ValiGuard API is offline. Live readings are unavailable.</span><button onClick={fetchPublicNodeStatus}><RefreshCw />Retry</button></div>}
                    {backendStatus === 'online' && modelLoaded === false && dataSource === 'REAL' && <div className="notice" role="status"><AlertTriangle /><span>The anomaly model is unavailable. Incoming transactions are recorded as unscored.</span></div>}
                        {/* Dynamic Section Rendering */}
                        <AnimatePresence mode="wait" initial={false}>

                            {/* DASHBOARD TAB */}
                            {activeSection === 'dashboard' && (
                                <motion.div
                                    key="dashboard"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    exit={{ opacity: 0 }}
                                    transition={{ duration: 0.3 }}
                                    className="space-y-6"
                                >
                                    <FeedHealth backend={backendStatus} node={nodeStatus.online} feeds={feedHealth}
                                        model={modelLoaded} authenticated={isAuthed} transport={socketTransport}
                                        demo={isDemoModeEnabled} />
                                    <MetricStrip stats={stats} />
                                    <div className="telemetry-grid">
                                        <TrafficPanel colors={chartColors} history={volumeHistory} accessible={isAuthed} metric={trafficMetric}
                                            setMetric={setTrafficMetric} sampleHistory={generateLast7DaysVolumeHistory} />
                                        <RiskPanel counts={dailyStats?.severity_counts} total={totalSeverityDetections} accessible={isAuthed} openAlerts={openAlerts} />
                                    </div>

                                    {/* Unified Single-Pane Operational Panels: Live Alerts + Validator Voting Power */}
                                    <div className="operations-grid grid grid-cols-1 xl:grid-cols-2 gap-4">
                                        {/* Security alerts Preview */}
                                        <div className="bg-slate-800 rounded-2xl border border-slate-700 p-6 flex flex-col">
                                            <div className="flex items-center justify-between mb-4">
                                                <div>
                                                    <h3 className="text-lg font-medium text-slate-100 flex items-center gap-2">
                                                        <Bell className="w-4 h-4 text-red-400" />
                                                        Security alerts
                                                    </h3>
                                                    <p className="text-xs text-slate-400">Unresolved detections</p>
                                                </div>
                                                <button
                                                    type="button"
                                                    onClick={() => openAlerts()}
                                                    className="text-xs text-blue-400 hover:text-blue-300 font-medium flex items-center gap-1"
                                                >
                                                    View all <ChevronRight className="w-3.5 h-3.5" />
                                                </button>
                                            </div>
                                            <div className="space-y-3 flex-1">
                                                {activeAlerts.length === 0 ? (
                                                    <div className="h-40 flex flex-col items-center justify-center text-slate-500 text-sm">
                                                        <CheckCircle className="w-6 h-6 mb-2 text-emerald-500/60" />
                                                        <span>{!isAuthed ? 'Connect a wallet to inspect alerts' : 'No active security alerts'}</span>
                                                    </div>
                                                ) : (
                                                    activeAlerts.slice(0, 4).map((alert, idx) => {
                                                        const sev = (alert.severity || 'medium').toLowerCase();
                                                        const style = SEVERITY_STYLES[sev] || SEVERITY_STYLES.medium;
                                                        const Icon = style.icon;
                                                        const alertId = alert.id ?? alert.alert_id;
                                                        return (
                                                            <div key={alertId || alert.tx_hash || idx} className={`${style.bg} ${style.border} border rounded-xl p-3 flex items-start justify-between gap-3`}>
                                                                <div className="flex items-start gap-2.5 min-w-0">
                                                                    <Icon className={`${style.text} w-4 h-4 mt-0.5 shrink-0`} />
                                                                    <div className="min-w-0">
                                                                        <div className="flex items-center gap-2">
                                                                            <span className={`text-xs font-medium ${style.text}`}>{style.label}</span>
                                                                            <span className="text-[11px] text-slate-400">{formatTimeAgo(alert.timestamp || alert.created_at)}</span>
                                                                        </div>
                                                                        <AlertReasons alert={alert} compact />
                                                                        <div className="text-[11px] text-slate-400 font-mono">
                                                                            Score: {alert.anomaly_score != null ? Number(alert.anomaly_score).toFixed(1) : '—'}
                                                                            {alert.model_confidence != null ? ` • Confidence: ${alert.model_confidence}%` : ''}
                                                                        </div>
                                                                    </div>
                                                                </div>
                                                            <div className="flex flex-col items-end gap-1.5 shrink-0">
                                                                <button type="button" className="quiet-link inspect-link"
                                                                    onClick={() => openAlerts({ alert })}>
                                                                    Inspect <ChevronRight aria-hidden="true" />
                                                                </button>
                                                                {alertId && !alert.is_resolved && isOperator && (
                                                                    <button
                                                                        type="button"
                                                                        onClick={() => handleResolveAlert(alertId)}
                                                                        className="text-[11px] bg-slate-900/70 hover:bg-slate-900 text-emerald-400 border border-emerald-500/30 px-2.5 py-1 rounded-lg shrink-0"
                                                                    >
                                                                        Resolve
                                                                    </button>
                                                                )}
                                                            </div>
                                                        </div>
                                                    );
                                                })
                                            )}
                                        </div>
                                    </div>

                                    {/* Validator voting power Preview */}
                                        <div className="bg-slate-800 rounded-2xl border border-slate-700 p-6 flex flex-col">
                                            <div className="flex items-center justify-between mb-4">
                                                <div>
                                                    <h3 className="text-lg font-medium text-slate-100 flex items-center gap-2">
                                                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                                                        Validator voting power
                                                    </h3>
                                                    <p className="text-xs text-slate-400">
                                                        Node {nodeStatus.height != null ? `#${nodeStatus.height.toLocaleString()}` : '—'} • {nodeSyncMeta.label} • Avg Uptime: {validatorStats.avg_uptime != null ? `${validatorStats.avg_uptime}%` : '—'}
                                                    </p>
                                                </div>
                                                <button
                                                    type="button"
                                                    onClick={() => setActiveSection('validators')}
                                                    className="text-xs text-blue-400 hover:text-blue-300 font-medium flex items-center gap-1"
                                                >
                                                    View validators <ChevronRight className="w-3.5 h-3.5" />
                                                </button>
                                            </div>
                                            {!isAuthed ? (
                                                <div className="flex-1 flex items-center justify-center text-sm text-slate-400 py-8">
                                                    Connect wallet to inspect validator voting power distribution.
                                                </div>
                                            ) : allValidators.length === 0 ? (
                                                <div className="flex-1 flex items-center justify-center text-sm text-slate-500 py-8">
                                                    Synchronizing QIE validator metrics...
                                                </div>
                                            ) : (
                                                <div className="space-y-3 flex-1">
                                                    {allValidators.slice(0, 4).map((v, idx) => (
                                                        <div key={v.address || idx} className="bg-slate-900/50 border border-slate-700/60 rounded-xl p-3">
                                                            <div className="flex items-center justify-between text-xs mb-1.5">
                                                                <span className="font-medium text-slate-200 truncate">{v.name || `Validator ${idx + 1}`}</span>
                                                                <div className="flex items-center gap-2 shrink-0">
                                                                    <span className={`px-1.5 py-0.5 rounded text-xs font-medium ${v.is_active ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'}`}>
                                                                        {v.is_active ? 'Online' : 'Offline'}
                                                                    </span>
                                                                    <span className="font-mono text-slate-100">{v.voting_power != null ? `${v.voting_power}%` : '—'}</span>
                                                                </div>
                                                            </div>
                                                            <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
                                                                <div
                                                                    className="h-full bg-emerald-500 rounded-full transition-colors duration-500"
                                                                    style={{ width: `${Math.min(100, Math.max(0, Number(v.voting_power || 0)))}%` }}
                                                                ></div>
                                                            </div>
                                                        </div>
                                                    ))}
                                                </div>
                                            )}
                                        </div>
                                    </div>

                                    {/* Live Transactions Stream Preview */}
                                    <div className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden">
                                        <div className="p-5 border-b border-slate-700 flex flex-wrap gap-3 items-center justify-between">
                                            <div>
                                                <h3 className="text-lg font-medium text-slate-100">Recent transactions</h3>
                                                <p className="text-xs text-slate-400">{feed.snapshot ? 'Snapshot of bridge and chain events' : 'Latest scored bridge and chain events'}</p>
                                            </div>
                                            <div className="feed-actions">
                                                {feedToggle}
                                                <button
                                                    type="button"
                                                    onClick={() => setActiveSection('transactions')}
                                                    className="text-xs text-blue-400 hover:text-blue-300 font-medium flex items-center gap-1"
                                                >
                                                    Full Feed <ChevronRight className="w-3.5 h-3.5" />
                                                </button>
                                            </div>
                                        </div>
                                        <div className="overflow-x-auto">
                                            <table className="transaction-table w-full text-left border-collapse text-sm">
                                                <thead className="bg-slate-900/50 text-slate-400 text-xs">
                                                    <tr>
                                                        <th className="p-3.5">Tx Hash</th>
                                                        <th className="p-3.5">Type</th>
                                                    <th className="p-3.5">{feed.snapshot ? 'Age at pause' : 'Age'}</th>
                                                        <th className="p-3.5">From</th>
                                                        <th className="p-3.5">Amount</th>
                                                    <th className="p-3.5">Status</th>
                                                        <th className="p-3.5">Risk</th>
                                                    </tr>
                                                </thead>
                                                <tbody className="divide-y divide-slate-700">
                                                    {transactions.slice(0, 6).length === 0 ? (
                                                        <tr>
                                                            <td colSpan={7} className="p-6 text-center text-slate-500">
                                                                {isAuthed ? 'Waiting for live transactions...' : 'Connect wallet to inspect recent transaction risk telemetry.'}
                                                            </td>
                                                        </tr>
                                                    ) : (
                                                        transactions.slice(0, 6).map((tx, idx) => {
                                                            const style = resolveRiskBadgeStyle(tx);
                                                            return (
                                                                <tr key={tx.id ?? tx.full_hash ?? idx} className="transaction-row" onClick={event => selectRow(event, tx)}>
                                                                    <td className="p-3.5 font-mono text-xs text-blue-400"><TransactionKey tx={tx} onView={showTransaction} /></td>
                                                                    <td className="p-3.5 text-slate-200">{tx.type}</td>
                                                                    <td className="p-3.5 text-slate-400">{formatTimeAgo(tx.timestamp, feed.snapshot?.at)}</td>
                                                                    <td className="p-3.5 font-mono text-xs text-slate-300" data-party="From"><CopyValue label="sender address" value={tx.sender} /></td>
                                                                    <td className="p-3.5 text-slate-200 font-medium">{tx.amt}</td>
                                                                    <td className="p-3.5"><TransactionLifecycle tx={tx} /></td>
                                                                    <td className="p-3.5">
                                                                        <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${style.bg} ${style.text} border ${style.border}`}>
                                                                            {style.label}
                                                                        </span>
                                                                    </td>
                                                                </tr>
                                                            );
                                                        })
                                                    )}
                                                </tbody>
                                            </table>
                                        </div>
                                    </div>
                                </motion.div>
                            )}

                            {/* TRANSACTIONS TAB (15 per page with Pagination Controls) */}
                            {activeSection === 'transactions' && (
                                <motion.div
                                    key="transactions"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    exit={{ opacity: 0 }}
                                    className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden"
                                >
                                    <div className="p-6 border-b border-slate-700 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                                        <div>
                                            <h3 className="text-xl font-medium text-slate-100">Transaction history</h3>
                                            <span className="text-xs text-slate-400">
                                                Showing {displayedTransactions.length} of {dataSource === 'MOCK' ? transactions.length : txTotal} transactions (Page {txPage} of {totalTxPages})
                                            </span>
                                        </div>
                                        {feedToggle}
                                    </div>
                                    <div className="overflow-x-auto">
                                        <table className="transaction-table w-full text-left border-collapse">
                                            <thead className="bg-slate-900/50 text-slate-400 text-sm">
                                                <tr>
                                                    <th className="p-4">Tx Hash</th>
                                                    <th className="p-4">Type</th>
                                                    <th className="p-4">{feed.snapshot ? 'Age at pause' : 'Age'}</th>
                                                    <th className="p-4">From</th>
                                                    <th className="p-4">To</th>
                                                    <th className="p-4">Amount</th>
                                                    <th className="p-4">Status</th>
                                                    <th className="p-4">Risk</th>
                                                </tr>
                                            </thead>
                                            <tbody className="divide-y divide-slate-700">
                                                {displayedTransactions.length === 0 ? (
                                                    <tr>
                                                            <td colSpan={8} className="p-8 text-center text-slate-400">
                                                            {isAuthed ? 'No transactions recorded yet' : 'Connect a wallet to inspect transaction history'}
                                                        </td>
                                                    </tr>
                                                ) : (
                                                    displayedTransactions.map((tx, i) => {
                                                        const style = resolveRiskBadgeStyle(tx);
                                                        return (
                                                            <tr key={tx.id ?? tx.full_hash ?? i} className="transaction-row" onClick={event => selectRow(event, tx)}>
                                                                <td className="p-4 font-mono text-blue-400"><TransactionKey tx={tx} onView={showTransaction} /></td>
                                                                <td className="p-4">
                                                                    <span className="px-2.5 py-1 rounded-md bg-slate-700/80 border border-slate-600/50 text-xs font-medium text-slate-200">
                                                                        {tx.type}
                                                                    </span>
                                                                </td>
                                                                <td className="p-4 text-slate-400 font-mono text-xs">{formatTimeAgo(tx.timestamp, feed.snapshot?.at)}</td>
                                                                <td className="p-4 font-mono text-slate-400 text-xs" data-party="From"><CopyValue label="sender address" value={tx.sender} /></td>
                                                                <td className="p-4 font-mono text-slate-400 text-xs" data-party="To"><CopyValue label="receiver address" value={tx.receiver} /></td>
                                                                <td className="p-4 font-medium font-mono text-sm">{tx.amt}</td>
                                                                <td className="p-4">
                                                                    <div className="flex items-center gap-1.5">
                                                                        {tx.raw_entry && (
                                                                            <span className="px-2 py-0.5 rounded bg-slate-700 text-slate-300 border border-slate-600 text-xs font-medium">
                                                                                RAW
                                                                            </span>
                                                                        )}
                                                                        <TransactionLifecycle tx={tx} />
                                                                    </div>
                                                                </td>
                                                                <td className="p-4">
                                                                    <span className={`px-2 py-1 rounded text-xs font-medium ${style.bg} ${style.text} border ${style.border}`}>
                                                                        {style.label}
                                                                    </span>
                                                                </td>
                                                            </tr>
                                                        );
                                                    })
                                                )}
                                            </tbody>
                                        </table>
                                    </div>

                                    {/* Pagination Footer */}
                                    {!feed.snapshot && <PaginationControls
                                        currentPage={txPage}
                                        totalPages={totalTxPages}
                                        onPageChange={setTxPage}
                                    />}
                                </motion.div>
                            )}

                            {/* VALIDATORS TAB (All Online & Offline Validators + Pagination) */}
                            {activeSection === 'validators' && (
                                <motion.div
                                    key="validators"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    className="space-y-6"
                                >
                                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                                        <div>
                                            <h3 className="text-xl font-medium text-slate-100">Network validators</h3>
                                            {isAuthed && allValidators.length > 0 && (
                                                <p className="text-xs text-slate-400 mt-0.5">
                                                    {validatorStats.active_validators ?? 0} Active (Online) • {(validatorStats.total_validators ?? allValidators.length) - (validatorStats.active_validators ?? 0)} Standby (Offline) • Avg Uptime: {validatorStats.avg_uptime != null ? `${validatorStats.avg_uptime}%` : '—'}
                                                </p>
                                            )}
                                        </div>
                                        <span className="text-xs text-slate-400 font-mono">/api/v1/analytics/validator-stats</span>
                                    </div>

                                    {!isAuthed ? (
                                        <div className="bg-slate-800 p-12 rounded-2xl border border-slate-700 text-center flex flex-col items-center">
                                            <Lock className="w-10 h-10 mb-3 text-slate-500" />
                                            <h4 className="text-lg font-medium text-slate-100">Connect wallet to View Validators</h4>
                                            <p className="text-sm text-slate-400 mt-1 max-w-md">Validator stake distribution, voting power, and RPC telemetry require authentication.</p>
                                            <button
                                                type="button"
                                                onClick={() => document.getElementById('wallet-connect-button')?.click()}
                                                className="mt-4 px-4 py-2 action-button rounded-lg text-sm font-medium transition-colors flex items-center gap-2 cursor-pointer"
                                            >
                                                <Wallet className="w-4 h-4" />
                                                Connect wallet
                                            </button>
                                        </div>
                                    ) : allValidators.length === 0 ? (
                                        <div className="bg-slate-800 p-12 rounded-2xl border border-slate-700 text-center text-slate-400">
                                            Synchronizing QIE network validators...
                                        </div>
                                    ) : (
                                        <>
                                            <div className="validator-grid">
                                                {displayedValidators.map((v, i) => (
                                                    <div key={v.address || i} className="bg-slate-800 p-6 rounded-2xl border border-slate-700 hover:border-blue-500/50 transition-colors">
                                                        <div className="flex items-center justify-between mb-4">
                                                            <div className="flex items-center gap-3">
                                                                <div className="w-10 h-10 rounded-lg bg-slate-700 flex items-center justify-center text-lg">
                                                                    <Shield size={18} />
                                                                </div>
                                                                <div>
                                                                    <h4 className="font-medium text-slate-100">{v.name || `Validator ${i + 1}`}</h4>
                                                                    <div className="text-xs text-slate-400 font-mono" title={v.address}>
                                                                        {(v.address || '').substring(0, 10)}...{(v.address || '').slice(-4)}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                            <div className="flex items-center gap-1.5">
                                                                <span className={`px-2 py-0.5 rounded text-xs font-medium ${v.is_active ? 'bg-green-500/10 text-green-400 border border-green-500/20' : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'}`}>
                                                                    {v.is_active ? 'Online' : 'Offline'}
                                                                </span>
                                                            </div>
                                                        </div>
                                                        <div className="space-y-2 text-sm border-t border-slate-700/50 pt-3">
                                                            <div className="flex justify-between">
                                                                <span className="text-slate-400">Voting Power</span>
                                                                <span className="font-mono text-slate-100">
                                                                    {v.voting_power != null ? `${v.voting_power}%` : '—'}
                                                                </span>
                                                            </div>
                                                            <div className="flex justify-between">
                                                                <span className="text-slate-400">Stake</span>
                                                                <span className="font-mono text-slate-100">
                                                                    {v.stake_amount != null ? `${Number(v.stake_amount).toLocaleString()} QIE` : '—'}
                                                                </span>
                                                            </div>
                                                            <div className="flex justify-between">
                                                                <span className="text-slate-400">Uptime</span>
                                                                <span className={v.uptime != null && Number(v.uptime) >= 95 ? 'text-green-400 font-mono' : 'text-yellow-400 font-mono'}>
                                                                    {v.uptime != null ? `${v.uptime}%` : '—'}
                                                                </span>
                                                            </div>
                                                            <div className="flex justify-between text-xs text-slate-500 pt-1">
                                                                <span>Transactions: {v.transactions ?? 0}</span>
                                                                <span>Alerts: {v.alerts ?? 0}</span>
                                                            </div>
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                            {totalValidatorPages > 1 && (
                                                <div className="bg-slate-800 rounded-xl border border-slate-700 overflow-hidden">
                                                    <PaginationControls
                                                        currentPage={validatorPage}
                                                        totalPages={totalValidatorPages}
                                                        onPageChange={setValidatorPage}
                                                    />
                                                </div>
                                            )}
                                        </>
                                    )}
                                </motion.div>
                            )}

                            {/* NEWS TAB */}
                            {activeSection === 'news' && (
                                <NewsDesk key="news" />
                            )}

                            {/* ALERTS TAB & MULTI-SELECT AUDIT UI */}
                            {activeSection === 'alerts' && (
                                <motion.div
                                    key="alerts"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    className="space-y-6"
                                >
                                    {inspectedAlertId != null ? (
                                        <div className="investigation-heading">
                                            <button type="button" className="quiet-link inspect-link" onClick={() => openAlerts()}>
                                                <ChevronLeft aria-hidden="true" /> All alerts
                                            </button>
                                            <h2>Alert #{inspectedAlertId}</h2>
                                        </div>
                                    ) : (
                                    <div className="bg-slate-800 p-5 rounded-2xl border border-slate-700 space-y-4">
                                        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-slate-700/60 pb-3">
                                            <div className="flex items-center gap-2">
                                                <Filter className="w-4 h-4 text-blue-400" />
                                                <h3 className="font-medium text-slate-100 text-base">Filter alerts</h3>
                                                {isAuthed && !isOperator && (
                                                    <span className="px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-xs text-slate-400 font-mono">
                                                        Read-Only Session
                                                    </span>
                                                )}
                                            </div>
                                            <div className="flex items-center gap-3">
                                                {isOperator && unresolvedDisplayedIds.length > 0 && (
                                                    <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer select-none">
                                                        <input
                                                            type="checkbox"
                                                            checked={unresolvedDisplayedIds.length > 0 && unresolvedDisplayedIds.every(id => selectedAlertIds.includes(id))}
                                                            onChange={toggleSelectAllUnresolved}
                                                            className="w-4 h-4 rounded border-slate-600 bg-slate-900 text-blue-600 focus:ring-blue-500"
                                                        />
                                                        Select All Unresolved ({unresolvedDisplayedIds.length})
                                                    </label>
                                                )}
                                                {isOperator && selectedAlertIds.length > 0 && (
                                                    <button
                                                        onClick={handleBulkResolveAlerts}
                                                        className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5"
                                                    >
                                                        <CheckSquare className="w-3.5 h-3.5" />
                                                        Resolve Selected ({selectedAlertIds.length})
                                                    </button>
                                                )}
                                            </div>
                                        </div>

                                        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
                                            <div>
                                                <label htmlFor="alert-severity" className="text-xs text-slate-400 block mb-1">Severity</label>
                                                <select id="alert-severity"
                                                    value={alertFilterSeverity}
                                                    onChange={e => setAlertFilterSeverity(e.target.value)}
                                                    className="w-full bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-2 outline-none focus:border-blue-500"
                                                >
                                                    <option value="">All Alert Tiers</option>
                                                    <option value="critical">Critical</option>
                                                    <option value="high">High</option>
                                                    <option value="medium">Medium</option>
                                                </select>
                                            </div>

                                            <div>
                                                <label htmlFor="alert-status" className="text-xs text-slate-400 block mb-1">Status</label>
                                                <select id="alert-status"
                                                    value={alertFilterResolved}
                                                    onChange={e => setAlertFilterResolved(e.target.value)}
                                                    className="w-full bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-2 outline-none focus:border-blue-500"
                                                >
                                                    <option value="">All Statuses</option>
                                                    <option value="false">Unresolved</option>
                                                    <option value="true">Resolved</option>
                                                </select>
                                            </div>

                                            <div>
                                                <label htmlFor="alert-from" className="text-xs text-slate-400 block mb-1">From Date</label>
                                                <input id="alert-from"
                                                    type="date"
                                                    value={alertFilterFrom}
                                                    onChange={e => setAlertFilterFrom(e.target.value)}
                                                    className="w-full bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-2 outline-none focus:border-blue-500"
                                                />
                                            </div>

                                            <div>
                                                <label htmlFor="alert-to" className="text-xs text-slate-400 block mb-1">To Date</label>
                                                <input id="alert-to"
                                                    type="date"
                                                    value={alertFilterTo}
                                                    onChange={e => setAlertFilterTo(e.target.value)}
                                                    className="w-full bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-2 outline-none focus:border-blue-500"
                                                />
                                            </div>

                                            <div>
                                                <label htmlFor="alert-hash" className="text-xs text-slate-400 block mb-1">Transaction hash</label>
                                                <div className="relative">
                                                    <input
                                                        id="alert-hash" type="text"
                                                        value={alertFilterTxHash}
                                                        onChange={e => { setAlertTransactionId(null); setAlertFilterTxHash(e.target.value); }}
                                                        placeholder="0x..."
                                                        className="w-full bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-2 pl-8 outline-none focus:border-blue-500 font-mono"
                                                    />
                                                    <Search className="w-4 h-4 text-slate-500 absolute left-2.5 top-2.5" />
                                                </div>
                                            </div>

                                            <div className="flex items-end gap-2">
                                                <button
                                                    onClick={fetchFilteredAlerts}
                                                    className="flex-1 bg-blue-600 hover:bg-blue-500 text-white font-medium px-4 py-2 rounded-lg text-sm transition-colors flex items-center justify-center gap-1.5"
                                                >
                                                    <Filter className="w-3.5 h-3.5" /> Apply
                                                </button>
                                                <button
                                                    onClick={() => openAlerts()}
                                                    className="bg-slate-700 hover:bg-slate-600 text-slate-300 px-3 py-2 rounded-lg text-sm transition-colors"
                                                    title="Reset filters"
                                                >
                                                    Reset
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                    )}

                                    {!isAuthed ? (
                                        <div className="bg-slate-800 p-8 rounded-2xl border border-slate-700 text-center flex flex-col items-center">
                                            <Lock className="w-8 h-8 mb-2 text-slate-500" />
                                            <p className="text-sm font-medium text-slate-300">Connect wallet to search and audit alert history</p>
                                            <p className="text-xs text-slate-500 mt-1">Sign in to inspect stored detections and their resolution status.</p>
                                            <button
                                                type="button"
                                                onClick={() => document.getElementById('wallet-connect-button')?.click()}
                                                className="mt-3 px-3 py-1.5 action-button rounded-lg text-xs font-medium transition-colors flex items-center gap-1.5 cursor-pointer"
                                            >
                                                <Wallet className="w-3.5 h-3.5" />
                                                Connect wallet
                                            </button>
                                        </div>
                                    ) : alertsLoading ? (
                                        <div className="p-8 text-center text-slate-400">Loading alerts from database...</div>
                                    ) : alertsError ? (
                                        <div className="notice" role="status">Alert history is unavailable.
                                            <button onClick={() => fetchFilteredAlerts()}><RefreshCw />Retry</button>
                                        </div>
                                    ) : (displayedAlerts.length === 0) ? (
                                        <div className="bg-slate-800 border border-slate-700 p-8 rounded-2xl text-center text-slate-400">
                                            {inspectedAlertId == null ? 'No alerts match the selected criteria.' : 'This alert is no longer available.'}
                                        </div>
                                    ) : (
                                        <div className="space-y-3">
                                            {displayedAlerts.map((alert, i) => {
                                                const sev = (alert.severity || 'low').toLowerCase();
                                                const style = SEVERITY_STYLES[sev] || SEVERITY_STYLES.low;
                                                const Icon = style.icon;
                                                const isResolved = !!alert.is_resolved;
                                                const alertId = alert.id ?? alert.alert_id;
                                                const isSelected = alertId ? selectedAlertIds.includes(alertId) : false;

                                                return (
                                                    <div
                                                        key={alertId || alert.tx_hash || i}
                                                        data-inspected={inspectedAlertId === alertId || undefined}
                                                        className={`${style.bg} ${style.border} border p-5 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4 transition-colors`}
                                                    >
                                                        <div className="flex items-start gap-4 min-w-0">
                                                            {inspectedAlertId == null && isOperator && alertId && !isResolved && (
                                                                <input
                                                                    type="checkbox"
                                                                    checked={isSelected}
                                                                    onChange={() => toggleSelectAlert(alertId)}
                                                                    className="mt-2.5 w-4 h-4 rounded border-slate-600 bg-slate-900 text-blue-600 focus:ring-blue-500 cursor-pointer shrink-0"
                                                                />
                                                            )}
                                                            <div className="p-2 rounded-xl bg-slate-900/50 shrink-0 mt-0.5">
                                                                <Icon className={`${style.text} w-5 h-5`} />
                                                            </div>
                                                            <div className="min-w-0">
                                                                <div className="flex flex-wrap items-center gap-2">
                                                                    <h4 className={`font-medium ${style.text} capitalize text-base`}>
                                                                        {style.label} Alert
                                                                    </h4>
                                                                    {isResolved ? (
                                                                        <span className="px-2 py-0.5 rounded text-xs font-medium bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                                                                            Resolved
                                                                        </span>
                                                                    ) : (
                                                                        <span className="px-2 py-0.5 rounded text-xs font-medium bg-amber-500/20 text-amber-400 border border-amber-500/30">
                                                                            Active
                                                                        </span>
                                                                    )}
                                                                </div>

                                                                <AlertReasons alert={alert} />

                                                                <div className="mt-2 text-xs text-slate-500 flex flex-wrap items-center gap-x-4 gap-y-1.5">
                                                                    <span>{formatTimeAgo(alert.timestamp || alert.created_at)}</span>
                                                                    <span>Score: {alert.anomaly_score != null ? Number(alert.anomaly_score).toFixed(1) : '—'}</span>
                                                                    {alert.model_confidence != null && (
                                                                        <span>Confidence: {alert.model_confidence}%</span>
                                                                    )}
                                                                    {alert.value != null && (
                                                                        <span>{formatTxAmount(alert.value, false, alert.asset_symbol)}</span>
                                                                    )}
                                                                    {alert.features_used?.flagged_wallet_match && (
                                                                        <span className="px-1.5 py-0.5 rounded bg-red-500/20 text-red-300 border border-red-500/30 text-xs font-medium">
                                                                            Watchlist Match
                                                                        </span>
                                                                    )}
                                                                </div>
                                                                <div className="alert-identifiers">
                                                                    <span>Tx <CopyValue hash label="transaction hash" value={alert.tx_hash} /></span>
                                                                    {alert.sender && <span>From <CopyValue label="sender address" value={alert.sender} /></span>}
                                                                    {alert.receiver && <span>To <CopyValue label="receiver address" value={alert.receiver} /></span>}
                                                                    {(alert.transaction_id || isDemoModeEnabled) && (
                                                                        <button type="button" className="quiet-link inspect-link" onClick={() => showTransaction(alert)}>
                                                                            View transaction <ChevronRight aria-hidden="true" />
                                                                        </button>
                                                                    )}
                                                                </div>
                                                            </div>
                                                        </div>

                                                        {isOperator && alertId && !isResolved && (
                                                            <div className="md:self-center shrink-0">
                                                                <button
                                                                    onClick={() => handleResolveAlert(alertId)}
                                                                    className="bg-slate-800 hover:bg-slate-700 text-emerald-400 border border-emerald-500/30 text-xs font-medium px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5"
                                                                >
                                                                    <CheckCircle className="w-3.5 h-3.5" /> Resolve
                                                                </button>
                                                            </div>
                                                        )}
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    )}
                                    {isAuthed && dataSource === 'REAL' && inspectedAlertId == null && (
                                        <div className="flex items-center justify-between text-sm text-slate-300">
                                            <span>{alertTotal} alerts - Page {alertPage} of {Math.max(1, Math.ceil(alertTotal / ALERT_PAGE_SIZE))}</span>
                                            <div className="flex gap-2">
                                                <button disabled={alertsLoading || alertPage <= 1} onClick={() => { setSelectedAlertIds([]); setAlertPage(p => p - 1); }} className="px-3 py-2 rounded bg-slate-700 disabled:opacity-40">Previous</button>
                                                <button disabled={alertsLoading || alertPage * ALERT_PAGE_SIZE >= alertTotal} onClick={() => { setSelectedAlertIds([]); setAlertPage(p => p + 1); }} className="px-3 py-2 rounded bg-slate-700 disabled:opacity-40">Next</button>
                                            </div>
                                        </div>
                                    )}
                                </motion.div>
                            )}

                            {/* ANALYTICS TAB (Paginated Bridge routes — 5 per page) */}
                            {activeSection === 'analytics' && (
                                <motion.div
                                    key="analytics"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    className="space-y-6"
                                >
                                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                        <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                            <div className="text-slate-400 text-sm mb-1">Average anomaly score</div>
                                            <div className="text-3xl font-medium text-slate-100">
                                                {dailyStats?.avg_anomaly_score != null ? dailyStats.avg_anomaly_score : '—'}
                                            </div>
                                            <div className="text-xs text-slate-500 mt-2">Aggregated 24h risk mean</div>
                                        </div>

                                        <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                            <div className="text-slate-400 text-sm mb-1">WebSocket delivery</div>
                                            <div className="text-3xl font-medium text-slate-100 font-mono">
                                                {socketTransport === 'websocket' && wsDeliveryLatency != null ? `${wsDeliveryLatency} ms` : '—'}
                                            </div>
                                            <div className="text-xs text-slate-500 mt-2">
                                                Latest server-to-browser estimate
                                            </div>
                                        </div>

                                        <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                            <div className="text-slate-400 text-sm mb-1">Peak throughput today</div>
                                            <div className="text-3xl font-medium text-blue-400 font-mono">
                                                {peakTps == null ? 'Unavailable' : `${peakTps} TPS`}
                                            </div>
                                            <div className="text-xs text-slate-500 mt-2">Transactions per second in the stored feed</div>
                                        </div>
                                    </div>

                                    <InferencePanel samples={inferenceSamples} demo={isDemoModeEnabled} authenticated={isAuthed} />
                                    <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                        <div className="flex justify-between items-center mb-6">
                                            <div>
                                                <h3 className="text-lg font-medium text-slate-100">Daily transactions · Last 7 days</h3>
                                                <p className="text-xs text-slate-400 mt-0.5">Distinct daily network transactions from database</p>
                                            </div>
                                        </div>
                                        <div className="h-64 w-full">
                                            {!isAuthed ? (
                                                <div className="h-full flex flex-col items-center justify-center text-slate-400 text-center p-4">
                                                    <Lock className="w-8 h-8 mb-2 text-slate-500" />
                                                    <p className="text-sm font-medium text-slate-300">Connect wallet to view network traffic telemetry</p>
                                                    <button
                                                        type="button"
                                                        onClick={() => document.getElementById('wallet-connect-button')?.click()}
                                                        className="mt-3 px-3 py-1.5 action-button rounded-lg text-xs font-medium transition-colors flex items-center gap-1.5 cursor-pointer"
                                                    >
                                                        <Wallet className="w-3.5 h-3.5" />
                                                        Connect wallet
                                                    </button>
                                                </div>
                                            ) : !hasTrafficCount ? (
                                                <div className="h-full flex flex-col items-center justify-center text-slate-500 text-center p-4">
                                                    <Activity className="w-8 h-8 mb-2 opacity-30" />
                                                    <p className="text-sm font-medium">No network traffic data available</p>
                                                    <p className="text-xs text-slate-500 mt-1">Traffic telemetry will populate from validated transactions.</p>
                                                </div>
                                            ) : (
                                                <Bar
                                                    data={{
                                                        labels: volumeHistory.map(v => v.date),
                                                        datasets: [
                                                            {
                                                                label: 'Daily Transactions',
                                                                data: volumeHistory.map(v => v.count),
                                                                backgroundColor: chartColors.count,
                                                                borderRadius: 6,
                                                            }
                                                        ]
                                                    }}
                                                    options={{
                                                        responsive: true,
                                                        maintainAspectRatio: false,
                                                        plugins: {
                                                            legend: { display: false },
                                                            tooltip: { ...chartColors.tooltip, mode: 'index', intersect: false }
                                                        },
                                                        scales: {
                                                            x: {
                                                                grid: { display: false, drawBorder: false },
                                                                ticks: { color: chartColors.ticks }
                                                            },
                                                            y: {
                                                                beginAtZero: true,
                                                                grid: { color: chartColors.grid, drawBorder: false },
                                                                ticks: { color: chartColors.ticks, precision: 0 }
                                                            }
                                                        }
                                                    }}
                                                />
                                            )}
                                        </div>
                                    </div>

                                    {/* Bridge Liquidity Distribution Chart (Verified & Settled Only) */}
                                    <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                        <div className="flex justify-between items-center mb-6">
                                            <div>
                                                <h3 className="text-lg font-medium text-slate-100">Settled bridge liquidity</h3>
                                                <p className="text-xs text-slate-400 mt-0.5">Confirmed native QIE liquidity settled across verified bridge & IBC routes</p>
                                            </div>
                                            <span className="text-xs text-slate-400 font-mono">settled-bridge-liquidity</span>
                                        </div>
                                        <div className="h-64 w-full">
                                            {!isAuthed ? (
                                                <div className="h-full flex items-center justify-center text-slate-400 text-sm">
                                                    Connect wallet to inspect bridge liquidity distribution.
                                                </div>
                                            ) : !hasSettledRouteLiquidity ? (
                                                <div className="h-full flex flex-col items-center justify-center text-slate-500 text-sm text-center">
                                                    <BarChart3 className="w-8 h-8 mb-2 opacity-30" />
                                                    <span>No settled verified bridge liquidity recorded yet</span>
                                                    <span className="text-xs text-slate-500 mt-1">Ordinary payments, pending transfers, and failed transfers are excluded from bridge liquidity.</span>
                                                </div>
                                            ) : (
                                                <Bar
                                                    data={{
                                                        labels: verifiedBridgeRoutes.slice(0, 8).map(r => r.chain || 'Unknown'),
                                                        datasets: [
                                                            {
                                                                label: 'Settled Bridge Liquidity (QIE)',
                                                                data: verifiedBridgeRoutes.slice(0, 8).map(r => Number(r.settled_volume || 0)),
                                                                backgroundColor: chartColors.liquidity,
                                                                borderRadius: 6,
                                                            },
                                                        ],
                                                    }}
                                                    options={{
                                                        responsive: true,
                                                        maintainAspectRatio: false,
                                                        plugins: {
                                                            legend: { display: false },
                                                            tooltip: { ...chartColors.tooltip, mode: 'index', intersect: false },
                                                        },
                                                        scales: {
                                                            x: {
                                                                grid: { display: false, drawBorder: false },
                                                                ticks: { color: chartColors.ticks },
                                                            },
                                                            y: {
                                                                beginAtZero: true,
                                                                grid: { color: chartColors.grid, drawBorder: false },
                                                                ticks: { color: chartColors.ticks },
                                                            },
                                                        },
                                                    }}
                                                />
                                            )}
                                        </div>
                                    </div>

                                    {/* Bridge routes (Paginated 5 per page) */}
                                    <div className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden">
                                        <div className="p-6 border-b border-slate-700/60 flex justify-between items-center">
                                            <div>
                                                <h3 className="text-lg font-medium text-slate-100">Bridge routes</h3>
                                                <p className="text-xs text-slate-400 mt-0.5">
                                                    Showing {displayedBridgeRoutes.length} of {bridgeRoutes.length} routes (Page {bridgePage} of {totalBridgePages})
                                                </p>
                                            </div>
                                            <span className="text-xs text-slate-400 font-mono">Bridge & Contract Telemetry</span>
                                        </div>
                                        {!isAuthed ? (
                                            <div className="p-6 text-center text-slate-400 text-sm">
                                                Connect wallet to view active bridge routes and liquidity volume.
                                            </div>
                                        ) : bridgeRoutes.length === 0 ? (
                                            <div className="p-6 text-center text-slate-500 text-sm">
                                                No bridge routes recorded yet. Routes will populate as cross-chain transactions are ingested.
                                            </div>
                                        ) : (
                                            <>
                                                <div className="p-6 space-y-4">
                                                    {displayedBridgeRoutes.map((route, i) => (
                                                        <div key={route.chain || i} className="flex flex-wrap gap-2 items-center justify-between border-b border-slate-700/50 pb-3 last:border-b-0 last:pb-0">
                                                            <div className="flex items-center gap-3">
                                                                <div className="w-2 h-2 rounded-sm bg-slate-400"></div>
                                                                <div>
                                                                    <div className="flex items-center gap-2">
                                                                        <span className="text-slate-200 font-medium">{route.chain}</span>
                                                                        <span className={`px-1.5 py-0.5 rounded text-xs font-medium ${route.is_verified_bridge ? 'bg-blue-500/15 text-blue-300 border border-blue-500/30' : 'bg-slate-700/70 text-slate-400 border border-slate-600/60'}`}>
                                                                            {route.is_verified_bridge ? 'Verified Bridge' : 'Chain Activity'}
                                                                        </span>
                                                                    </div>
                                                                    <div className="text-xs text-slate-500">
                                                                        {route.transactions ?? 0} txs •{' '}
                                                                        {route.is_verified_bridge
                                                                            ? `${Number(route.settled_volume || 0).toLocaleString()} QIE settled (${Number(route.volume || 0).toLocaleString()} QIE observed)`
                                                                            : `${Number(route.volume || 0).toLocaleString()} QIE observed`}
                                                                        {(route.asset_volumes || []).filter(asset => asset.address || asset.symbol !== 'QIE').map(asset => ` • ${Number(asset.volume).toLocaleString()} ${asset.symbol || 'unknown asset'}`).join('')}
                                                                        {route.flagged > 0 ? ` • ${route.flagged} flagged` : ''}
                                                                    </div>
                                                                    {route.contract_addresses?.map(address => (
                                                                        <div key={address} className="text-xs text-slate-400">
                                                                            Contract <CopyValue label="bridge contract address" value={address} />
                                                                        </div>
                                                                    ))}
                                                                </div>
                                                            </div>
                                                            <div className="text-right">
                                                                <span className={`px-2 py-1 rounded border text-xs font-mono ${route.status === 'active'
                                                                    ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                                                                    : 'bg-slate-900 border-slate-700 text-slate-400'
                                                                    }`}>
                                                                    {route.status === 'active' ? 'Route Active' : route.status}
                                                                </span>
                                                            </div>
                                                        </div>
                                                    ))}
                                                </div>
                                                <PaginationControls
                                                    currentPage={bridgePage}
                                                    totalPages={totalBridgePages}
                                                    onPageChange={setBridgePage}
                                                />
                                            </>
                                        )}
                                    </div>
                                </motion.div>
                            )}

                            {/* PROFILE TAB */}
                            {activeSection === 'profile' && (
                                <motion.div
                                    key="profile"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    className="max-w-3xl mx-auto"
                                >
                                    <div className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden">
                                        <div className="p-6">
                                            <h2 className="text-xl text-slate-100">Session details</h2>
                                            <div className="mt-6 border-t border-slate-700 pt-6 space-y-3">
                                                <div className="flex justify-between text-sm">
                                                    <span className="text-slate-400">Connected Wallet</span>
                                                    <span className="font-mono text-slate-200">
                                                {walletAddress ? <CopyValue value={walletAddress} label="wallet address" /> : 'Not connected'}
                                                    </span>
                                                </div>
                                                <div className="flex justify-between text-sm">
                                                    <span className="text-slate-400">Authentication</span>
                                                    <span className="text-emerald-400 font-medium">
                                                        {dataSource === 'MOCK' ? 'Demo session' : isAuthenticated() ? 'Authenticated' : 'Signed out'}
                                                    </span>
                                                </div>
                                                <div className="flex justify-between text-sm">
                                                    <span className="text-slate-400">Operator permissions</span>
                                                    <span className={isOperator ? 'text-emerald-400 font-medium' : 'text-amber-400 font-medium'}>
                                                        {isOperator ? 'Alert Resolution Enabled' : 'Read-Only'}
                                                    </span>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </motion.div>
                            )}

                        </AnimatePresence>
                </div>

                {isAuthed && drawerSelection && (
                    <TransactionDrawer selection={drawerSelection} demo={isDemoModeEnabled} parseDate={parseUtcDate}
                        onClose={() => setDrawerSelection(null)} onInspect={transaction => openAlerts({ transaction })} />
                )}
                {/* Live Alert Toast Notifications */}
                {toastAlerts.length > 0 && (
                    <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm w-full px-4 sm:px-0 pointer-events-none">
                        {toastAlerts.map((toast) => {
                            const sev = (toast.severity || 'high').toLowerCase();
                            const style = SEVERITY_STYLES[sev] || SEVERITY_STYLES.high;
                            const Icon = style.icon;
                            const alertId = toast.id ?? toast.alert_id;
                            return (
                                <div
                                    key={toast._toastKey}
                                    className={`pointer-events-auto ${style.bg} ${style.border} bg-slate-900/95 backdrop-blur-md border rounded-xl p-3.5 flex items-start gap-3`}
                                >
                                    <Icon className={`${style.text} w-4 h-4 mt-0.5 shrink-0`} />
                                    <div className="min-w-0 flex-1">
                                        <div className="flex items-center justify-between gap-2">
                                            <span className={`text-xs font-medium ${style.text}`}>{style.label} Alert</span>
                                            <button
                                                type="button"
                                                onClick={() => setToastAlerts(prev => prev.filter(t => t._toastKey !== toast._toastKey))}
                                                className="text-slate-400 hover:text-slate-100"
                                                aria-label="Dismiss notification"
                                            >
                                                <X className="w-3.5 h-3.5" />
                                            </button>
                                        </div>
                                        <AlertReasons alert={toast} compact />
                                        <div className="mt-2 flex items-center gap-2">
                                            <button
                                                type="button"
                                                onClick={() => {
                                                    openAlerts({ alert: toast });
                                                    setToastAlerts(prev => prev.filter(t => t._toastKey !== toast._toastKey));
                                                }}
                                                className="text-[11px] text-blue-400 hover:text-blue-300 font-medium"
                                            >
                                                Inspect
                                            </button>
                                            {isOperator && alertId && !toast.is_resolved && (
                                                <button
                                                    type="button"
                                                    onClick={() => handleResolveAlert(alertId)}
                                                    className="text-[11px] text-emerald-400 hover:text-emerald-300 font-medium"
                                                >
                                                    Resolve
                                                </button>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                )}
            </main>
        </div>
    );
}

function PaginationControls({ currentPage, totalPages, onPageChange }) {
    if (totalPages <= 1) return null;

    const pages = [];
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, startPage + 4);
    for (let p = startPage; p <= endPage; p++) {
        pages.push(p);
    }

    return (
        <div className="px-6 py-4 bg-slate-900/40 border-t border-slate-700 flex items-center justify-between">
            <span className="text-xs text-slate-400">
                Page <span className="font-medium text-slate-100">{currentPage}</span> of <span className="font-medium text-slate-100">{totalPages}</span>
            </span>
            <div className="flex items-center gap-1.5">
                <button
                    onClick={() => onPageChange(Math.max(1, currentPage - 1))}
                    disabled={currentPage <= 1}
                    className="p-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700 disabled:opacity-40 disabled:pointer-events-none transition-colors"
                    title="Previous Page"
                >
                    <ChevronLeft className="w-4 h-4" />
                </button>
                {pages.map(p => (
                    <button
                        key={p}
                        onClick={() => onPageChange(p)}
                        className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${p === currentPage
                            ? 'bg-blue-600 text-white'
                            : 'bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700'
                            }`}
                    >
                        {p}
                    </button>
                ))}
                <button
                    onClick={() => onPageChange(Math.min(totalPages, currentPage + 1))}
                    disabled={currentPage >= totalPages}
                    className="p-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700 disabled:opacity-40 disabled:pointer-events-none transition-colors"
                    title="Next Page"
                >
                    <ChevronRight className="w-4 h-4" />
                </button>
            </div>
        </div>
    );
}

