import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import { formatEuro, formatDate } from '../utils/format';
import PageHeader from '../components/PageHeader';
import { useLanguage } from '../context/LanguageContext';
import type { DashboardData } from '../types';
import { TrendingUp, AlertTriangle, Clock, FileWarning } from 'lucide-react';

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const { t, language } = useLanguage();

  useEffect(() => {
    api.get<DashboardData>('/dashboard/').then(setData);
  }, []);

  if (!data) return <div className="loading">{t('common.loading')}</div>;

  const { stats, top_clients, late_payers, upcoming_recurring } = data;

  const cards = [
    { label: t('dashboard.invoicedMonth'), value: formatEuro(stats.invoiced_this_month, language), icon: TrendingUp, color: 'card-blue' },
    { label: t('dashboard.paidMonth'), value: formatEuro(stats.paid_this_month, language), icon: TrendingUp, color: 'card-green' },
    { label: t('dashboard.overdueAmount'), value: formatEuro(stats.overdue_amount, language), icon: AlertTriangle, color: 'card-red' },
    { label: t('dashboard.unpaidInvoices'), value: stats.unpaid_invoices_count, icon: FileWarning, color: 'card-yellow' },
    { label: t('dashboard.overdueInvoices'), value: stats.overdue_invoices_count, icon: AlertTriangle, color: 'card-red' },
    { label: t('dashboard.unbilled'), value: `${formatEuro(stats.unbilled_work_amount, language)} (${stats.unbilled_work_count})`, icon: Clock, color: 'card-purple' },
  ];

  return (
    <div>
      <PageHeader title={t('nav.dashboard')} subtitle={t('dashboard.subtitle')} />
      <div className="stats-grid">
        {cards.map((c) => (
          <div key={c.label} className={`stat-card ${c.color}`}>
            <c.icon size={24} />
            <div>
              <span className="stat-label">{c.label}</span>
              <span className="stat-value">{c.value}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="dashboard-grid">
        <div className="card">
          <h3>{t('dashboard.topClients')}</h3>
          <table className="data-table">
            <thead><tr><th>{t('common.client')}</th><th>{t('common.revenue')}</th></tr></thead>
            <tbody>
              {top_clients.map((c) => (
                <tr key={c.client_id}>
                  <td><Link to={`/clients`}>{c.client_name}</Link></td>
                  <td>{formatEuro(c.revenue, language)}</td>
                </tr>
              ))}
              {top_clients.length === 0 && <tr><td colSpan={2} className="empty">{t('common.noData')}</td></tr>}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3>{t('dashboard.latePayers')}</h3>
          <table className="data-table">
            <thead><tr><th>{t('common.client')}</th><th>{t('common.overdue')}</th></tr></thead>
            <tbody>
              {late_payers.map((c) => (
                <tr key={c.client_id}>
                  <td>{c.client_name}</td>
                  <td><span className="badge badge-red">{c.overdue_count}</span></td>
                </tr>
              ))}
              {late_payers.length === 0 && <tr><td colSpan={2} className="empty">{t('common.noData')}</td></tr>}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3>{t('dashboard.upcomingRecurring')}</h3>
          <table className="data-table">
            <thead><tr><th>{t('common.client')}</th><th>{t('common.date')}</th><th>{t('common.amount')}</th></tr></thead>
            <tbody>
              {upcoming_recurring.map((r) => (
                <tr key={r.id}>
                  <td>{r.client_name}</td>
                  <td>{formatDate(r.next_date, language)}</td>
                  <td>{formatEuro(r.amount, language)}</td>
                </tr>
              ))}
              {upcoming_recurring.length === 0 && <tr><td colSpan={3} className="empty">{t('common.nonePending')}</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
