import { Languages } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

interface LanguageToggleProps {
  variant?: 'sidebar' | 'login';
}

export default function LanguageToggle({ variant = 'sidebar' }: LanguageToggleProps) {
  const { language, setLanguage, t } = useLanguage();

  return (
    <div className={`lang-toggle lang-toggle-${variant}`} role="group" aria-label={t('lang.switch')}>
      <Languages size={16} className="lang-toggle-icon" />
      <button
        type="button"
        className={`lang-btn ${language === 'de' ? 'active' : ''}`}
        onClick={() => setLanguage('de')}
        aria-pressed={language === 'de'}
      >
        {t('lang.de')}
      </button>
      <button
        type="button"
        className={`lang-btn ${language === 'en' ? 'active' : ''}`}
        onClick={() => setLanguage('en')}
        aria-pressed={language === 'en'}
      >
        {t('lang.en')}
      </button>
    </div>
  );
}
