import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Footer } from '../components/Footer';
import { Navbar } from '../components/Navbar';
import { Sidebar } from '../components/Sidebar';
import { useLanguage, translations } from '../context/LanguageContext';
import type { SidebarNavItem } from '../components/Sidebar';
export function CitizenLayout() {
    const { language, setLanguage } = useLanguage();
    const t = translations[language];
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const citizenNavItems: SidebarNavItem[] = [
        { to: '/citizen/dashboard', label: t.dashboard, icon: 'bi-speedometer2' },
        { to: '/citizen/services', label: t.services, icon: 'bi-grid-1x2' },
        { to: '/citizen/apply', label: t.apply, icon: 'bi-file-earmark-plus' },
        { to: '/citizen/track', label: t.track, icon: 'bi-signpost-split' },
        { to: '/citizen/assistant', label: t.assistant, icon: 'bi-chat-dots' },
        { to: '/citizen/wallet', label: language === 'hi' ? 'दस्तावेज़ वॉलेट' : 'Document wallet', icon: 'bi-folder-check' },
    ];
    return (<div className="min-vh-100 d-flex flex-column">
        <Navbar portalTitle={t.portal} onToggleSidebar={() => setSidebarOpen((prev) => !prev)}/>
        <div className="js-shell">
            <Sidebar
                items={citizenNavItems}
                sectionLabel={t.nav}
                isOpen={sidebarOpen}
                onClose={() => setSidebarOpen(false)}
            />
            <main className="js-main-content">
                <div className="d-flex justify-content-end px-3 pt-2">
                    <label
                        htmlFor="portal-language"
                        className="visually-hidden"
                    >Language</label>
                    <select
                        id="portal-language"
                        className="form-select form-select-sm"
                        style={{ maxWidth: 150 }}
                        value={language}
                        onChange={e => setLanguage(e.target.value as 'en' | 'hi')}
                        aria-label="Choose portal language"
                    >
                        <option value="en">English</option>
                        <option value="hi">हिन्दी</option>
                    </select>
                </div>
                <a
                    className="visually-hidden-focusable p-2"
                    href="#main-content"
                >Skip to content</a>
                <div
                    id="main-content"
                    tabIndex={-1}
                    className="js-page-body container-fluid"
                    style={{ maxWidth: 1320 }}
                >
                    <Outlet />
                </div>
                <Footer />
            </main>
        </div>
    </div>);
}
