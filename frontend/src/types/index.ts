export type UserRole = 'admin' | 'staff' | 'billing' | 'readonly';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface Client {
  id: number;
  client_code?: string;
  name: string;
  contact_person?: string;
  email?: string;
  phone?: string;
  billing_address?: string;
  tax_number?: string;
  vat_id?: string;
  client_type: string;
  default_payment_terms: number;
  default_language: string;
  billing_frequency: string;
  is_active: boolean;
  internal_notes?: string;
  outstanding_balance?: number;
}

export interface Service {
  id: number;
  name: string;
  description?: string;
  default_price: number;
  vat_rate: number;
  unit_type: string;
  is_active: boolean;
}

export interface LineItem {
  id?: number;
  service_id?: number;
  description: string;
  quantity: number;
  unit_price: number;
  vat_rate: number;
  net_amount?: number;
  vat_amount?: number;
  gross_amount?: number;
  position?: number;
}

export interface Invoice {
  id: number;
  invoice_number?: string;
  invoice_date: string;
  due_date: string;
  client_id: number;
  client_name?: string;
  billing_address?: string;
  payment_terms: number;
  bank_details?: string;
  notes?: string;
  status: string;
  net_amount: number;
  vat_amount: number;
  gross_amount: number;
  amount_paid: number;
  language: string;
  is_credit_note: boolean;
  reminder_status: string;
  reminder_paused: boolean;
  line_items: LineItem[];
}

export interface Payment {
  id: number;
  invoice_id: number;
  invoice_number?: string;
  client_name?: string;
  payment_date: string;
  amount: number;
  payment_method: string;
  reference?: string;
  notes?: string;
}

export interface WorkItem {
  id: number;
  client_id: number;
  client_name?: string;
  service_id?: number;
  service_name?: string;
  work_date: string;
  staff_name?: string;
  description: string;
  time_spent_hours?: number;
  hourly_rate?: number;
  fixed_fee?: number;
  is_billable: boolean;
  is_invoiced: boolean;
  amount?: number;
}

export interface RecurringInvoice {
  id: number;
  client_id: number;
  client_name?: string;
  description: string;
  amount: number;
  vat_rate: number;
  interval: string;
  start_date: string;
  next_invoice_date: string;
  end_date?: string;
  auto_send: boolean;
  is_active: boolean;
}

export interface BusinessSettings {
  consultancy_name: string;
  address?: string;
  tax_number?: string;
  vat_id?: string;
  bank_name?: string;
  iban?: string;
  bic?: string;
  default_vat_rate: number;
  default_payment_terms: number;
  invoice_number_format: string;
  email_sender_name?: string;
  email_sender_address?: string;
  default_invoice_footer?: string;
  default_language: string;
  auto_send_reminders: boolean;
}

export interface DashboardData {
  stats: {
    invoiced_this_month: number;
    paid_this_month: number;
    overdue_amount: number;
    unpaid_invoices_count: number;
    overdue_invoices_count: number;
    unbilled_work_amount: number;
    unbilled_work_count: number;
    upcoming_recurring_count: number;
  };
  top_clients: { client_id: number; client_name: string; revenue: number }[];
  late_payers: { client_id: number; client_name: string; overdue_count: number }[];
  upcoming_recurring: { id: number; client_name: string; next_date: string; amount: number }[];
}
