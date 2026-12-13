"use client";

import Link from 'next/link';
import { useState } from 'react';
import { ArrowLeft, Copy, Mail } from 'lucide-react';
import { Brand } from '../../components/ConsoleNavigation';

const supportEmail = process.env.NEXT_PUBLIC_SUPPORT_EMAIL;

export default function ContactPage() {
    const [feedback, setFeedback] = useState('');
    async function prepareRequest(event) {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const body = form.get('message') + '\n\nReply to ' + form.get('email');
        if (supportEmail) {
            window.location.href = 'mailto:' + encodeURIComponent(supportEmail) + '?subject=ValiGuard%20support&body=' + encodeURIComponent(body);
            return;
        }
        try {
            await navigator.clipboard.writeText(body);
            setFeedback('Copied. Paste the request into your support channel.');
        } catch {
            setFeedback('Select and copy the message manually. Clipboard access is unavailable.');
        }
    }
    return <div className="contact-page"><header><Link href="/" aria-label="ValiGuard overview"><Brand /></Link></header>
        <main id="main-content" className="contact-main" tabIndex={-1}>
            <Link href="/" className="contact-back"><ArrowLeft size={16} />Back to overview</Link>
            <h1>Contact support</h1><p>{supportEmail ? 'Prepare an email for the ValiGuard team.' : 'Prepare a request to share with your ValiGuard project team.'}</p>
            <form className="contact-form panel" onSubmit={prepareRequest} onChange={() => setFeedback('')}>
                <label htmlFor="email">Reply email</label><input id="email" name="email" type="email" autoComplete="email" placeholder="you@example.com" required />
                <label htmlFor="message">Message</label><textarea id="message" name="message" rows={6} required placeholder="What were you trying to do?" />
                <button className="wallet-button">{supportEmail ? <Mail size={16} /> : <Copy size={16} />}{supportEmail ? 'Open email draft' : 'Copy support request'}</button>
                <p role="status">{feedback}</p>
            </form>
        </main></div>;
}
