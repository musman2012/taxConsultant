import { NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import LanguageToggle from './LanguageToggle';
import {
  LayoutDashboard, Users, Briefcase, FileText, CreditCard,
  Repeat, ClipboardList, BarChart3, Settings, UserCog, LogOut,
} from 'lucide-react';

const navKeys = [
  { to: '/', icon: LayoutDashboard, labelKey: 'nav.dashboard' },
  { to: '/clients', icon: Users, labelKey: 'nav.clients' },
  { to: '/services', icon: Briefcase, labelKey: 'nav.services' },
  { to: '/invoices', icon: FileText, labelKey: 'nav.invoices' },
  { to: '/payments', icon: CreditCard, labelKey: 'nav.payments' },
  { to: '/recurring', icon: Repeat, labelKey: 'nav.recurring' },
  { to: '/work-items', icon: ClipboardList, labelKey: 'nav.workItems' },
  { to: '/reports', icon: BarChart3, labelKey: 'nav.reports' },
  { to: '/settings', icon: Settings, labelKey: 'nav.settings' },
] as const;

export default function Layout() {
  const { user, logout, isAdmin } = useAuth();
  const { t } = useLanguage();

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <h1>{t('app.name')}</h1>
          <span>{t('app.subtitle')}</span>
        </div>
        <nav className="sidebar-nav">
          {navKeys.map(({ to, icon: Icon, labelKey }) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Icon size={18} />
              {t(labelKey)}
            </NavLink>
          ))}
          {isAdmin && (
            <NavLink to="/users" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <UserCog size={18} />
              {t('nav.users')}
            </NavLink>
          )}
        </nav>
        <div className="sidebar-footer">
          <LanguageToggle variant="sidebar" />
          <div className="user-info">
            <strong>{user?.full_name}</strong>
            <span>{t(`role.${user?.role}`)}</span>
          </div>
          <button className="btn btn-ghost" onClick={logout}>
            <LogOut size={16} /> {t('common.logout')}
          </button>
        </div>
      </aside>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
