import "./globals.css";
import { displayPreferencesScript } from '../lib/displayPreferences';

export const metadata = {
    title: "ValiGuard | QIE validator console",
    description: "Monitor QIE bridge activity, validator health and transaction risk.",
};

export default function RootLayout({ children }) {
    return <html lang="en" data-theme="dark" data-sidebar="shown" suppressHydrationWarning>
        <head><script dangerouslySetInnerHTML={{ __html: displayPreferencesScript }} /></head>
        <body><a className="skip" href="#main-content">Skip to content</a>{children}</body>
    </html>;
}
