import type { Language } from '../i18n/translations';
import { translate, localeFor } from '../i18n/translations';

export function formatEuro(amount: number | string, lang: Language = 'de'): string {
  const n = typeof amount === 'string' ? parseFloat(amount) : amount;
  return new Intl.NumberFormat(localeFor(lang), { style: 'currency', currency: 'EUR' }).format(n || 0);
}

export function formatDate(d: string, lang: Language = 'de'): string {
  if (!d) return '';
  return new Date(d).toLocaleDateString(localeFor(lang));
}

export function statusLabel(status: string, lang: Language): string {
  return translate(lang, `status.${status}`);
}

export function clientTypeLabel(type: string, lang: Language): string {
  return translate(lang, `clientType.${type}`);
}

export function paymentMethodLabel(method: string, lang: Language): string {
  return translate(lang, `paymentMethod.${method}`);
}

export function unitTypeLabel(unit: string, lang: Language): string {
  return translate(lang, `unitType.${unit}`);
}

export function intervalLabel(interval: string, lang: Language): string {
  return translate(lang, `interval.${interval}`);
}

export function roleLabel(role: string, lang: Language): string {
  return translate(lang, `role.${role}`);
}
