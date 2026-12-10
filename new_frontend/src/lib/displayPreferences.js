const themeKey = 'valiguard_theme';
const sidebarKey = 'valiguard_desktop_sidebar';

// Run in the document head so the first paint also uses the saved preferences.
export const displayPreferencesScript = `
    try {
        const root = document.documentElement;
        root.dataset.theme = localStorage.getItem('${themeKey}') === 'light' ? 'light' : 'dark';
        const sidebar = localStorage.getItem('${sidebarKey}');
        root.dataset.sidebar = sidebar === 'collapsed' || sidebar === 'hidden' ? 'collapsed' : 'shown';
    } catch {}
`;

export function subscribeToDisplayPreferences(notify) {
    document.addEventListener('valiguard-display-change', notify);
    return () => document.removeEventListener('valiguard-display-change', notify);
}

export const getTheme = () => document.documentElement.dataset.theme;
export const getSidebar = () => document.documentElement.dataset.sidebar;

function savePreference(attribute, key, value) {
    document.documentElement.dataset[attribute] = value;
    try {
        localStorage.setItem(key, value);
    } catch {
        // Keep the preference for this page when browser storage is unavailable.
    }
    document.dispatchEvent(new Event('valiguard-display-change'));
}

export function toggleTheme() {
    savePreference('theme', themeKey, getTheme() === 'dark' ? 'light' : 'dark');
}

export function toggleDesktopSidebar() {
    savePreference('sidebar', sidebarKey, getSidebar() === 'shown' ? 'collapsed' : 'shown');
}
