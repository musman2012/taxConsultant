import { useEffect, useState } from 'react';
import { api } from '../api/client';
import PageHeader from '../components/PageHeader';
import { useLanguage } from '../context/LanguageContext';
import { roleLabel } from '../utils/format';
import type { User } from '../types';
import { Plus } from 'lucide-react';

const ROLES = ['admin', 'staff', 'billing', 'readonly'];

export default function Users() {
  const { t, language } = useLanguage();
  const [users, setUsers] = useState<User[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ email: '', password: '', full_name: '', role: 'staff' });

  const load = () => api.get<User[]>('/users/').then(setUsers);
  useEffect(() => { load(); }, []);

  const save = async () => {
    await api.post('/users/', form);
    setShowForm(false);
    setForm({ email: '', password: '', full_name: '', role: 'staff' });
    load();
  };

  return (
    <div>
      <PageHeader title={t('users.title')} subtitle={t('users.subtitle')}
        actions={<button className="btn btn-primary" onClick={() => setShowForm(true)}><Plus size={16} /> {t('users.new')}</button>} />
      <div className="card">
        <table className="data-table">
          <thead><tr><th>{t('common.name')}</th><th>{t('common.email')}</th><th>{t('common.role')}</th><th>{t('common.status')}</th></tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.full_name}</td>
                <td>{u.email}</td>
                <td><span className="badge badge-blue">{roleLabel(u.role, language)}</span></td>
                <td><span className={`badge ${u.is_active ? 'badge-green' : 'badge-gray'}`}>{u.is_active ? t('common.active') : t('common.inactive')}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>{t('users.newTitle')}</h3>
            <div className="form-grid">
              <div className="form-group"><label>{t('common.name')}</label><input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.email')}</label><input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.password')}</label><input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></div>
              <div className="form-group"><label>{t('common.role')}</label>
                <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                  {ROLES.map((k) => <option key={k} value={k}>{roleLabel(k, language)}</option>)}
                </select>
              </div>
            </div>
            <div className="modal-actions">
              <button className="btn" onClick={() => setShowForm(false)}>{t('common.cancel')}</button>
              <button className="btn btn-primary" onClick={save}>{t('common.create')}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
