import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { formatEuro, unitTypeLabel } from '../utils/format';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { Service, Paginated } from '../types';
import { Plus } from 'lucide-react';

const UNIT_TYPES = ['fixed', 'hourly', 'monthly', 'yearly'];

export default function Services() {
  const { canEdit } = useAuth();
  const { t, language } = useLanguage();
  const [services, setServices] = useState<Service[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', description: '', default_price: 0, vat_rate: 19, unit_type: 'fixed' });

  const load = () => api.get<Paginated<Service>>('/services/?page_size=100').then((r) => setServices(r.items));
  useEffect(() => { load(); }, []);

  const save = async () => {
    await api.post('/services/', form);
    setShowForm(false);
    setForm({ name: '', description: '', default_price: 0, vat_rate: 19, unit_type: 'fixed' });
    load();
  };

  return (
    <div>
      <PageHeader title={t('services.title')} subtitle={t('services.subtitle')}
        actions={canEdit && <button className="btn btn-primary" onClick={() => setShowForm(true)}><Plus size={16} /> {t('services.new')}</button>} />
      <div className="card">
        <table className="data-table">
          <thead><tr><th>{t('services.service')}</th><th>{t('common.description')}</th><th>{t('common.price')}</th><th>{t('common.vat')}</th><th>{t('common.unit')}</th><th>{t('common.status')}</th></tr></thead>
          <tbody>
            {services.map((s) => (
              <tr key={s.id}>
                <td><strong>{s.name}</strong></td>
                <td>{s.description}</td>
                <td>{formatEuro(s.default_price, language)}</td>
                <td>{s.vat_rate}%</td>
                <td>{unitTypeLabel(s.unit_type, language)}</td>
                <td><span className={`badge ${s.is_active ? 'badge-green' : 'badge-gray'}`}>{s.is_active ? t('common.active') : t('common.inactive')}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>{t('services.new')}</h3>
            <div className="form-grid">
              <div className="form-group full"><label>{t('common.name')}</label><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
              <div className="form-group full"><label>{t('common.description')}</label><textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.standardPrice')}</label><input type="number" value={form.default_price} onChange={(e) => setForm({ ...form, default_price: +e.target.value })} /></div>
              <div className="form-group"><label>{t('common.vatPercent')}</label><input type="number" value={form.vat_rate} onChange={(e) => setForm({ ...form, vat_rate: +e.target.value })} /></div>
              <div className="form-group"><label>{t('common.unit')}</label>
                <select value={form.unit_type} onChange={(e) => setForm({ ...form, unit_type: e.target.value })}>
                  {UNIT_TYPES.map((k) => <option key={k} value={k}>{unitTypeLabel(k, language)}</option>)}
                </select>
              </div>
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
