import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { formatEuro, formatDate, paymentMethodLabel } from '../utils/format';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { Payment, Invoice, Paginated } from '../types';
import { Plus } from 'lucide-react';

const PAYMENT_METHODS = ['bank_transfer', 'cash', 'card', 'sepa', 'other'];

export default function Payments() {
  const { canEdit } = useAuth();
  const { t, language } = useLanguage();
  const [payments, setPayments] = useState<Payment[]>([]);
  const [openInvoices, setOpenInvoices] = useState<Invoice[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ invoice_id: 0, amount: 0, payment_method: 'bank_transfer', reference: '', payment_date: new Date().toISOString().split('T')[0] });

  const load = () => api.get<Paginated<Payment>>('/payments/?page_size=100').then((r) => setPayments(r.items));

  useEffect(() => {
    load();
    api.get<Paginated<Invoice>>('/invoices/?page_size=100').then((r) =>
      setOpenInvoices(r.items.filter((i) => ['sent', 'partially_paid', 'overdue'].includes(i.status)))
    );
  }, []);

  const save = async () => {
    await api.post('/payments/', form);
    setShowForm(false);
    load();
  };

  return (
    <div>
      <PageHeader title={t('payments.title')} subtitle={t('payments.subtitle')}
        actions={canEdit && <button className="btn btn-primary" onClick={() => setShowForm(true)}><Plus size={16} /> {t('payments.new')}</button>} />
      <div className="card">
        <table className="data-table">
          <thead><tr><th>{t('common.date')}</th><th>{t('common.invoice')}</th><th>{t('common.client')}</th><th>{t('common.amount')}</th><th>{t('common.method')}</th><th>{t('common.reference')}</th></tr></thead>
          <tbody>
            {payments.map((p) => (
              <tr key={p.id}>
                <td>{formatDate(p.payment_date, language)}</td>
                <td>{p.invoice_number}</td>
                <td>{p.client_name}</td>
                <td><strong>{formatEuro(p.amount, language)}</strong></td>
                <td>{paymentMethodLabel(p.payment_method, language)}</td>
                <td>{p.reference}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>{t('payments.newTitle')}</h3>
            <div className="form-grid">
              <div className="form-group full">
                <label>{t('common.invoice')}</label>
                <select value={form.invoice_id} onChange={(e) => {
                  const inv = openInvoices.find((i) => i.id === +e.target.value);
                  setForm({ ...form, invoice_id: +e.target.value, amount: inv ? inv.gross_amount - inv.amount_paid : 0 });
                }}>
                  <option value={0}>{t('common.select')}</option>
                  {openInvoices.map((i) => (
                    <option key={i.id} value={i.id}>{i.invoice_number || t('common.draft')} – {i.client_name} ({formatEuro(i.gross_amount - i.amount_paid, language)} {t('payments.openAmount')})</option>
                  ))}
                </select>
              </div>
              <div className="form-group"><label>{t('common.amount')} (€)</label><input type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: +e.target.value })} /></div>
              <div className="form-group"><label>{t('common.date')}</label><input type="date" value={form.payment_date} onChange={(e) => setForm({ ...form, payment_date: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.method')}</label>
                <select value={form.payment_method} onChange={(e) => setForm({ ...form, payment_method: e.target.value })}>
                  {PAYMENT_METHODS.map((k) => <option key={k} value={k}>{paymentMethodLabel(k, language)}</option>)}
                </select>
              </div>
              <div className="form-group full"><label>{t('common.reference')}</label><input value={form.reference} onChange={(e) => setForm({ ...form, reference: e.target.value })} /></div>
            </div>
            <div className="modal-actions">
              <button className="btn" onClick={() => setShowForm(false)}>{t('common.cancel')}</button>
              <button className="btn btn-primary" onClick={save} disabled={!form.invoice_id}>{t('common.save')}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
