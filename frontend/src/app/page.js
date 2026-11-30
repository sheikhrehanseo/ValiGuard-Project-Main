"use client";

import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import {
    Shield,
    Activity,
    AlertTriangle,
    CheckCircle,
    BarChart3,
    Globe,
    Bell,
    User,
    Menu,
    ChevronRight,
    ChevronLeft,
    TrendingUp,
    Boxes,
    Newspaper,
    Filter,
    Search,
    RefreshCw,
    X,
    Lock,
    Wallet,
    CheckSquare
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

import WalletConnect from '../components/WalletConnect';
import { authedFetch, isAuthenticated, getToken } from '../lib/api';
import { io } from 'socket.io-client';
import { Line, Bar } from 'react-chartjs-2';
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

// 4-tier transaction styling with green Normal cue, red/orange/amber threat cues, and honest Unscored state
const SEVERITY_STYLES = {
    critical: { bg: 'bg-red-500/10', border: 'border-red-500/50', text: 'text-red-400', icon: AlertTriangle, label: 'Critical' },
    high: { bg: 'bg-orange-500/10', border: 'border-orange-500/50', text: 'text-orange-400', icon: AlertTriangle, label: 'High' },
    medium: { bg: 'bg-yellow-500/10', border: 'border-yellow-500/50', text: 'text-yellow-400', icon: Activity, label: 'Medium' },
    low: { bg: 'bg-emerald-500/10', border: 'border-emerald-500/50', text: 'text-emerald-400', icon: CheckCircle, label: 'Normal' },
    unscored: { bg: 'bg-slate-700/60', border: 'border-slate-600', text: 'text-slate-300', icon: Activity, label: 'Unscored' },
};

const TX_PAGE_SIZE = 15;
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

function formatTimeAgo(timestamp) {
    const parsed = parseUtcDate(timestamp);
    if (!parsed) return '—';

    const seconds = Math.max(0, Math.floor((Date.now() - parsed.getTime()) / 1000));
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
    const isDemoModeEnabled = process.env.NEXT_PUBLIC_DEMO_MODE === 'true';

    const [mounted, setMounted] = useState(false);
    const [activeSection, setActiveSection] = useState('dashboard');
    const [sidebarOpen, setSidebarOpen] = useState(true);
    const [selectedNews, setSelectedNews] = useState(null);

    const [dataSource, setDataSource] = useState(isDemoModeEnabled ? 'MOCK' : 'REAL');
    const [walletAddress, setWalletAddress] = useState(null);
    const [isOperator, setIsOperator] = useState(true);
    const [backendStatus, setBackendStatus] = useState('unknown');
    const [modelLoaded, setModelLoaded] = useState(true);
    const [socketConnected, setSocketConnected] = useState(false);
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
    const [transactions, setTransactions] = useState([]);
    const [txPage, setTxPage] = useState(1);
    const [txTotal, setTxTotal] = useState(0);

    // Pagination for Bridge Routes & Validators
    const [bridgePage, setBridgePage] = useState(1);
    const [validatorPage, setValidatorPage] = useState(1);

    const [pipelineLatency, setPipelineLatency] = useState(null);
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
        setWalletAddress(address);
        if (!address) {
            setSocketConnected(false);
            setIsOperator(dataSource === 'MOCK');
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
        const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000';
        try {
            const statusRes = await fetch(`${API_BASE}/api/v1/qie/node/status`);
            if (statusRes.ok) {
                const statusData = await statusRes.json();
                setBackendStatus('online');
                if (statusData.success && statusData.data) {
                    if (typeof statusData.data.model_loaded === 'boolean') {
                        setModelLoaded(statusData.data.model_loaded);
                    }
                    if (statusData.data.node) {
                        const healthy = statusData.data.node.healthy;
                        setNodeStatus(prev => ({
                            ...prev,
                            online: typeof statusData.data.node.online === 'boolean'
                                ? statusData.data.node.online
                                : prev.online,
                            height: statusData.data.node.height ?? prev.height,
                            synced: typeof healthy === 'boolean' ? healthy : null
                        }));
                    }
                }
            } else {
                const healthRes = await fetch(`${API_BASE}/health`).catch(() => null);
                setBackendStatus(healthRes && healthRes.ok ? 'online' : 'offline');
            }
        } catch (error) {
            const healthRes = await fetch(`${API_BASE}/health`).catch(() => null);
            setBackendStatus(healthRes && healthRes.ok ? 'online' : 'offline');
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
                    setTxTotal(histData.data.total ?? histData.data.transactions.length);
                    const mappedTxs = histData.data.transactions.map(tx => {
                        const txHash = tx.tx_hash || tx.transaction_hash || '';
                        const value = tx.value ?? tx.amount;
                        const unscored = Boolean(tx.model_unavailable || tx.anomaly_score == null);
                        return {
                            hash: txHash ? `${txHash.substring(0, 10)}...` : '—',
                            full_hash: txHash,
                            type: deriveOnChainTxType(tx),
                            timestamp: tx.timestamp || tx.created_at,
                            from: tx.sender ? `${tx.sender.substring(0, 10)}...${tx.sender.slice(-4)}` : '—',
                            amt: formatTxAmount(value, tx.raw_entry, tx.asset_symbol),
                            severity: unscored ? null : tx.severity,
                            model_unavailable: unscored,
                            raw_entry: tx.raw_entry,
                            status: tx.status || 'confirmed'
                        };
                    });
                    setTransactions(mappedTxs);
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
                if (Array.isArray(payload.traffic_history) && payload.traffic_history.length > 0) {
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

        setBackendStatus('online');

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
                            activeBridges: valData.data.active_bridges ?? prev.activeBridges ?? valData.data.active_validators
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
            if (alertFilterSeverity) params.set('severity', alertFilterSeverity);
            if (alertFilterResolved) params.set('resolved', alertFilterResolved);
            if (alertFilterTxHash.trim()) params.set('tx_hash', alertFilterTxHash.trim());
            if (alertFilterFrom) params.set('from', alertFilterFrom);
            if (alertFilterTo) params.set('to', alertFilterTo);
            params.set('limit', String(ALERT_PAGE_SIZE));
            params.set('offset', String((alertPage - 1) * ALERT_PAGE_SIZE));

            const res = await authedFetch(`/api/v1/alerts?${params.toString()}`);
            if (res.ok) {
                const data = await res.json();
                const items = data.data?.alerts ?? data.data?.items;
                if (data.success && Array.isArray(items) && requestId === alertRequest.current) {
                    setAlertHistory(items);
                    setAlertTotal(data.data.total);
                    const lastPage = Math.max(1, Math.ceil(data.data.total / ALERT_PAGE_SIZE));
                    if (alertPage > lastPage) setAlertPage(lastPage);
                }
            }
        } catch (error) {
            console.warn("Failed to query alerts:", error);
        } finally {
            if (requestId === alertRequest.current) setAlertsLoading(false);
        }
    }, [dataSource, walletAddress, alertPage, alertFilterSeverity, alertFilterResolved, alertFilterTxHash, alertFilterFrom, alertFilterTo]);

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
            const demoAlerts = [
                {
                    id: 901,
                    alert_id: 901,
                    tx_hash: '0x9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4c',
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
                    tx_hash: '0x8b4c2e1f9a0b1c2d3e4f5a6b7c8d9e0f',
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
                    tx_hash: '0x4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a',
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
            setTransactions(prev => prev.length > 0 ? prev : [
                {
                    hash: '0x3a9f1b2c...',
                    full_hash: '0x3a9f1b2c7e8d9a0b1c2d3e4f5a6b7c8d',
                    type: 'Native Transfer',
                    timestamp: new Date().toISOString(),
                    from: 'qie1a48c9...',
                    amt: '125.50 QIE',
                    severity: 'low',
                    model_unavailable: false,
                    status: 'confirmed'
                },
                {
                    hash: '0x8b4c2e1f...',
                    full_hash: '0x8b4c2e1f9a0b1c2d3e4f5a6b7c8d9e0f',
                    type: 'Cross-Chain Bridge',
                    timestamp: new Date(Date.now() - 4000).toISOString(),
                    from: 'qie17ef02...',
                    amt: '1,420.00 QIE',
                    severity: 'high',
                    model_unavailable: false,
                    status: 'pending'
                },
                {
                    hash: '0x1c2d3e4f...',
                    full_hash: '0x1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f',
                    type: 'Oracle Update',
                    timestamp: new Date(Date.now() - 9000).toISOString(),
                    from: 'qie1bc814...',
                    amt: '0 QIE',
                    severity: 'low',
                    model_unavailable: false,
                    status: 'confirmed'
                }
            ]);
            setTxTotal(3);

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
                const randomHex = Math.random().toString(16).substring(2, 10);
                const mockStatus = Math.random() < 0.25 ? 'pending' : 'confirmed';
                const isSettledBridge = chosenType === 'Cross-Chain Bridge' && mockStatus === 'confirmed';

                const newTx = {
                    hash: `0x${randomHex}...`,
                    full_hash: `0x${randomHex}${Math.random().toString(16).substring(2, 24)}`,
                    type: chosenType,
                    timestamp: new Date().toISOString(),
                    from: `qie1${Math.random().toString(36).substring(2, 7)}...`,
                    amt: amtNum === 0 ? '0 QIE' : `${amtNum.toFixed(2)} QIE`,
                    severity: mockSev,
                    model_unavailable: false,
                    status: mockStatus
                };
                setTransactions(prev => {
                    const updated = [newTx, ...prev.slice(0, 59)];
                    setTxTotal(updated.length);
                    return updated;
                });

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
                    const reason = mockSev === 'critical'
                        ? 'Volume spike detected vs baseline'
                        : 'Unusual frequency pattern (3.8x baseline)';
                    const newAlert = {
                        id: Date.now(),
                        alert_id: Date.now(),
                        tx_hash: newTx.full_hash,
                        severity: mockSev,
                        anomaly_score: mockSev === 'critical' ? +(88 + Math.random() * 10).toFixed(1) : +(70 + Math.random() * 15).toFixed(1),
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

                setPipelineLatency(40 + Math.floor(Math.random() * 6));
                setWsDeliveryLatency(8 + Math.floor(Math.random() * 12));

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
                fetchFilteredAlerts();
            }

            interval = setInterval(() => {
                fetchPublicNodeStatus();
                if (walletAddress || isAuthenticated()) {
                    fetchProtectedRealData();
                }
            }, 5000);
        }

        return () => clearInterval(interval);
    }, [dataSource, isDemoModeEnabled, walletAddress, fetchPublicNodeStatus, fetchProtectedRealData, fetchFilteredAlerts]);

    // When alert filters change and user is on alerts tab, re-fetch
    useEffect(() => {
        if (activeSection === 'alerts' && (walletAddress || isAuthenticated())) {
            fetchFilteredAlerts();
        }
    }, [activeSection, walletAddress, fetchFilteredAlerts]);

    // When switching to Transactions tab in REAL mode, refresh current page immediately
    useEffect(() => {
        if (dataSource === 'REAL' && activeSection === 'transactions' && (walletAddress || isAuthenticated())) {
            fetchTransactionPage(txPage);
        }
    }, [activeSection, dataSource, walletAddress, txPage, fetchTransactionPage]);

    // WebSocket live feed
    useEffect(() => {
        if (dataSource !== 'REAL' || !(walletAddress || isAuthenticated())) return;

        const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000';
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
        const socket = io(API_BASE, {
            transports: ['websocket', 'polling'],
            auth: callback => callback({ token: getToken() }),
        });
        const recoverSocketAuth = async () => {
            if (disposed || !getToken()) return;
            const response = await authedFetch('/api/v1/auth/me').catch(() => null);
            if (!disposed && response?.ok) socket.connect();
        };
        socket.on('connect_error', error => {
            setSocketConnected(false);
            if (error.message === 'Connection rejected by server') recoverSocketAuth();
        });
        socket.on('disconnect', reason => {
            setSocketConnected(false);
            if (reason === 'io server disconnect') recoverSocketAuth();
        });

        socket.on('connect', () => {
            setBackendStatus('online');
            setSocketConnected(true);
            refreshTxPageRef.current?.();
        });

        socket.on('new_transaction', (tx) => {
            scheduleAlertRefresh();
            scheduleStatsRefresh();
            if (tx.emitted_at_ms != null) {
                const deliveryMs = Math.max(0, Date.now() - Number(tx.emitted_at_ms));
                setWsDeliveryLatency(deliveryMs);
            }
            const unscored = Boolean(tx.model_unavailable || tx.anomaly_score == null);
            const incomingRow = {
                hash: tx.tx_hash ? `${tx.tx_hash.substring(0, 10)}...` : '—',
                full_hash: tx.tx_hash,
                type: deriveOnChainTxType(tx),
                timestamp: tx.timestamp || tx.created_at,
                from: tx.sender ? `${tx.sender.substring(0, 10)}...${tx.sender.slice(-4)}` : '—',
                amt: formatTxAmount(tx.value, tx.raw_entry, tx.asset_symbol),
                severity: unscored ? null : tx.severity,
                model_unavailable: unscored,
                raw_entry: tx.raw_entry,
                status: tx.status || 'confirmed',
            };

            if (!tx.is_update) setTxTotal(prev => prev + 1);
            setTransactions(prev => {
                if (txPageRef.current !== 1) return prev;
                const filtered = prev.filter(item => item.full_hash !== incomingRow.full_hash);
                return [incomingRow, ...filtered].slice(0, TX_PAGE_SIZE);
            });

            if (tx.inference_latency_ms != null) {
                setPipelineLatency(tx.inference_latency_ms);
            }
        });

        socket.on('new_anomaly', (anomaly) => {
            scheduleAlertRefresh();
            scheduleStatsRefresh();
            setTransactions(prev => prev.map(tx => (
                tx.full_hash === anomaly.tx_hash
                    ? { ...tx, severity: anomaly.severity, model_unavailable: false }
                    : tx
            )));
        });

        socket.on('new_alert', (alert) => {
            if (alert.emitted_at_ms != null) {
                const deliveryMs = Math.max(0, Date.now() - Number(alert.emitted_at_ms));
                setWsDeliveryLatency(deliveryMs);
            }
            const incoming = {
                ...alert,
                id: alert.id ?? alert.alert_id,
                alert_id: alert.alert_id ?? alert.id,
                initial_reason: alert.initial_reason || alert.reason || alert.message,
                timestamp: alert.timestamp || alert.created_at,
            };
            setLiveAlerts(prev => [incoming, ...prev.filter(item => item.alert_id !== incoming.alert_id)].slice(0, 20));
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
            setLiveAlerts(prev => prev.filter(alert => (
                alert.id !== resolved.alert_id && alert.alert_id !== resolved.alert_id && alert.tx_hash !== resolved.tx_hash
            )));
            setToastAlerts(prev => prev.filter(alert => (
                alert.id !== resolved.alert_id && alert.alert_id !== resolved.alert_id && alert.tx_hash !== resolved.tx_hash
            )));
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
            setSocketConnected(false);
            clearTimeout(refreshTimer);
            clearTimeout(statsRefreshTimer);
            socket.disconnect();
        };
    }, [dataSource, walletAddress]);

    const isAuthed = mounted && (dataSource === 'MOCK' || (typeof window !== 'undefined' && (!!walletAddress || isAuthenticated())));

    const severityCounts = dailyStats?.severity_counts || { low: 0, medium: 0, high: 0, critical: 0 };
    const totalSeverityDetections = (severityCounts.low || 0) + (severityCounts.medium || 0) + (severityCounts.high || 0) + (severityCounts.critical || 0);

    const severityPercentages = totalSeverityDetections > 0 ? {
        low: Math.round(((severityCounts.low || 0) / totalSeverityDetections) * 100),
        medium: Math.round(((severityCounts.medium || 0) / totalSeverityDetections) * 100),
        high: Math.round(((severityCounts.high || 0) / totalSeverityDetections) * 100),
        critical: Math.round(((severityCounts.critical || 0) / totalSeverityDetections) * 100),
    } : { low: 0, medium: 0, high: 0, critical: 0 };

    const hasTrafficCount = volumeHistory.some(v => (v.count || 0) > 0);
    const hasNetworkQie = volumeHistory.some(v => Number(v.volume || 0) > 0);
    const hasBridgeLiquidity = volumeHistory.some(v => Number(v.bridgeVolume || 0) > 0);
    const activeSeriesHasData = trafficMetric === 'bridge'
        ? hasBridgeLiquidity
        : trafficMetric === 'network'
            ? hasNetworkQie
            : hasTrafficCount;

    const verifiedBridgeRoutes = useMemo(
        () => bridgeRoutes.filter(r => r.is_verified_bridge),
        [bridgeRoutes]
    );
    const hasSettledRouteLiquidity = verifiedBridgeRoutes.some(r => Number(r.settled_volume || 0) > 0);

    const nodeSyncMeta = nodeStatus.synced === true
        ? { label: 'Synced', dot: 'bg-green-400 animate-pulse', text: 'text-green-400' }
        : nodeStatus.synced === false
            ? { label: 'Syncing...', dot: 'bg-yellow-400 animate-pulse', text: 'text-yellow-400' }
            : nodeStatus.online === false
                ? { label: 'Offline', dot: 'bg-red-400', text: 'text-red-400' }
                : { label: 'Sync Unknown', dot: 'bg-slate-400', text: 'text-slate-400' };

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
    }, [dataSource, alertHistory, liveAlerts, alertFilterSeverity, alertFilterResolved, alertFilterTxHash, alertFilterFrom, alertFilterTo]);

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

    return (
        <div className="flex h-screen bg-slate-900 text-slate-100 font-sans overflow-hidden">

            {/* Sidebar */}
            <motion.aside
                initial={false}
                animate={{ x: sidebarOpen ? 0 : -300 }}
                className="fixed md:relative z-40 w-64 h-full bg-slate-800 border-r border-slate-700 flex flex-col transition-transform duration-300 md:!transform-none"
            >
                <div className="p-6 border-b border-slate-700 flex items-center gap-3">
                    <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/20">
                        <Shield className="text-white w-6 h-6" />
                    </div>
                    <h1 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">ValiGuard</h1>
                </div>

                {/* Node Status Widget */}
                <div className="mx-4 mt-6 p-4 bg-slate-700/50 rounded-xl border border-slate-600/50 backdrop-blur-sm">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">QIE Node</span>
                        <div className={`w-2 h-2 rounded-full ${nodeSyncMeta.dot}`}></div>
                    </div>
                    <div className="space-y-1">
                        <div className="flex justify-between text-xs">
                            <span className="text-slate-500">Height</span>
                            <span className="text-green-400 font-mono">
                                {nodeStatus.height == null ? '—' : `#${nodeStatus.height.toLocaleString()}`}
                            </span>
                        </div>
                        <div className="flex justify-between text-xs">
                            <span className="text-slate-500">Status</span>
                            <span className={nodeSyncMeta.text}>
                                {nodeSyncMeta.label}
                            </span>
                        </div>
                    </div>
                </div>

                {/* Navigation */}
                <nav className="flex-1 p-4 space-y-2 mt-4">
                    {[
                        { id: 'dashboard', label: 'Dashboard', icon: Activity },
                        { id: 'transactions', label: 'Transactions', icon: Globe },
                        { id: 'analytics', label: 'Analytics', icon: BarChart3 },
                        { id: 'validators', label: 'Validators', icon: CheckCircle },
                        { id: 'news', label: 'QIE News', icon: Newspaper },
                        { id: 'alerts', label: 'Alerts', icon: Bell },
                    ].map((item) => (
                        <button
                            key={item.id}
                            onClick={() => {
                                setActiveSection(item.id);
                                if (typeof window !== 'undefined' && window.innerWidth < 768) {
                                    setSidebarOpen(false);
                                }
                            }}
                            className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all duration-200 ${activeSection === item.id
                                ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20'
                                : 'text-slate-400 hover:bg-slate-700/50 hover:text-white'
                                }`}
                        >
                            <item.icon className="w-5 h-5" />
                            {item.label}
                            {activeSection === item.id && <ChevronRight className="w-4 h-4 ml-auto opacity-50" />}
                        </button>
                    ))}
                </nav>

                {/* User / Contact Section */}
                <div className="p-4 border-t border-slate-700 space-y-2">
                    <button
                        onClick={() => setActiveSection('profile')}
                        className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all duration-200 ${activeSection === 'profile' ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-white'
                            }`}
                    >
                        <User className="w-5 h-5" />
                        UserProfile
                    </button>

                    <a href="/contact" className="w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-slate-400 hover:text-white transition-all">
                        <div className="w-5 h-5 flex items-center justify-center">📧</div>
                        Contact Us
                    </a>
                </div>
            </motion.aside>

            {/* Main Content */}
            <main className="flex-1 flex flex-col overflow-hidden relative">
                {/* Top Header */}
                <header className="h-16 bg-slate-800/80 backdrop-blur-md border-b border-slate-700 flex items-center justify-between px-6 z-10 sticky top-0">
                    <button onClick={() => setSidebarOpen(!sidebarOpen)} className="md:hidden text-slate-400 hover:text-white">
                        <Menu />
                    </button>

                    <div className="flex items-center gap-4 ml-auto">
                        {/* Mode Status Ticker */}
                        <div className={`flex items-center gap-2 bg-slate-900/80 border px-3 py-1.5 rounded-lg text-xs font-semibold mr-2 ${dataSource === 'MOCK'
                            ? 'border-blue-500/30 text-blue-400'
                            : 'border-emerald-500/30 text-emerald-400'
                            }`}>
                            <span className={`w-2 h-2 rounded-full animate-pulse ${dataSource === 'MOCK' ? 'bg-blue-400' : 'bg-emerald-400'
                                }`}></span>
                            {dataSource === 'MOCK' ? 'MOCK MODE' : 'REAL MODE'}
                        </div>

                        {/* Wallet Connect Button */}
                        <WalletConnect onConnect={handleWalletConnect} />

                        <button onClick={() => setActiveSection('alerts')} className="relative text-slate-400 hover:text-white transition">
                            <Bell className="w-5 h-5" />
                            {liveAlerts.length > 0 && (
                                <span className="absolute -top-1 -right-1 w-2 h-2 bg-red-500 rounded-full animate-ping" />
                            )}
                        </button>
                    </div>
                </header>

                {/* Scrollable Content */}
                <div className="flex-1 overflow-y-auto p-6 md:p-8 scroll-smooth">
                    <div className="max-w-7xl mx-auto space-y-6">

                        {/* Offline Alert Banner */}
                        {backendStatus === 'offline' && (
                            <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-xl flex items-center justify-between text-sm">
                                <div className="flex items-center gap-2">
                                    <AlertTriangle className="w-4 h-4 shrink-0" />
                                    <span>Backend unreachable — Unable to communicate with ValiGuard API. Verify the backend service is running.</span>
                                </div>
                                <button
                                    onClick={fetchPublicNodeStatus}
                                    className="text-xs bg-red-500/20 hover:bg-red-500/30 px-3 py-1 rounded text-red-300 transition-colors flex items-center gap-1"
                                >
                                    <RefreshCw className="w-3 h-3" /> Retry
                                </button>
                            </div>
                        )}

                        {/* ML Model Unavailable Warning Banner */}
                        {backendStatus === 'online' && !modelLoaded && dataSource === 'REAL' && (
                            <div className="bg-amber-500/10 border border-amber-500/30 text-amber-300 px-4 py-3 rounded-xl flex items-center gap-2 text-sm">
                                <AlertTriangle className="w-4 h-4 shrink-0" />
                                <span>ML anomaly model is unavailable — incoming transactions are persisted as Unscored until a trained model is loaded.</span>
                            </div>
                        )}

                        {/* Header Section */}
                        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
                            <div>
                                <h2 className="text-3xl font-bold text-white capitalize">{activeSection.replace('-', ' ')}</h2>
                                <p className="text-slate-400 mt-1">Real-time validator monitoring and anomaly intelligence</p>
                            </div>
                            <div className="text-right hidden md:block">
                                <div className="text-sm text-slate-500">Pipeline status</div>
                                <div className={`font-mono text-sm flex items-center gap-1.5 justify-end ${dataSource === 'MOCK'
                                    ? 'text-blue-400'
                                    : backendStatus === 'offline'
                                        ? 'text-red-400'
                                        : socketConnected
                                            ? 'text-emerald-400'
                                            : 'text-amber-400'
                                    }`}>
                                    <span className={`w-1.5 h-1.5 rounded-full ${dataSource === 'MOCK'
                                        ? 'bg-blue-400'
                                        : backendStatus === 'offline'
                                            ? 'bg-red-400'
                                            : socketConnected
                                                ? 'bg-emerald-400 animate-pulse'
                                                : 'bg-amber-400'
                                        }`}></span>
                                    {dataSource === 'MOCK'
                                        ? 'Demo feed active'
                                        : backendStatus === 'offline'
                                            ? 'Backend offline'
                                            : socketConnected
                                                ? 'Live WebSocket active'
                                                : backendStatus === 'online'
                                                    ? 'API online (Polling)'
                                                    : 'Connecting...'}
                                </div>
                            </div>
                        </div>

                        {/* Dynamic Section Rendering */}
                        <AnimatePresence mode="wait">

                            {/* DASHBOARD TAB */}
                            {activeSection === 'dashboard' && (
                                <motion.div
                                    key="dashboard"
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    exit={{ opacity: 0, y: -20 }}
                                    transition={{ duration: 0.3 }}
                                    className="space-y-6"
                                >
                                    {/* Metrics Grid */}
                                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                                        <MetricCard label="Active Bridges" value={stats.activeBridges ?? '—'} icon={Boxes} color="blue" />
                                        <MetricCard label="Open Anomalies (24h)" description="Unresolved Medium, High and Critical alerts from the last 24 hours" value={stats.anomalies24h ?? '—'} icon={AlertTriangle} color="red" />
                                        <MetricCard label="Low-risk Scored (Today)" description="Share of scored transactions below Medium risk today (UTC)" value={stats.validationRate == null ? '—' : `${stats.validationRate}%`} icon={CheckCircle} color="green" />
                                        <MetricCard label="Model Accuracy" value={stats.modelAccuracy == null ? '—' : `${stats.modelAccuracy}%`} icon={TrendingUp} color="purple" />
                                    </div>

                                    {/* Charts Area */}
                                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                                        <div className="lg:col-span-2 bg-slate-800 rounded-2xl border border-slate-700 p-6 shadow-xl">
                                            <div className="flex flex-wrap justify-between items-center gap-2 mb-4">
                                                <div>
                                                    <h3 className="text-lg font-semibold text-white">
                                                        {trafficMetric === 'bridge'
                                                            ? 'Settled Bridge Liquidity (Last 7 Days)'
                                                            : trafficMetric === 'network'
                                                                ? 'Network QIE Volume (Last 7 Days)'
                                                                : 'Transaction Count (Last 7 Days)'}
                                                    </h3>
                                                    <span className="text-xs text-slate-400 font-mono">
                                                        {trafficMetric === 'bridge'
                                                            ? 'Confirmed QIE on verified bridge & IBC routes'
                                                            : trafficMetric === 'network'
                                                                ? 'Observed transaction amounts in QIE (all statuses)'
                                                                : 'Distinct network transactions (daily-stats)'}
                                                    </span>
                                                </div>
                                                <div className="inline-flex bg-slate-900 rounded-lg p-1 border border-slate-700 text-xs">
                                                    <button
                                                        type="button"
                                                        onClick={() => setTrafficMetric('count')}
                                                        title="All observed network transactions, counted once per hash"
                                                        className={`px-2.5 py-1 rounded-md font-medium transition-colors ${trafficMetric === 'count' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'}`}
                                                    >
                                                        Tx Count
                                                    </button>
                                                    <button
                                                        type="button"
                                                        onClick={() => setTrafficMetric('network')}
                                                        title="Observed transaction amounts in QIE (includes pending and failed)"
                                                        className={`px-2.5 py-1 rounded-md font-medium transition-colors ${trafficMetric === 'network' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
                                                    >
                                                        Network QIE
                                                    </button>
                                                    <button
                                                        type="button"
                                                        onClick={() => setTrafficMetric('bridge')}
                                                        title="Confirmed QIE volume on verified bridge and IBC routes only"
                                                        className={`px-2.5 py-1 rounded-md font-medium transition-colors ${trafficMetric === 'bridge' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-white'}`}
                                                    >
                                                        Bridge Liquidity
                                                    </button>
                                                </div>
                                            </div>
                                            <div className="h-64 w-full">
                                                {!isAuthed ? (
                                                    <div className="h-full flex flex-col items-center justify-center text-slate-400 text-center p-4">
                                                        <Lock className="w-8 h-8 mb-2 text-slate-500" />
                                                        <p className="text-sm font-medium text-slate-300">Connect wallet to view telemetry</p>
                                                        <p className="text-xs text-slate-500 mt-1">Historical analytics endpoints require wallet authentication.</p>
                                                        <button
                                                            type="button"
                                                            onClick={() => document.getElementById('wallet-connect-button')?.click()}
                                                            className="mt-3 px-3 py-1.5 bg-gradient-to-r from-blue-600 to-purple-600 hover:opacity-90 text-white rounded-lg text-xs font-semibold shadow transition-all flex items-center gap-1.5 cursor-pointer"
                                                        >
                                                            <Wallet className="w-3.5 h-3.5" />
                                                            Connect Wallet
                                                        </button>
                                                    </div>
                                                ) : !activeSeriesHasData ? (
                                                    <div className="h-full flex flex-col items-center justify-center text-slate-500 text-center p-4">
                                                        <BarChart3 className="w-8 h-8 mb-2 opacity-30" />
                                                        <p className="text-sm font-medium">
                                                            {trafficMetric === 'bridge'
                                                                ? 'No settled bridge liquidity recorded in the last 7 days'
                                                                : trafficMetric === 'network'
                                                                    ? 'No native QIE volume recorded in the last 7 days'
                                                                    : 'No transaction volume recorded'}
                                                        </p>
                                                        <p className="text-xs text-slate-600 mt-1">
                                                            {trafficMetric === 'bridge'
                                                                ? 'Only confirmed QIE transfers on verified bridge or IBC routes appear here.'
                                                                : 'Series values will populate as transactions are validated.'}
                                                        </p>
                                                    </div>
                                                ) : (
                                                    <Line
                                                        data={{
                                                            labels: volumeHistory.map(v => v.date),
                                                            datasets: [
                                                                {
                                                                    label: trafficMetric === 'bridge'
                                                                        ? 'Settled Bridge Liquidity (QIE)'
                                                                        : trafficMetric === 'network'
                                                                            ? 'Network QIE Volume (Observed)'
                                                                            : 'Transactions',
                                                                    data: volumeHistory.map(v => (
                                                                        trafficMetric === 'bridge'
                                                                            ? Number(v.bridgeVolume || 0)
                                                                            : trafficMetric === 'network'
                                                                                ? Number(v.volume || 0)
                                                                                : (v.count || 0)
                                                                    )),
                                                                    fill: true,
                                                                    backgroundColor: trafficMetric === 'bridge'
                                                                        ? 'rgba(16, 185, 129, 0.2)'
                                                                        : trafficMetric === 'network'
                                                                            ? 'rgba(99, 102, 241, 0.2)'
                                                                            : 'rgba(59, 130, 246, 0.2)',
                                                                    borderColor: trafficMetric === 'bridge'
                                                                        ? '#10b981'
                                                                        : trafficMetric === 'network'
                                                                            ? '#6366f1'
                                                                            : '#3b82f6',
                                                                    tension: 0.3,
                                                                    pointRadius: 3,
                                                                    pointBackgroundColor: trafficMetric === 'bridge'
                                                                        ? '#10b981'
                                                                        : trafficMetric === 'network'
                                                                            ? '#6366f1'
                                                                            : '#3b82f6'
                                                                }
                                                            ]
                                                        }}
                                                        options={{
                                                            responsive: true,
                                                            maintainAspectRatio: false,
                                                            plugins: {
                                                                legend: { display: false },
                                                                tooltip: { mode: 'index', intersect: false }
                                                            },
                                                            scales: {
                                                                x: {
                                                                    grid: { display: false, drawBorder: false },
                                                                    ticks: { color: '#94a3b8' }
                                                                },
                                                                y: {
                                                                    beginAtZero: true,
                                                                    grid: { color: '#334155', drawBorder: false },
                                                                    ticks: { color: '#94a3b8', precision: trafficMetric === 'count' ? 0 : undefined }
                                                                }
                                                            }
                                                        }}
                                                    />
                                                )}
                                            </div>
                                        </div>

                                        <div className="bg-slate-800 rounded-2xl border border-slate-700 p-6 shadow-xl">
                                            <div className="flex justify-between items-center mb-4">
                                                <h3 className="text-lg font-semibold text-white">Risk Distribution</h3>
                                                <span className="text-xs text-slate-400 font-mono">ML Core</span>
                                            </div>
                                            <div className="h-64 flex flex-col justify-center gap-4">
                                                {!isAuthed ? (
                                                    <div className="h-full flex flex-col items-center justify-center text-slate-400 text-center p-4">
                                                        <Lock className="w-8 h-8 mb-2 text-slate-500" />
                                                        <p className="text-sm font-medium text-slate-300">Connect wallet to view risk distribution</p>
                                                        <button
                                                            type="button"
                                                            onClick={() => document.getElementById('wallet-connect-button')?.click()}
                                                            className="mt-3 px-3 py-1.5 bg-gradient-to-r from-blue-600 to-purple-600 hover:opacity-90 text-white rounded-lg text-xs font-semibold shadow transition-all flex items-center gap-1.5 cursor-pointer"
                                                        >
                                                            <Wallet className="w-3.5 h-3.5" />
                                                            Connect Wallet
                                                        </button>
                                                    </div>
                                                ) : totalSeverityDetections === 0 ? (
                                                    <div className="h-full flex flex-col items-center justify-center text-slate-500 text-center p-4">
                                                        <AlertTriangle className="w-8 h-8 mb-2 opacity-30" />
                                                        <p className="text-sm font-medium">No risk evaluations recorded</p>
                                                        <p className="text-xs text-slate-600 mt-1">Severity percentages calculate upon scoring.</p>
                                                    </div>
                                                ) : (
                                                    [
                                                        { label: 'Normal', key: 'low', color: 'bg-emerald-500', pct: severityPercentages.low, count: severityCounts.low },
                                                        { label: 'Medium Risk', key: 'medium', color: 'bg-yellow-500', pct: severityPercentages.medium, count: severityCounts.medium },
                                                        { label: 'High Risk', key: 'high', color: 'bg-orange-500', pct: severityPercentages.high, count: severityCounts.high },
                                                        { label: 'Critical Risk', key: 'critical', color: 'bg-red-500', pct: severityPercentages.critical, count: severityCounts.critical },
                                                    ].map((item) => (
                                                        <div key={item.key}>
                                                            <div className="flex justify-between text-sm mb-1 text-slate-400">
                                                                <span>{item.label} ({item.count})</span>
                                                                <span className="font-mono text-slate-200">{item.pct}%</span>
                                                            </div>
                                                            <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
                                                                <div
                                                                    className={`h-full rounded-full ${item.color} transition-all duration-500`}
                                                                    style={{ width: `${item.pct}%` }}
                                                                ></div>
                                                            </div>
                                                        </div>
                                                    ))
                                                )}
                                            </div>
                                        </div>
                                    </div>

                                    {/* Unified Single-Pane Operational Panels: Live Alerts + Validator Voting Power */}
                                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                                        {/* Live Security Alerts Preview */}
                                        <div className="bg-slate-800 rounded-2xl border border-slate-700 p-6 shadow-xl flex flex-col">
                                            <div className="flex items-center justify-between mb-4">
                                                <div>
                                                    <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                                                        <Bell className="w-4 h-4 text-red-400" />
                                                        Live Security Alerts
                                                    </h3>
                                                    <p className="text-xs text-slate-400">3-tier alerts (Critical / High / Medium)</p>
                                                </div>
                                                <button
                                                    type="button"
                                                    onClick={() => setActiveSection('alerts')}
                                                    className="text-xs text-blue-400 hover:text-blue-300 font-medium flex items-center gap-1"
                                                >
                                                    View All <ChevronRight className="w-3.5 h-3.5" />
                                                </button>
                                            </div>
                                            <div className="space-y-3 flex-1">
                                                {(liveAlerts.length > 0 ? liveAlerts : alertHistory).slice(0, 4).length === 0 ? (
                                                    <div className="h-40 flex flex-col items-center justify-center text-slate-500 text-sm">
                                                        <CheckCircle className="w-6 h-6 mb-2 text-emerald-500/60" />
                                                        <span>No active security alerts</span>
                                                    </div>
                                                ) : (
                                                    (liveAlerts.length > 0 ? liveAlerts : alertHistory).slice(0, 4).map((alert, idx) => {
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
                                                                            <span className={`text-xs font-bold ${style.text}`}>{style.label}</span>
                                                                            <span className="text-[11px] text-slate-400">{formatTimeAgo(alert.timestamp || alert.created_at)}</span>
                                                                        </div>
                                                                        <p className="text-xs text-slate-200 truncate">{alert.reason || alert.message || 'ML anomaly detected'}</p>
                                                                        {alert.initial_reason && alert.initial_reason !== alert.reason && (
                                                                            <p className="text-[11px] text-slate-400 truncate italic">
                                                                                Original trigger: {alert.initial_reason}
                                                                            </p>
                                                                        )}
                                                                        <div className="text-[11px] text-slate-400 font-mono">
                                                                            Score: {alert.anomaly_score != null ? Number(alert.anomaly_score).toFixed(1) : '—'}
                                                                            {alert.model_confidence != null ? ` • Confidence: ${alert.model_confidence}%` : ''}
                                                                        </div>
                                                                    </div>
                                                                </div>
                                                                {alertId && !alert.is_resolved && isOperator && (
                                                                    <button
                                                                        type="button"
                                                                        onClick={() => handleResolveAlert(alertId)}
                                                                        className="text-[11px] bg-slate-900/70 hover:bg-slate-900 text-emerald-400 border border-emerald-500/30 px-2.5 py-1 rounded-lg shrink-0"
                                                                    >
                                                                        Mark Resolved
                                                                    </button>
                                                                )}
                                                            </div>
                                                        );
                                                    })
                                                )}
                                            </div>
                                        </div>

                                        {/* Validator Health & Voting Power Preview */}
                                        <div className="bg-slate-800 rounded-2xl border border-slate-700 p-6 shadow-xl flex flex-col">
                                            <div className="flex items-center justify-between mb-4">
                                                <div>
                                                    <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                                                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                                                        Validator Health & Voting Power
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
                                                    All Validators <ChevronRight className="w-3.5 h-3.5" />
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
                                                                <span className="font-semibold text-slate-200 truncate">{v.name || `Validator ${idx + 1}`}</span>
                                                                <div className="flex items-center gap-2 shrink-0">
                                                                    <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${v.is_active ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'}`}>
                                                                        {v.is_active ? 'Online' : 'Offline'}
                                                                    </span>
                                                                    <span className="font-mono text-white">{v.voting_power != null ? `${v.voting_power}%` : '—'}</span>
                                                                </div>
                                                            </div>
                                                            <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
                                                                <div
                                                                    className="h-full bg-emerald-500 rounded-full transition-all duration-500"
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
                                    <div className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden shadow-xl">
                                        <div className="p-5 border-b border-slate-700 flex items-center justify-between">
                                            <div>
                                                <h3 className="text-lg font-semibold text-white">Live Cross-Chain Transactions</h3>
                                                <p className="text-xs text-slate-400">Latest real-time scored bridge & chain events</p>
                                            </div>
                                            <button
                                                type="button"
                                                onClick={() => setActiveSection('transactions')}
                                                className="text-xs text-blue-400 hover:text-blue-300 font-medium flex items-center gap-1"
                                            >
                                                Full Feed <ChevronRight className="w-3.5 h-3.5" />
                                            </button>
                                        </div>
                                        <div className="overflow-x-auto">
                                            <table className="w-full text-left border-collapse text-sm">
                                                <thead className="bg-slate-900/50 text-slate-400 text-xs uppercase">
                                                    <tr>
                                                        <th className="p-3.5">Tx Hash</th>
                                                        <th className="p-3.5">Type</th>
                                                        <th className="p-3.5">Age</th>
                                                        <th className="p-3.5">From</th>
                                                        <th className="p-3.5">Amount</th>
                                                        <th className="p-3.5">Risk</th>
                                                    </tr>
                                                </thead>
                                                <tbody className="divide-y divide-slate-700">
                                                    {transactions.slice(0, 6).length === 0 ? (
                                                        <tr>
                                                            <td colSpan={6} className="p-6 text-center text-slate-500">
                                                                {isAuthed ? 'Waiting for live transactions...' : 'Connect wallet to inspect recent transaction risk telemetry.'}
                                                            </td>
                                                        </tr>
                                                    ) : (
                                                        transactions.slice(0, 6).map((tx, idx) => {
                                                            const style = resolveRiskBadgeStyle(tx);
                                                            return (
                                                                <tr key={tx.full_hash || idx} className="hover:bg-slate-700/30 transition-colors">
                                                                    <td className="p-3.5 font-mono text-xs text-blue-400" title={tx.full_hash}>{tx.hash}</td>
                                                                    <td className="p-3.5 text-slate-200">{tx.type}</td>
                                                                    <td className="p-3.5 text-slate-400">{formatTimeAgo(tx.timestamp)}</td>
                                                                    <td className="p-3.5 font-mono text-xs text-slate-300">{tx.from}</td>
                                                                    <td className="p-3.5 text-slate-200 font-medium">{tx.amt}</td>
                                                                    <td className="p-3.5">
                                                                        <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${style.bg} ${style.text} border ${style.border}`}>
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
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    exit={{ opacity: 0, y: -20 }}
                                    className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden shadow-xl"
                                >
                                    <div className="p-6 border-b border-slate-700 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                                        <div>
                                            <h3 className="text-xl font-bold text-white">Transactions Feed</h3>
                                            <span className="text-xs text-slate-400">
                                                Showing {displayedTransactions.length} of {dataSource === 'MOCK' ? transactions.length : txTotal} transactions (Page {txPage} of {totalTxPages})
                                            </span>
                                        </div>
                                        <span className="text-xs text-slate-400 font-mono">Live WebSockets + Paginated History</span>
                                    </div>
                                    <div className="overflow-x-auto">
                                        <table className="w-full text-left border-collapse">
                                            <thead className="bg-slate-900/50 text-slate-400 text-sm uppercase">
                                                <tr>
                                                    <th className="p-4">Tx Hash</th>
                                                    <th className="p-4">Type</th>
                                                    <th className="p-4">Age</th>
                                                    <th className="p-4">From</th>
                                                    <th className="p-4">Amount</th>
                                                    <th className="p-4">Entry</th>
                                                    <th className="p-4">Risk</th>
                                                </tr>
                                            </thead>
                                            <tbody className="divide-y divide-slate-700">
                                                {displayedTransactions.length === 0 ? (
                                                    <tr>
                                                        <td colSpan={7} className="p-8 text-center text-slate-400">
                                                            No transactions recorded yet. Transactions will appear in real time as processed.
                                                        </td>
                                                    </tr>
                                                ) : (
                                                    displayedTransactions.map((tx, i) => {
                                                        const style = resolveRiskBadgeStyle(tx);
                                                        return (
                                                            <tr key={tx.full_hash || i} className="hover:bg-slate-700/30 transition-colors">
                                                                <td className="p-4 font-mono text-blue-400" title={tx.full_hash}>{tx.hash}</td>
                                                                <td className="p-4">
                                                                    <span className="px-2.5 py-1 rounded-md bg-slate-700/80 border border-slate-600/50 text-xs font-medium text-slate-200">
                                                                        {tx.type}
                                                                    </span>
                                                                </td>
                                                                <td className="p-4 text-slate-400 font-mono text-xs">{formatTimeAgo(tx.timestamp)}</td>
                                                                <td className="p-4 font-mono text-slate-400 text-xs">{tx.from}</td>
                                                                <td className="p-4 font-medium font-mono text-sm">{tx.amt}</td>
                                                                <td className="p-4">
                                                                    <div className="flex items-center gap-1.5">
                                                                        {tx.raw_entry && (
                                                                            <span className="px-2 py-0.5 rounded bg-slate-700 text-slate-300 border border-slate-600 text-xs font-semibold">
                                                                                RAW
                                                                            </span>
                                                                        )}
                                                                        {tx.status === 'pending' && (
                                                                            <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-400 border border-amber-500/30 text-xs font-semibold animate-pulse">
                                                                                PENDING
                                                                            </span>
                                                                        )}
                                                                        {tx.status === 'failed' && (
                                                                            <span className="px-2 py-0.5 rounded bg-red-500/20 text-red-400 border border-red-500/30 text-xs font-semibold">
                                                                                FAILED
                                                                            </span>
                                                                        )}
                                                                        {!tx.raw_entry && tx.status !== 'pending' && tx.status !== 'failed' && (
                                                                            <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 text-xs font-semibold">
                                                                                CONFIRMED
                                                                            </span>
                                                                        )}
                                                                    </div>
                                                                </td>
                                                                <td className="p-4">
                                                                    <span className={`px-2 py-1 rounded text-xs font-semibold ${style.bg} ${style.text} border ${style.border}`}>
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
                                    <PaginationControls
                                        currentPage={txPage}
                                        totalPages={totalTxPages}
                                        onPageChange={setTxPage}
                                    />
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
                                            <h3 className="text-xl font-bold text-white">Network Validators</h3>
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
                                            <h4 className="text-lg font-bold text-white">Connect Wallet to View Validators</h4>
                                            <p className="text-sm text-slate-400 mt-1 max-w-md">Validator stake distribution, voting power, and RPC telemetry require authentication.</p>
                                            <button
                                                type="button"
                                                onClick={() => document.getElementById('wallet-connect-button')?.click()}
                                                className="mt-4 px-4 py-2 bg-gradient-to-r from-blue-600 to-purple-600 hover:opacity-90 text-white rounded-lg text-sm font-semibold shadow transition-all flex items-center gap-2 cursor-pointer"
                                            >
                                                <Wallet className="w-4 h-4" />
                                                Connect Wallet
                                            </button>
                                        </div>
                                    ) : allValidators.length === 0 ? (
                                        <div className="bg-slate-800 p-12 rounded-2xl border border-slate-700 text-center text-slate-400">
                                            Synchronizing QIE network validators...
                                        </div>
                                    ) : (
                                        <>
                                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                                                {displayedValidators.map((v, i) => (
                                                    <div key={v.address || i} className="bg-slate-800 p-6 rounded-2xl border border-slate-700 hover:border-blue-500/50 transition-all">
                                                        <div className="flex items-center justify-between mb-4">
                                                            <div className="flex items-center gap-3">
                                                                <div className="w-10 h-10 rounded-full bg-slate-700 flex items-center justify-center text-lg">
                                                                    🛡️
                                                                </div>
                                                                <div>
                                                                    <h4 className="font-bold text-white">{v.name || `Validator ${i + 1}`}</h4>
                                                                    <div className="text-xs text-slate-400 font-mono" title={v.address}>
                                                                        {(v.address || '').substring(0, 10)}...{(v.address || '').slice(-4)}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                            <div className="flex items-center gap-1.5">
                                                                <span className="px-2 py-0.5 rounded text-[10px] font-mono uppercase bg-slate-900 text-slate-300 border border-slate-700" title={`Voting power source: ${v.source}`}>
                                                                    {v.source || 'rpc'}
                                                                </span>
                                                                <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${v.is_active ? 'bg-green-500/10 text-green-400 border border-green-500/20' : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'}`}>
                                                                    {v.is_active ? 'Online' : 'Offline'}
                                                                </span>
                                                            </div>
                                                        </div>
                                                        <div className="space-y-2 text-sm border-t border-slate-700/50 pt-3">
                                                            <div className="flex justify-between">
                                                                <span className="text-slate-400">Voting Power</span>
                                                                <span className="font-mono text-white">
                                                                    {v.voting_power != null ? `${v.voting_power}%` : '—'}
                                                                </span>
                                                            </div>
                                                            <div className="flex justify-between">
                                                                <span className="text-slate-400">Stake</span>
                                                                <span className="font-mono text-white">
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
                                <motion.div
                                    key="news"
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    exit={{ opacity: 0, y: -20 }}
                                    className="space-y-6"
                                >
                                    <h2 className="text-2xl font-bold flex items-center gap-2">
                                        <span className="bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-400">
                                            QIE Ecosystem Updates
                                        </span>
                                        <span className="text-2xl">📰</span>
                                    </h2>
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                        {[
                                            { title: "QIE Network Node Protocol Upgrade", date: "Recent", desc: "Tendermint consensus engine optimized for high-throughput block evaluation.", tag: "Tech", content: "The QIE consensus engine incorporates real-time mempool inspection and Tendermint RPC endpoints. Validator telemetry is recorded with cryptographic block hashes." },
                                            { title: "ValiGuard AI Anomaly Pipeline Active", date: "Recent", desc: "Machine learning isolation forest model evaluates transactions in real time.", tag: "Security", content: "ValiGuard AI applies unsupervised machine learning algorithms to incoming transactions, flagging deviations in transaction volume, temporal patterns, and cross-chain routing." },
                                            { title: "Validator Telemetry and Stake Governance", date: "Recent", desc: "Voting power derives from on-chain stake and RPC validator voting weight.", tag: "Governance", content: "Network validators participate in consensus with voting power measured by stake distributions and validated block proposals." },
                                            { title: "Multi-Chain Routing Security Framework", date: "Recent", desc: "Strict address matching ensures transactions associate strictly with verified bridges.", tag: "Infrastructure", content: "ValiGuard eliminates fabricated bridge mappings, guaranteeing bridge identifiers correspond to verified smart contract addresses on the ledger." },
                                        ].map((news, i) => (
                                            <div
                                                key={i}
                                                onClick={() => setSelectedNews(news)}
                                                className="bg-slate-800 p-6 rounded-2xl border border-slate-700 hover:border-blue-500 transition-all cursor-pointer group hover:shadow-lg hover:shadow-blue-500/10"
                                            >
                                                <div className="flex justify-between items-start mb-4">
                                                    <span className="bg-blue-500/20 text-blue-400 text-xs px-2 py-1 rounded-full">{news.tag}</span>
                                                    <span className="text-slate-500 text-sm">{news.date}</span>
                                                </div>
                                                <h3 className="text-xl font-bold mb-2 group-hover:text-blue-400 transition-colors">{news.title}</h3>
                                                <p className="text-slate-400 text-sm">{news.desc}</p>
                                                <div className="mt-4 flex items-center text-blue-400 text-sm opacity-0 group-hover:opacity-100 transition-opacity font-medium">
                                                    Read Full Story <ChevronRight size={16} />
                                                </div>
                                            </div>
                                        ))}
                                    </div>

                                    <AnimatePresence>
                                        {selectedNews && (
                                            <motion.div
                                                initial={{ opacity: 0 }}
                                                animate={{ opacity: 1 }}
                                                exit={{ opacity: 0 }}
                                                className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
                                                onClick={() => setSelectedNews(null)}
                                            >
                                                <motion.div
                                                    initial={{ scale: 0.9, y: 20 }}
                                                    animate={{ scale: 1, y: 0 }}
                                                    exit={{ scale: 0.9, y: 20 }}
                                                    className="bg-slate-900 border border-slate-700 rounded-2xl max-w-2xl w-full max-h-[80vh] overflow-y-auto shadow-2xl relative"
                                                    onClick={e => e.stopPropagation()}
                                                >
                                                    <div className="h-48 bg-gradient-to-r from-blue-600 to-purple-600 relative p-8 flex flex-col justify-end">
                                                        <button
                                                            onClick={() => setSelectedNews(null)}
                                                            className="absolute top-4 right-4 bg-black/20 hover:bg-black/40 text-white p-2 rounded-full backdrop-blur-md transition-colors"
                                                        >
                                                            <X size={18} />
                                                        </button>
                                                        <span className="inline-block w-fit bg-white/20 text-white text-xs px-2 py-1 rounded-full mb-2">{selectedNews.tag}</span>
                                                        <h2 className="text-2xl font-bold text-white mb-1">{selectedNews.title}</h2>
                                                        <p className="text-white/80">{selectedNews.date}</p>
                                                    </div>
                                                    <div className="p-8 space-y-4">
                                                        <p className="text-slate-300 leading-relaxed text-base">
                                                            {selectedNews.content || selectedNews.desc}
                                                        </p>
                                                    </div>
                                                </motion.div>
                                            </motion.div>
                                        )}
                                    </AnimatePresence>
                                </motion.div>
                            )}

                            {/* ALERTS TAB & MULTI-SELECT AUDIT UI */}
                            {activeSection === 'alerts' && (
                                <motion.div
                                    key="alerts"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    className="space-y-6"
                                >
                                    <div className="bg-slate-800 p-5 rounded-2xl border border-slate-700 space-y-4 shadow-xl">
                                        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-slate-700/60 pb-3">
                                            <div className="flex items-center gap-2">
                                                <Filter className="w-4 h-4 text-blue-400" />
                                                <h3 className="font-semibold text-white text-base">Alert History Audit Filters</h3>
                                                {isAuthed && !isOperator && (
                                                    <span className="px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-[10px] text-slate-400 uppercase font-mono">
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
                                                        className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 shadow"
                                                    >
                                                        <CheckSquare className="w-3.5 h-3.5" />
                                                        Resolve Selected ({selectedAlertIds.length})
                                                    </button>
                                                )}
                                            </div>
                                        </div>

                                        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
                                            <div>
                                                <label className="text-xs text-slate-400 block mb-1">Severity</label>
                                                <select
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
                                                <label className="text-xs text-slate-400 block mb-1">Status</label>
                                                <select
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
                                                <label className="text-xs text-slate-400 block mb-1">From Date</label>
                                                <input
                                                    type="date"
                                                    value={alertFilterFrom}
                                                    onChange={e => setAlertFilterFrom(e.target.value)}
                                                    className="w-full bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-2 outline-none focus:border-blue-500"
                                                />
                                            </div>

                                            <div>
                                                <label className="text-xs text-slate-400 block mb-1">To Date</label>
                                                <input
                                                    type="date"
                                                    value={alertFilterTo}
                                                    onChange={e => setAlertFilterTo(e.target.value)}
                                                    className="w-full bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-2 outline-none focus:border-blue-500"
                                                />
                                            </div>

                                            <div>
                                                <label className="text-xs text-slate-400 block mb-1">Transaction Hash</label>
                                                <div className="relative">
                                                    <input
                                                        type="text"
                                                        value={alertFilterTxHash}
                                                        onChange={e => setAlertFilterTxHash(e.target.value)}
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
                                                    onClick={() => {
                                                        setAlertFilterSeverity('');
                                                        setAlertFilterResolved('');
                                                        setAlertFilterTxHash('');
                                                        setAlertFilterFrom('');
                                                        setAlertFilterTo('');
                                                        setSelectedAlertIds([]);
                                                    }}
                                                    className="bg-slate-700 hover:bg-slate-600 text-slate-300 px-3 py-2 rounded-lg text-sm transition-colors"
                                                    title="Reset filters"
                                                >
                                                    Reset
                                                </button>
                                            </div>
                                        </div>
                                    </div>

                                    {!isAuthed ? (
                                        <div className="bg-slate-800 p-8 rounded-2xl border border-slate-700 text-center flex flex-col items-center">
                                            <Lock className="w-8 h-8 mb-2 text-slate-500" />
                                            <p className="text-sm font-medium text-slate-300">Connect wallet to search and audit alert history</p>
                                            <p className="text-xs text-slate-500 mt-1">Live WebSocket alerts remain visible above; persisted database search requires authentication.</p>
                                            <button
                                                type="button"
                                                onClick={() => document.getElementById('wallet-connect-button')?.click()}
                                                className="mt-3 px-3 py-1.5 bg-gradient-to-r from-blue-600 to-purple-600 hover:opacity-90 text-white rounded-lg text-xs font-semibold shadow transition-all flex items-center gap-1.5 cursor-pointer"
                                            >
                                                <Wallet className="w-3.5 h-3.5" />
                                                Connect Wallet
                                            </button>
                                        </div>
                                    ) : alertsLoading ? (
                                        <div className="p-8 text-center text-slate-400">Loading alerts from database...</div>
                                    ) : (displayedAlerts.length === 0) ? (
                                        <div className="bg-slate-800 border border-slate-700 p-8 rounded-2xl text-center text-slate-400">
                                            No alerts match the selected criteria.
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
                                                        className={`${style.bg} ${style.border} border p-5 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4 transition-all`}
                                                    >
                                                        <div className="flex items-start gap-4">
                                                            {isOperator && alertId && !isResolved && (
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
                                                            <div>
                                                                <div className="flex items-center gap-2">
                                                                    <h4 className={`font-bold ${style.text} capitalize text-base`}>
                                                                        {style.label} Alert
                                                                    </h4>
                                                                    {isResolved ? (
                                                                        <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                                                                            Resolved
                                                                        </span>
                                                                    ) : (
                                                                        <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30">
                                                                            Active
                                                                        </span>
                                                                    )}
                                                                </div>

                                                                <p className="text-slate-200 text-sm mt-1">{alert.message || alert.reason || 'Flagged by ML model'}</p>

                                                                {alert.reason && alert.reason !== alert.message && (
                                                                    <p className="text-xs text-slate-400 mt-1 italic">
                                                                        Reasoning: {alert.reason}
                                                                    </p>
                                                                )}
                                                                {alert.initial_reason && alert.initial_reason !== alert.reason && (
                                                                    <p className="text-xs text-slate-400 mt-0.5 italic">
                                                                        Original trigger: {alert.initial_reason}
                                                                    </p>
                                                                )}

                                                                <div className="mt-2 text-xs text-slate-500 flex flex-wrap items-center gap-2">
                                                                    <span>{formatTimeAgo(alert.timestamp || alert.created_at)}</span>
                                                                    <span>•</span>
                                                                    <span className="font-mono text-slate-400">{alert.tx_hash ? `${alert.tx_hash.substring(0, 16)}...` : '—'}</span>
                                                                    <span>•</span>
                                                                    <span>Score: {alert.anomaly_score != null ? Number(alert.anomaly_score).toFixed(1) : '—'}</span>
                                                                    {alert.model_confidence != null && (
                                                                        <>
                                                                            <span>•</span>
                                                                            <span>Confidence: {alert.model_confidence}%</span>
                                                                        </>
                                                                    )}
                                                                    {alert.sender && (
                                                                        <>
                                                                            <span>•</span>
                                                                            <span className="font-mono">From: {alert.sender.substring(0, 10)}...</span>
                                                                        </>
                                                                    )}
                                                                    {alert.value != null && (
                                                                        <>
                                                                            <span>•</span>
                                                                            <span>{Number(alert.value).toLocaleString()} {alert.asset_symbol || 'QIE'}</span>
                                                                        </>
                                                                    )}
                                                                    {alert.features_used?.flagged_wallet_match && (
                                                                        <span className="px-1.5 py-0.5 rounded bg-red-500/20 text-red-300 border border-red-500/30 text-[10px] font-semibold">
                                                                            Watchlist Match
                                                                        </span>
                                                                    )}
                                                                </div>
                                                            </div>
                                                        </div>

                                                        {isOperator && alertId && !isResolved && (
                                                            <div className="md:self-center shrink-0">
                                                                <button
                                                                    onClick={() => handleResolveAlert(alertId)}
                                                                    className="bg-slate-800 hover:bg-slate-700 text-emerald-400 border border-emerald-500/30 text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5"
                                                                >
                                                                    <CheckCircle className="w-3.5 h-3.5" /> Mark Resolved
                                                                </button>
                                                            </div>
                                                        )}
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    )}
                                    {isAuthed && dataSource === 'REAL' && (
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

                            {/* ANALYTICS TAB (Paginated Cross-Chain Bridge Routes — 5 per page) */}
                            {activeSection === 'analytics' && (
                                <motion.div
                                    key="analytics"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    className="space-y-6"
                                >
                                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                        <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                            <div className="text-slate-400 text-sm mb-1">Average Anomaly Score</div>
                                            <div className="text-3xl font-bold text-white">
                                                {dailyStats?.avg_anomaly_score != null ? dailyStats.avg_anomaly_score : '—'}
                                            </div>
                                            <div className="text-xs text-slate-500 mt-2">Aggregated 24h risk mean</div>
                                        </div>

                                        <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                            <div className="text-slate-400 text-sm mb-1">ML & Push Latency</div>
                                            <div className="text-3xl font-bold text-emerald-400 font-mono">
                                                {pipelineLatency == null ? 'Unavailable' : `${pipelineLatency} ms`}
                                            </div>
                                            <div className="text-xs text-slate-500 mt-2">
                                                ML inference (&lt;100ms target) • WebSocket push: {wsDeliveryLatency == null ? '—' : `${wsDeliveryLatency} ms`}
                                            </div>
                                        </div>

                                        <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700">
                                            <div className="text-slate-400 text-sm mb-1">Peak Observed TPS Today</div>
                                            <div className="text-3xl font-bold text-blue-400 font-mono">
                                                {peakTps == null ? 'Unavailable' : `${peakTps} TPS`}
                                            </div>
                                            <div className="text-xs text-slate-500 mt-2">Transactions per second in the stored feed</div>
                                        </div>
                                    </div>

                                    <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700 shadow-xl">
                                        <div className="flex justify-between items-center mb-6">
                                            <div>
                                                <h3 className="text-lg font-bold text-white">Network Traffic Load (Last 7 Days)</h3>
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
                                                        className="mt-3 px-3 py-1.5 bg-gradient-to-r from-blue-600 to-purple-600 hover:opacity-90 text-white rounded-lg text-xs font-semibold shadow transition-all flex items-center gap-1.5 cursor-pointer"
                                                    >
                                                        <Wallet className="w-3.5 h-3.5" />
                                                        Connect Wallet
                                                    </button>
                                                </div>
                                            ) : !hasTrafficCount ? (
                                                <div className="h-full flex flex-col items-center justify-center text-slate-500 text-center p-4">
                                                    <Activity className="w-8 h-8 mb-2 opacity-30" />
                                                    <p className="text-sm font-medium">No network traffic data available</p>
                                                    <p className="text-xs text-slate-600 mt-1">Traffic telemetry will populate from validated transactions.</p>
                                                </div>
                                            ) : (
                                                <Bar
                                                    data={{
                                                        labels: volumeHistory.map(v => v.date),
                                                        datasets: [
                                                            {
                                                                label: 'Daily Transactions',
                                                                data: volumeHistory.map(v => v.count),
                                                                backgroundColor: '#8b5cf6',
                                                                borderRadius: 6,
                                                            }
                                                        ]
                                                    }}
                                                    options={{
                                                        responsive: true,
                                                        maintainAspectRatio: false,
                                                        plugins: {
                                                            legend: { display: false },
                                                            tooltip: { mode: 'index', intersect: false }
                                                        },
                                                        scales: {
                                                            x: {
                                                                grid: { display: false, drawBorder: false },
                                                                ticks: { color: '#94a3b8' }
                                                            },
                                                            y: {
                                                                beginAtZero: true,
                                                                grid: { color: '#334155', drawBorder: false },
                                                                ticks: { color: '#94a3b8', precision: 0 }
                                                            }
                                                        }
                                                    }}
                                                />
                                            )}
                                        </div>
                                    </div>

                                    {/* Bridge Liquidity Distribution Chart (Verified & Settled Only) */}
                                    <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700 shadow-xl">
                                        <div className="flex justify-between items-center mb-6">
                                            <div>
                                                <h3 className="text-lg font-bold text-white">Bridge Route Liquidity Distribution</h3>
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
                                                    <span className="text-xs text-slate-600 mt-1">Ordinary payments, pending transfers, and failed transfers are excluded from bridge liquidity.</span>
                                                </div>
                                            ) : (
                                                <Bar
                                                    data={{
                                                        labels: verifiedBridgeRoutes.slice(0, 8).map(r => r.chain || 'Unknown'),
                                                        datasets: [
                                                            {
                                                                label: 'Settled Bridge Liquidity (QIE)',
                                                                data: verifiedBridgeRoutes.slice(0, 8).map(r => Number(r.settled_volume || 0)),
                                                                backgroundColor: '#10b981',
                                                                borderRadius: 6,
                                                            },
                                                        ],
                                                    }}
                                                    options={{
                                                        responsive: true,
                                                        maintainAspectRatio: false,
                                                        plugins: {
                                                            legend: { display: false },
                                                            tooltip: { mode: 'index', intersect: false },
                                                        },
                                                        scales: {
                                                            x: {
                                                                grid: { display: false, drawBorder: false },
                                                                ticks: { color: '#94a3b8' },
                                                            },
                                                            y: {
                                                                beginAtZero: true,
                                                                grid: { color: '#334155', drawBorder: false },
                                                                ticks: { color: '#94a3b8' },
                                                            },
                                                        },
                                                    }}
                                                />
                                            )}
                                        </div>
                                    </div>

                                    {/* Cross-Chain Bridge Routes (Paginated 5 per page) */}
                                    <div className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden">
                                        <div className="p-6 border-b border-slate-700/60 flex justify-between items-center">
                                            <div>
                                                <h3 className="text-lg font-bold text-white">Cross-Chain Bridge Routes</h3>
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
                                                        <div key={route.chain || i} className="flex items-center justify-between border-b border-slate-700/50 pb-3 last:border-b-0 last:pb-0">
                                                            <div className="flex items-center gap-3">
                                                                <div className={`w-3 h-3 rounded-full ${['bg-blue-500', 'bg-yellow-500', 'bg-purple-500', 'bg-emerald-500', 'bg-red-500'][i % 5]}`}></div>
                                                                <div>
                                                                    <div className="flex items-center gap-2">
                                                                        <span className="text-slate-200 font-medium">{route.chain}</span>
                                                                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${route.is_verified_bridge ? 'bg-blue-500/15 text-blue-300 border border-blue-500/30' : 'bg-slate-700/70 text-slate-400 border border-slate-600/60'}`}>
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
                                                                </div>
                                                            </div>
                                                            <div className="text-right">
                                                                <span className={`px-2 py-1 rounded border text-xs font-mono uppercase ${route.status === 'active'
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
                                    initial={{ opacity: 0, scale: 0.95 }}
                                    animate={{ opacity: 1, scale: 1 }}
                                    className="max-w-3xl mx-auto"
                                >
                                    <div className="bg-slate-800 rounded-2xl border border-slate-700 overflow-hidden shadow-2xl">
                                        <div className="h-32 bg-gradient-to-r from-blue-600 to-purple-600 relative">
                                            <div className="absolute -bottom-12 left-8 w-24 h-24 rounded-full bg-slate-800 p-1">
                                                <div className="w-full h-full rounded-full bg-slate-700 flex items-center justify-center text-4xl">
                                                    🛡️
                                                </div>
                                            </div>
                                        </div>
                                        <div className="pt-16 pb-8 px-8">
                                            <h2 className="text-2xl font-bold text-white">Validator Operator</h2>
                                            <p className="text-slate-400">admin@valiguard.ai</p>
                                            <div className="flex gap-2 mt-4">
                                                <span className="px-3 py-1 rounded-full bg-green-500/10 text-green-400 text-xs border border-green-500/20">Active Validator</span>
                                                <span className="px-3 py-1 rounded-full bg-blue-500/10 text-blue-400 text-xs border border-blue-500/20">QIE Network</span>
                                            </div>

                                            <div className="mt-6 border-t border-slate-700 pt-6 space-y-3">
                                                <div className="flex justify-between text-sm">
                                                    <span className="text-slate-400">Connected Wallet</span>
                                                    <span className="font-mono text-slate-200">
                                                        {walletAddress ? `${walletAddress.substring(0, 12)}...${walletAddress.slice(-6)}` : 'Not connected'}
                                                    </span>
                                                </div>
                                                <div className="flex justify-between text-sm">
                                                    <span className="text-slate-400">Auth Token Status</span>
                                                    <span className="text-emerald-400 font-medium">
                                                        {isAuthed ? 'JWT Authenticated (UC-01)' : 'Unauthenticated'}
                                                    </span>
                                                </div>
                                                <div className="flex justify-between text-sm">
                                                    <span className="text-slate-400">Operator Privileges</span>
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
                </div>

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
                                    className={`pointer-events-auto ${style.bg} ${style.border} bg-slate-900/95 backdrop-blur-md border rounded-xl p-3.5 shadow-2xl flex items-start gap-3`}
                                >
                                    <Icon className={`${style.text} w-4 h-4 mt-0.5 shrink-0`} />
                                    <div className="min-w-0 flex-1">
                                        <div className="flex items-center justify-between gap-2">
                                            <span className={`text-xs font-bold uppercase ${style.text}`}>{style.label} Alert</span>
                                            <button
                                                type="button"
                                                onClick={() => setToastAlerts(prev => prev.filter(t => t._toastKey !== toast._toastKey))}
                                                className="text-slate-400 hover:text-white"
                                                aria-label="Dismiss notification"
                                            >
                                                <X className="w-3.5 h-3.5" />
                                            </button>
                                        </div>
                                        <p className="text-xs text-slate-200 mt-1 line-clamp-2">{toast.reason || toast.message || 'Security alert triggered'}</p>
                                        <div className="mt-2 flex items-center gap-2">
                                            <button
                                                type="button"
                                                onClick={() => {
                                                    setActiveSection('alerts');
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
                                                    Mark Resolved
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
                Page <span className="font-semibold text-white">{currentPage}</span> of <span className="font-semibold text-white">{totalPages}</span>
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
                        className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${p === currentPage
                            ? 'bg-blue-600 text-white shadow'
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

function MetricCard({ label, value, icon: Icon, color, description }) {
    const colors = {
        blue: 'text-blue-400 bg-blue-400/10',
        red: 'text-red-400 bg-red-400/10',
        green: 'text-green-400 bg-green-400/10',
        purple: 'text-purple-400 bg-purple-400/10',
    };

    return (
        <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700 hover:border-slate-600 transition-all hover:translate-y-[-2px] hover:shadow-lg">
            <div className="flex justify-between items-start mb-4">
                <div>
                    <p className="text-slate-400 text-sm font-medium">{label}</p>
                    <h3 className="text-3xl font-bold text-white mt-1">{value}</h3>
                    {description && <p className="text-xs text-slate-400 mt-2">{description}</p>}
                </div>
                <div className={`p-3 rounded-xl ${colors[color]}`}>
                    <Icon className="w-6 h-6" />
                </div>
            </div>
            <div className={`w-full h-1 rounded-full ${color === 'red' ? 'bg-red-500/40' : color === 'green' ? 'bg-emerald-500/40' : color === 'purple' ? 'bg-purple-500/40' : 'bg-blue-500/40'}`}></div>
        </div>
    );
}