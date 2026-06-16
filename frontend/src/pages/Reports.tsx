import { useEffect, useState, useMemo } from 'react';
import { api } from '../api/client';
import { formatEuro } from '../utils/format';
import PageHeader from '../components/PageHeader';
import { useLanguage } from '../context/LanguageContext';
import { Download } from 'lucide-react';

type ReportRow = Record<string, string | number>;

export default function Reports() {
  const { t, language } = useLanguage();
  const [activeReport, setActiveReport] = useState('outstanding');
  const [data, setData] = useState<ReportRow[]>([]);

  const reports = useMemo(() => [
    { id: 'outstanding', labelKey: 'reports.outstanding', endpoint: '/reports/outstanding' },
    { id: 'overdue', labelKey: 'reports.overdue', endpoint: '/reports/overdue' },
    { id: 'revenue-by-client', labelKey: 'reports.revenueByClient', endpoint: '/reports/revenue-by-client' },
    { id: 'revenue-by-service', labelKey: 'reports.revenueByService', endpoint: '/reports/revenue-by-service' },
    { id: 'unbilled-work', labelKey: 'reports.unbilledWork', endpoint: '/reports/unbilled-work' },
    { id: 'vat-summary', labelKey: 'reports.vatSummary', endpoint: '/reports/vat-summary' },
    { id: 'recurring-forecast', labelKey: 'reports.recurringForecast', endpoint: '/reports/recurring-forecast' },
    { id: 'monthly-revenue', labelKey: 'reports.monthlyRevenue', endpoint: '/reports/monthly-revenue' },
  ], []);

  useEffect(() => {
    const report = reports.find((r) => r.id === activeReport);
    if (report) api.get<ReportRow[] | ReportRow>(report.endpoint).then((d) => setData(Array.isArray(d) ? d : [d]));
  }, [activeReport, reports]);

  const exportCsv = () => {
    window.open(`/api/reports/export/csv/${activeReport}`, '_blank');
  };

  const formatValue = (key: string, val: string | number) => {
    if (typeof val === 'number' && (key.includes('amount') || key.includes('revenue') || key.includes('net') || key.includes('vat') || key.includes('outstanding') || key.includes('gross') || key.includes('paid'))) {
      return formatEuro(val, language);
    }
    return String(val);
  };

  const columns = data.length > 0 ? Object.keys(data[0]) : [];

  return (
    <div>
      <PageHeader title={t('reports.title')} subtitle={t('reports.subtitle')}
        actions={<button className="btn" onClick={exportCsv}><Download size={16} /> {t('reports.exportCsv')}</button>} />

      <div className="report-tabs">
        {reports.map((r) => (
          <button key={r.id} className={`tab ${activeReport === r.id ? 'active' : ''}`} onClick={() => setActiveReport(r.id)}>
            {t(r.labelKey)}
          </button>
        ))}
      </div>

      <div className="card">
        {data.length === 0 ? (
          <p className="empty">{t('common.noData')}</p>
        ) : (
          <table className="data-table">
            <thead><tr>{columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
            <tbody>
              {data.map((row, i) => (
                <tr key={i}>{columns.map((c) => <td key={c}>{formatValue(c, row[c])}</td>)}</tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
