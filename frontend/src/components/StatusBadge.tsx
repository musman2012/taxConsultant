import { useLanguage } from '../context/LanguageContext';
import { statusLabel } from '../utils/format';

const STATUS_COLORS: Record<string, string> = {
  draft: 'badge-gray',
  sent: 'badge-blue',
  partially_paid: 'badge-yellow',
  paid: 'badge-green',
  overdue: 'badge-red',
  cancelled: 'badge-gray',
  refunded: 'badge-purple',
};

export default function StatusBadge({ status }: { status: string }) {
  const { language } = useLanguage();
  return (
    <span className={`badge ${STATUS_COLORS[status] || 'badge-gray'}`}>
      {statusLabel(status, language)}
    </span>
  );
}
