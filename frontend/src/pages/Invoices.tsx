import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { formatEuro, formatDate, statusLabel } from '../utils/format';
import PageHeader from '../components/PageHeader';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { Invoice, Client, Service, Paginated, LineItem } from '../types';
import { Plus, Download, Send, Copy } from 'lucide-react';

const STATUS_KEYS = ['draft', 'sent', 'partially_paid', 'paid', 'overdue', 'cancelled', 'refunded'];

export default function Invoices() {
  const { canEdit } = useAuth();
  const { t, language } = useLanguage();
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [clients, setClients] = useState<Client[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [form, setForm] = useState({ client_id: 0, notes: '', line_items: [{ description: '', quantity: 1, unit_price: 0, vat_rate: 19 }] as LineItem[] });

  const load = () => {
    const params = new URLSearchParams({ page_size: '100' });
    if (statusFilter) params.set('status', statusFilter);
    api.get<Paginated<Invoice>>(`/invoices/?${params}`).then((r) => setInvoices(r.items));
  };

  useEffect(() => {
    load();
    api.get<Paginated<Client>>('/clients/?page_size=100&is_active=true').then((r) => setClients(r.items));
    api.get<Paginated<Service>>('/services/?is_active=true&page_size=100').then((r) => setServices(r.items));
  }, [statusFilter]);

  const save = async () => {
    setFormError('');
    setSaving(true);
    try {
      await api.post('/invoices/', form);
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : t('common.save'));
    } finally {
      setSaving(false);
    }
  };

  const showNotice = (type: 'success' | 'error', text: string) => {
    setNotice({ type, text });
    setTimeout(() => setNotice(null), 5000);
  };

  const send = async (id: number) => {
    try {
      const res = await api.post<{ message: string }>(`/invoices/${id}/send`, {});
      showNotice('success', res.message || t('invoices.sendSuccess'));
      load();
    } catch (err) {
      showNotice('error', err instanceof Error ? err.message : t('invoices.sendFailed'));
    }
  };
  const finalize = async (id: number) => {
    try {
      await api.post(`/invoices/${id}/finalize`, {});
      load();
    } catch (err) {
      showNotice('error', err instanceof Error ? err.message : t('common.save'));
    }
  };
  const duplicate = async (id: number) => { await api.post(`/invoices/${id}/duplicate`, {}); load(); };
  const cancel = async (id: number) => { if (confirm(t('invoices.confirmCancel'))) { await api.post(`/invoices/${id}/cancel`, {}); load(); } };
  const downloadPdf = async (id: number, num?: string) => {
    try {
      await api.download(`/invoices/${id}/pdf`, `Rechnung_${num || id}.pdf`);
    } catch (err) {
      showNotice('error', err instanceof Error ? err.message : t('invoices.pdfFailed'));
    }
  };
  const sendReminder = async (id: number, level: string) => {
    try {
      const res = await api.post<{ message: string }>(`/invoices/${id}/reminder`, { level });
      showNotice('success', res.message || t('invoices.reminderSuccess'));
      load();
    } catch (err) {
      showNotice('error', err instanceof Error ? err.message : t('invoices.reminderFailed'));
    }
  };

  const addLine = () => setForm({ ...form, line_items: [...form.line_items, { description: '', quantity: 1, unit_price: 0, vat_rate: 19 }] });
  const updateLine = (i: number, field: string, value: string | number) => {
    const items = [...form.line_items];
    (items[i] as unknown as Record<string, unknown>)[field] = value;
    if (field === 'service_id' && value) {
      const svc = services.find((s) => s.id === +value);
      if (svc) { items[i].description = svc.name; items[i].unit_price = svc.default_price; items[i].vat_rate = svc.vat_rate; }
    }
    setForm({ ...form, line_items: items });
  };

  return (
    <div>
      <PageHeader title={t('invoices.title')} subtitle={t('invoices.subtitle')}
        actions={canEdit && <button className="btn btn-primary" onClick={() => setShowForm(true)}><Plus size={16} /> {t('invoices.new')}</button>} />

      {notice && (
        <div className={`notice notice-${notice.type}`}>{notice.text}</div>
      )}

      <div className="filters-bar">
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">{t('common.allStatus')}</option>
          {STATUS_KEYS.map((k) => <option key={k} value={k}>{statusLabel(k, language)}</option>)}
        </select>
      </div>

      <div className="card">
        <table className="data-table">
          <thead>
            <tr><th>{t('common.number')}</th><th>{t('common.client')}</th><th>{t('common.date')}</th><th>{t('common.due')}</th><th>{t('common.gross')}</th><th>{t('common.paid')}</th><th>{t('common.status')}</th><th></th></tr>
          </thead>
          <tbody>
            {invoices.map((inv) => (
              <tr key={inv.id}>
                <td><strong>{inv.invoice_number || t('common.draft')}</strong></td>
                <td>{inv.client_name}</td>
                <td>{formatDate(inv.invoice_date, language)}</td>
                <td>{formatDate(inv.due_date, language)}</td>
                <td>{formatEuro(inv.gross_amount, language)}</td>
                <td>{formatEuro(inv.amount_paid, language)}</td>
                <td><StatusBadge status={inv.status} /></td>
                <td className="actions">
                  <button className="btn btn-sm" onClick={() => downloadPdf(inv.id, inv.invoice_number)} title="PDF"><Download size={14} /></button>
                  {canEdit && inv.status === 'draft' && <button className="btn btn-sm btn-primary" onClick={() => finalize(inv.id)}>{t('common.finalize')}</button>}
                  {canEdit && <button className="btn btn-sm" onClick={() => send(inv.id)} title={t('invoices.send')}><Send size={14} /></button>}
                  {canEdit && <button className="btn btn-sm" onClick={() => duplicate(inv.id)} title={t('invoices.duplicate')}><Copy size={14} /></button>}
                  {inv.status === 'overdue' && !inv.reminder_paused && (
                    <button className="btn btn-sm btn-warning" onClick={() => sendReminder(inv.id, 'first')}>{t('common.remind')}</button>
                  )}
                  {canEdit && inv.status !== 'cancelled' && inv.status !== 'paid' && (
                    <button className="btn btn-sm btn-danger" onClick={() => cancel(inv.id)}>{t('common.cancelInvoice')}</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <div className="modal modal-lg" onClick={(e) => e.stopPropagation()}>
            <h3>{t('invoices.newTitle')}</h3>
            <div className="form-group">
              <label>{t('common.client')}</label>
              <select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: +e.target.value })}>
                <option value={0}>{t('common.select')}</option>
                {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <h4>{t('common.positions')}</h4>
            {form.line_items.map((li, i) => (
              <div key={i} className="line-item-row">
                <select value={li.service_id || ''} onChange={(e) => updateLine(i, 'service_id', e.target.value)}>
                  <option value="">{t('common.service')}...</option>
                  {services.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
                <input placeholder={t('common.description')} value={li.description} onChange={(e) => updateLine(i, 'description', e.target.value)} />
                <input type="number" placeholder={t('common.quantity')} value={li.quantity} onChange={(e) => updateLine(i, 'quantity', +e.target.value)} style={{ width: 70 }} />
                <input type="number" placeholder={t('common.price')} value={li.unit_price} onChange={(e) => updateLine(i, 'unit_price', +e.target.value)} style={{ width: 90 }} />
                <input type="number" placeholder={t('common.vat')} value={li.vat_rate} onChange={(e) => updateLine(i, 'vat_rate', +e.target.value)} style={{ width: 60 }} />
              </div>
            ))}
            <button className="btn btn-sm" onClick={addLine}>{t('common.addLine')}</button>
            <div className="form-group" style={{ marginTop: 16 }}>
              <label>{t('common.notes')}</label>
              <textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            </div>
            {formError && <div className="error-msg">{formError}</div>}
            <div className="modal-actions">
              <button className="btn" onClick={() => setShowForm(false)}>{t('common.cancel')}</button>
              <button className="btn btn-primary" onClick={save} disabled={!form.client_id || saving}>{saving ? t('common.loading') : t('common.create')}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
