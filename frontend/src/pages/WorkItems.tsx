import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { formatEuro, formatDate } from '../utils/format';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { WorkItem, Client, Service, Paginated } from '../types';
import { Plus, FileText } from 'lucide-react';

export default function WorkItems() {
  const { canEdit } = useAuth();
  const { t, language } = useLanguage();
  const [items, setItems] = useState<WorkItem[]>([]);
  const [clients, setClients] = useState<Client[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [filter, setFilter] = useState('unbilled');
  const [selected, setSelected] = useState<number[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ client_id: 0, service_id: 0, description: '', time_spent_hours: 0, hourly_rate: 0, fixed_fee: 0, is_billable: true });

  const load = () => {
    const params = new URLSearchParams({ page_size: '100' });
    if (filter === 'unbilled') { params.set('is_invoiced', 'false'); params.set('is_billable', 'true'); }
    api.get<Paginated<WorkItem>>(`/work-items/?${params}`).then((r) => setItems(r.items));
  };

  useEffect(() => {
    load();
    api.get<Paginated<Client>>('/clients/?page_size=100&is_active=true').then((r) => setClients(r.items));
    api.get<Paginated<Service>>('/services/?page_size=100').then((r) => setServices(r.items));
  }, [filter]);

  const save = async () => {
    const payload = { ...form, service_id: form.service_id || undefined };
    if (form.fixed_fee) delete (payload as Record<string, unknown>).time_spent_hours;
    else delete (payload as Record<string, unknown>).fixed_fee;
    await api.post('/work-items/', payload);
    setShowForm(false);
    load();
  };

  const toggleSelect = (id: number) => {
    setSelected((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]);
  };

  const convertToInvoice = async () => {
    if (selected.length === 0) return;
    const clientId = items.find((i) => i.id === selected[0])?.client_id;
    if (!clientId) return;
    await api.post('/work-items/convert-to-invoice', { work_item_ids: selected, client_id: clientId });
    setSelected([]);
    load();
  };

  return (
    <div>
      <PageHeader title={t('workItems.title')} subtitle={t('workItems.subtitle')}
        actions={canEdit && (
          <>
            {selected.length > 0 && <button className="btn btn-primary" onClick={convertToInvoice}><FileText size={16} /> {t('workItems.convert')} ({selected.length})</button>}
            <button className="btn btn-primary" onClick={() => setShowForm(true)}><Plus size={16} /> {t('workItems.new')}</button>
          </>
        )} />

      <div className="filters-bar">
        <select value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="unbilled">{t('workItems.filterUnbilled')}</option>
          <option value="all">{t('workItems.filterAll')}</option>
        </select>
      </div>

      <div className="card">
        <table className="data-table">
          <thead>
            <tr><th></th><th>{t('common.date')}</th><th>{t('common.client')}</th><th>{t('common.service')}</th><th>{t('common.description')}</th><th>{t('common.staff')}</th><th>{t('common.amount')}</th><th>{t('common.status')}</th></tr>
          </thead>
          <tbody>
            {items.map((w) => (
              <tr key={w.id}>
                <td>{canEdit && !w.is_invoiced && <input type="checkbox" checked={selected.includes(w.id)} onChange={() => toggleSelect(w.id)} />}</td>
                <td>{formatDate(w.work_date, language)}</td>
                <td>{w.client_name}</td>
                <td>{w.service_name}</td>
                <td>{w.description}</td>
                <td>{w.staff_name}</td>
                <td>{formatEuro(w.amount || 0, language)}</td>
                <td><span className={`badge ${w.is_invoiced ? 'badge-green' : 'badge-yellow'}`}>{w.is_invoiced ? t('workItems.invoiced') : t('common.open')}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>{t('workItems.newTitle')}</h3>
            <div className="form-grid">
              <div className="form-group"><label>{t('common.client')}</label>
                <select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: +e.target.value })}>
                  <option value={0}>{t('common.select')}</option>
                  {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div className="form-group"><label>{t('common.service')}</label>
                <select value={form.service_id} onChange={(e) => {
                  const svc = services.find((s) => s.id === +e.target.value);
                  setForm({ ...form, service_id: +e.target.value, hourly_rate: svc?.default_price || 0 });
                }}>
                  <option value={0}>{t('common.select')}</option>
                  {services.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
              </div>
              <div className="form-group full"><label>{t('common.description')}</label><textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.hours')}</label><input type="number" step="0.25" value={form.time_spent_hours} onChange={(e) => setForm({ ...form, time_spent_hours: +e.target.value })} /></div>
              <div className="form-group"><label>{t('common.hourlyRate')}</label><input type="number" value={form.hourly_rate} onChange={(e) => setForm({ ...form, hourly_rate: +e.target.value })} /></div>
              <div className="form-group"><label>{t('common.fixedFee')}</label><input type="number" value={form.fixed_fee} onChange={(e) => setForm({ ...form, fixed_fee: +e.target.value })} /></div>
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
