import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { formatEuro, formatDate, intervalLabel } from '../utils/format';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { RecurringInvoice, Client, Paginated } from '../types';
import { Plus } from 'lucide-react';

const INTERVALS = ['monthly', 'quarterly', 'yearly', 'custom'];

export default function Recurring() {
  const { canEdit } = useAuth();
  const { t, language } = useLanguage();
  const [items, setItems] = useState<RecurringInvoice[]>([]);
  const [clients, setClients] = useState<Client[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    client_id: 0, description: '', amount: 0, vat_rate: 19, interval: 'monthly',
    start_date: new Date().toISOString().split('T')[0], auto_send: false,
  });

  const load = () => api.get<Paginated<RecurringInvoice>>('/recurring/?page_size=100').then((r) => setItems(r.items));

  useEffect(() => {
    load();
    api.get<Paginated<Client>>('/clients/?page_size=100&is_active=true').then((r) => setClients(r.items));
  }, []);

  const save = async () => {
    await api.post('/recurring/', form);
    setShowForm(false);
    load();
  };

  return (
    <div>
      <PageHeader title={t('recurring.title')} subtitle={t('recurring.subtitle')}
        actions={canEdit && <button className="btn btn-primary" onClick={() => setShowForm(true)}><Plus size={16} /> {t('common.new')}</button>} />
      <div className="card">
        <table className="data-table">
          <thead><tr><th>{t('common.client')}</th><th>{t('common.description')}</th><th>{t('common.amount')}</th><th>{t('common.interval')}</th><th>{t('common.next')}</th><th>{t('recurring.autoSendCol')}</th><th>{t('common.status')}</th></tr></thead>
          <tbody>
            {items.map((r) => (
              <tr key={r.id}>
                <td>{r.client_name}</td>
                <td>{r.description}</td>
                <td>{formatEuro(r.amount, language)}</td>
                <td>{intervalLabel(r.interval, language)}</td>
                <td>{formatDate(r.next_invoice_date, language)}</td>
                <td>{r.auto_send ? t('common.yes') : t('common.no')}</td>
                <td><span className={`badge ${r.is_active ? 'badge-green' : 'badge-gray'}`}>{r.is_active ? t('common.active') : t('common.inactive')}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>{t('recurring.newTitle')}</h3>
            <div className="form-grid">
              <div className="form-group full"><label>{t('common.client')}</label>
                <select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: +e.target.value })}>
                  <option value={0}>{t('common.select')}</option>
                  {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div className="form-group full"><label>{t('common.description')}</label><input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.amount')} (€)</label><input type="number" value={form.amount} onChange={(e) => setForm({ ...form, amount: +e.target.value })} /></div>
              <div className="form-group"><label>{t('common.interval')}</label>
                <select value={form.interval} onChange={(e) => setForm({ ...form, interval: e.target.value })}>
                  {INTERVALS.map((k) => <option key={k} value={k}>{intervalLabel(k, language)}</option>)}
                </select>
              </div>
              <div className="form-group"><label>{t('common.startDate')}</label><input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} /></div>
              <div className="form-group"><label><input type="checkbox" checked={form.auto_send} onChange={(e) => setForm({ ...form, auto_send: e.target.checked })} /> {t('common.autoSend')}</label></div>
            </div>
            <div className="modal-actions">
              <button className="btn" onClick={() => setShowForm(false)}>{t('common.cancel')}</button>
              <button className="btn btn-primary" onClick={save}>{t('common.save')}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
