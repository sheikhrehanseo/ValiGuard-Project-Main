"use client";

import Link from 'next/link';
import { Activity, ArrowLeftRight, Bell, ChartNoAxesCombined, ChevronRight, Cpu, Layers3, LifeBuoy, Menu, Moon, Network, Newspaper, PanelLeftClose, PanelLeftOpen, ShieldCheck, Sun, UserRound } from 'lucide-react';
import { useEffect, useRef, useSyncExternalStore } from 'react';
import WalletConnect from './WalletConnect';
import { getSidebar, subscribeToDisplayPreferences, toggleDesktopSidebar, toggleTheme } from '../lib/displayPreferences';

export const sections = {
    dashboard: { label: 'Overview', title: 'Network overview', description: 'Bridge activity, validator health and transaction risk.', icon: Activity },
    transactions: { label: 'Transactions', title: 'Transactions', description: 'Inspect recent transfers, execution status and risk scores.', icon: ArrowLeftRight },
    analytics: { label: 'Analytics', title: 'Network analytics', description: 'Explore traffic history and settled bridge liquidity.', icon: ChartNoAxesCombined },
    validators: { label: 'Validators', title: 'Validators', description: 'Inspect voting power, uptime and node participation.', icon: Network },
    news: { label: 'QIE news', title: 'QIE news', description: 'Notes on the network, its validators and the anomaly model.', icon: Newspaper },
    alerts: { label: 'Alerts', title: 'Security alerts', description: 'Review detections, filter alert history and resolve incidents.', icon: Bell },
    profile: { label: 'Profile', title: 'Operator profile', description: 'Wallet identity and permissions for this session.', icon: UserRound },
};

export function Brand() {
    return <span className="brand"><ShieldCheck aria-hidden="true" /><span>ValiGuard</span></span>;
}

export default function ConsoleNavigation({ active, navigate, open, setOpen, theme, height, sync, demo, onConnect, alertCount }) {
    const drawer = useRef(null);
    const expanded = useSyncExternalStore(subscribeToDisplayPreferences, getSidebar, () => 'shown') === 'shown';
    const toggleLabel = expanded ? 'Collapse sidebar' : 'Expand sidebar';
    const darkMode = theme === 'dark';
    const ThemeIcon = darkMode ? Sun : Moon;
    useEffect(() => {
        if (!open) return;
        const previous = document.activeElement;
        drawer.current?.querySelector('button')?.focus();
        function handleKey(event) {
            if (event.key === 'Escape') setOpen(false);
            if (event.key !== 'Tab') return;
            const items = Array.from(drawer.current.querySelectorAll('button, a[href]')).filter(item => item.offsetParent !== null);
            if (event.shiftKey && document.activeElement === items[0]) {
                event.preventDefault();
                items.at(-1)?.focus();
            } else if (!event.shiftKey && document.activeElement === items.at(-1)) {
                event.preventDefault();
                items[0]?.focus();
            }
        }
        const desktop = window.matchMedia('(min-width: 768px)');
        function onResize() { if (desktop.matches) setOpen(false); }
        desktop.addEventListener('change', onResize);
        document.addEventListener('keydown', handleKey);
        return () => {
            desktop.removeEventListener('change', onResize);
            document.removeEventListener('keydown', handleKey);
            previous?.focus();
        };
    }, [open, setOpen]);

    function go(id) { setOpen(false); navigate(id); }
    function navItem(id) {
        const { label, icon: Icon } = sections[id];
        const hasAlerts = id === 'alerts' && alertCount > 0;
        return <button key={id} className="nav-item" aria-label={label} title={label}
            aria-describedby={hasAlerts ? 'nav-alert-count' : undefined} aria-current={id === active ? 'page' : undefined} onClick={() => go(id)}>
            <Icon aria-hidden="true" /><span>{label}</span>
            {hasAlerts && <small id="nav-alert-count">{alertCount}</small>}
        </button>;
    }
    return <>
        {open && <div className="drawer-backdrop" onClick={() => setOpen(false)} />}
        <aside id="navigation" ref={drawer} className={'rail' + (open ? ' opened' : '')}
            role={open ? 'dialog' : undefined} aria-modal={open || undefined} aria-label="Workspace navigation">
            <div className="rail-brand">
                <Brand />
                <button className="mobile-control" aria-label="Close navigation" onClick={() => setOpen(false)}><PanelLeftClose /></button>
                <button type="button" className="desktop-control" aria-label={toggleLabel} title={toggleLabel}
                    aria-expanded={expanded} aria-controls="navigation" onClick={toggleDesktopSidebar}>
                    {expanded ? <PanelLeftClose aria-hidden="true" /> : <PanelLeftOpen aria-hidden="true" />}
                </button>
            </div>
            <div className="network-id"><span className="network-icon"><Layers3 /></span><div><strong>QIE network</strong><small>Validator workspace</small></div></div>
            <nav aria-label="Monitoring"><p className="rail-label">Monitoring</p>
                {['dashboard', 'transactions', 'analytics', 'validators', 'news', 'alerts'].map(navItem)}
            </nav>
            <div className="rail-bottom">
                <div className="node-readout"><div><Cpu /><span>QIE node</span></div><strong>{height == null ? '—' : '#' + height.toLocaleString()}</strong>
                    <small><i className={'status-dot ' + sync.dot} />{sync.label}</small></div>
                <button className="nav-item" type="button" role="switch" aria-label="Dark mode" aria-checked={darkMode}
                    title={darkMode ? 'Switch to light mode' : 'Switch to dark mode'} onClick={toggleTheme}>
                    <ThemeIcon aria-hidden="true" /><span>Dark mode</span><span className="theme-switch" aria-hidden="true" />
                </button>
                {navItem('profile')}<Link className="nav-item" href="/contact" aria-label="Contact support" title="Contact support">
                    <LifeBuoy aria-hidden="true" /><span>Contact support</span>
                </Link>
            </div>
        </aside>
        <header className="topbar">
            <button className="mobile-control" aria-label="Open navigation" aria-expanded={open} aria-controls="navigation" onClick={() => setOpen(true)}><Menu /></button>
            <div className="crumb"><Layers3 /><span>Workspace</span><ChevronRight /><strong>{sections[active].label}</strong></div>
            <span className="mobile-brand">ValiGuard</span>
            <div className="session"><span className="source-mode">{demo ? 'Demo data' : 'Live mode'}</span><WalletConnect onConnect={onConnect} /></div>
        </header>
    </>;
}
