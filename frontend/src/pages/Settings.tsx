import { useEffect, useState } from 'react';
import { api } from '../api/client';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { BusinessSettings } from '../types';

export default function Settings() {
  const { isAdmin } = useAuth();
  const { t } = useLanguage();
  const [settings, setSettings] = useState<BusinessSettings | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get<BusinessSettings>('/settings/').then(setSettings);
  }, []);

  const save = async () => {
    if (!settings) return;
    await api.put('/settings/', settings);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  if (!settings) return <div className="loading">{t('common.loading')}</div>;

  const update = (field: keyof BusinessSettings, value: string | number | boolean) => {
    setSettings({ ...settings, [field]: value });
  };

  return (
    <div>
      <PageHeader title={t('settings.title')} subtitle={t('settings.subtitle')}
        actions={isAdmin && <button className="btn btn-primary" onClick={save}>{saved ? t('common.saved') : t('common.save')}</button>} />

      <div className="card">
        <h3>{t('settings.company')}</h3>
        <div className="form-grid">
          <div className="form-group full"><label>{t('settings.consultancyName')}</label><input value={settings.consultancy_name} onChange={(e) => update('consultancy_name', e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group full"><label>{t('common.address')}</label><textarea value={settings.address || ''} onChange={(e) => update('address', e.target.value)} disabled={!isAdmin} rows={3} /></div>
          <div className="form-group"><label>{t('settings.taxNumber')}</label><input value={settings.tax_number || ''} onChange={(e) => update('tax_number', e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group"><label>{t('common.vatId')}</label><input value={settings.vat_id || ''} onChange={(e) => update('vat_id', e.target.value)} disabled={!isAdmin} /></div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <h3>{t('settings.bank')}</h3>
        <div className="form-grid">
          <div className="form-group"><label>{t('settings.bankName')}</label><input value={settings.bank_name || ''} onChange={(e) => update('bank_name', e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group"><label>IBAN</label><input value={settings.iban || ''} onChange={(e) => update('iban', e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group"><label>BIC</label><input value={settings.bic || ''} onChange={(e) => update('bic', e.target.value)} disabled={!isAdmin} /></div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <h3>{t('settings.invoiceSettings')}</h3>
        <div className="form-grid">
          <div className="form-group"><label>{t('settings.defaultVat')}</label><input type="number" value={settings.default_vat_rate} onChange={(e) => update('default_vat_rate', +e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group"><label>{t('common.paymentTermsDays')}</label><input type="number" value={settings.default_payment_terms} onChange={(e) => update('default_payment_terms', +e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group full">
            <label>{t('settings.invoiceNumberFormat')}</label>
            <input value={settings.invoice_number_format} onChange={(e) => update('invoice_number_format', e.target.value)} disabled={!isAdmin} />
            <small className="hint">{t('settings.formatHint')}</small>
          </div>
          <div className="form-group full"><label>{t('settings.invoiceFooter')}</label><textarea value={settings.default_invoice_footer || ''} onChange={(e) => update('default_invoice_footer', e.target.value)} disabled={!isAdmin} /></div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <h3>{t('settings.email')}</h3>
        <div className="form-grid">
          <div className="form-group"><label>{t('settings.senderName')}</label><input value={settings.email_sender_name || ''} onChange={(e) => update('email_sender_name', e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group"><label>{t('settings.senderEmail')}</label><input value={settings.email_sender_address || ''} onChange={(e) => update('email_sender_address', e.target.value)} disabled={!isAdmin} /></div>
          <div className="form-group"><label><input type="checkbox" checked={settings.auto_send_reminders} onChange={(e) => update('auto_send_reminders', e.target.checked)} disabled={!isAdmin} /> {t('settings.autoReminders')}</label></div>
        </div>
      </div>
    </div>
  );
}
