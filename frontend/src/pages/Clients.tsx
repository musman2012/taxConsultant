import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { formatEuro, clientTypeLabel } from '../utils/format';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { Client, Paginated } from '../types';
import { Plus, Search } from 'lucide-react';

const CLIENT_TYPES = ['individual', 'freelancer', 'small_business', 'gmbh', 'ug', 'ag', 'other'];

const emptyClient: Partial<Client> = {
  name: '', client_type: 'small_business', default_payment_terms: 14,
  default_language: 'de', billing_frequency: 'one_time', is_active: true,
};

export default function Clients() {
  const { canEdit } = useAuth();
  const { t, language } = useLanguage();
  const [clients, setClients] = useState<Client[]>([]);
  const [search, setSearch] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<Partial<Client>>(emptyClient);
  const [editingId, setEditingId] = useState<number | null>(null);

  const load = () => {
    const params = new URLSearchParams({ page_size: '100' });
    if (search) params.set('search', search);
    api.get<Paginated<Client>>(`/clients/?${params}`).then((r) => setClients(r.items));
  };

  useEffect(() => { load(); }, [search]);

  const save = async () => {
    if (editingId) await api.put(`/clients/${editingId}`, form);
    else await api.post('/clients/', form);
    setShowForm(false);
    setForm(emptyClient);
    setEditingId(null);
    load();
  };

  const edit = (c: Client) => {
    setForm(c);
    setEditingId(c.id);
    setShowForm(true);
  };

  const archive = async (id: number) => {
    if (!confirm(t('clients.confirmArchive'))) return;
    await api.post(`/clients/${id}/archive`);
    load();
  };

  return (
    <div>
      <PageHeader
        title={t('clients.title')}
        subtitle={t('clients.subtitle')}
        actions={canEdit && (
          <button className="btn btn-primary" onClick={() => { setForm(emptyClient); setEditingId(null); setShowForm(true); }}>
            <Plus size={16} /> {t('clients.new')}
          </button>
        )}
      />

      <div className="filters-bar">
        <div className="search-input">
          <Search size={16} />
          <input placeholder={t('common.search')} value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
      </div>

      <div className="card">
        <table className="data-table">
          <thead>
            <tr>
              <th>{t('common.name')}</th><th>{t('common.contact')}</th><th>{t('common.type')}</th><th>{t('common.email')}</th>
              <th>{t('common.paymentTerms')}</th><th>{t('common.outstanding')}</th><th>{t('common.status')}</th><th></th>
            </tr>
          </thead>
          <tbody>
            {clients.map((c) => (
              <tr key={c.id}>
                <td><strong>{c.name}</strong>{c.client_code && <span className="text-muted"> ({c.client_code})</span>}</td>
                <td>{c.contact_person}</td>
                <td>{clientTypeLabel(c.client_type, language)}</td>
                <td>{c.email}</td>
                <td>{c.default_payment_terms} {t('common.days')}</td>
                <td>{formatEuro(c.outstanding_balance || 0, language)}</td>
                <td><span className={`badge ${c.is_active ? 'badge-green' : 'badge-gray'}`}>{c.is_active ? t('common.active') : t('common.inactive')}</span></td>
                <td className="actions">
                  {canEdit && <button className="btn btn-sm" onClick={() => edit(c)}>{t('common.edit')}</button>}
                  {canEdit && c.is_active && <button className="btn btn-sm btn-danger" onClick={() => archive(c.id)}>{t('common.archive')}</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>{editingId ? t('clients.edit') : t('clients.new')}</h3>
            <div className="form-grid">
              <div className="form-group"><label>{t('common.name')} *</label><input value={form.name || ''} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.code')}</label><input value={form.client_code || ''} onChange={(e) => setForm({ ...form, client_code: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.contactPerson')}</label><input value={form.contact_person || ''} onChange={(e) => setForm({ ...form, contact_person: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.email')}</label><input type="email" value={form.email || ''} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.phone')}</label><input value={form.phone || ''} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.vatId')}</label><input value={form.vat_id || ''} onChange={(e) => setForm({ ...form, vat_id: e.target.value })} /></div>
              <div className="form-group full"><label>{t('common.billingAddress')}</label><textarea value={form.billing_address || ''} onChange={(e) => setForm({ ...form, billing_address: e.target.value })} rows={3} /></div>
              <div className="form-group">
                <label>{t('common.type')}</label>
                <select value={form.client_type} onChange={(e) => setForm({ ...form, client_type: e.target.value })}>
                  {CLIENT_TYPES.map((k) => <option key={k} value={k}>{clientTypeLabel(k, language)}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label>{t('common.paymentTermsDays')}</label>
                <select value={form.default_payment_terms} onChange={(e) => setForm({ ...form, default_payment_terms: +e.target.value })}>
                  <option value={7}>7 {t('common.days')}</option><option value={14}>14 {t('common.days')}</option><option value={30}>30 {t('common.days')}</option>
                </select>
              </div>
              <div className="form-group full"><label>{t('common.internalNotes')}</label><textarea value={form.internal_notes || ''} onChange={(e) => setForm({ ...form, internal_notes: e.target.value })} rows={2} /></div>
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
