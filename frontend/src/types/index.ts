export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  preferred_currency: string;
  timezone: string;
  phone?: string | null;
  job_title?: string | null;
  roles: string[];
  permissions: string[];
  last_login_at?: string | null;
  created_at: string;
}

export interface FinancialAccount {
  id: string;
  user_id: string;
  organization_id?: string | null;
  name: string;
  account_type: string;
  institution_name?: string | null;
  currency: string;
  initial_balance: number;
  current_balance: number;
  is_active: boolean;
  created_at: string;
}

export interface Category {
  id: string;
  user_id?: string | null;
  name: string;
  slug: string;
  description?: string | null;
  color: string;
  icon: string;
  is_system: boolean;
}

export interface Transaction {
  id: string;
  user_id: string;
  organization_id?: string | null;
  account_id?: string | null;
  transaction_type: "expense" | "income" | "transfer";
  category_name: string;
  title: string;
  amount: number;
  currency: string;
  transaction_date: string;
  payment_method: string;
  merchant_or_source?: string | null;
  notes?: string | null;
  attachment_name?: string | null;
  attachment_path?: string | null;
  is_recurring: boolean;
  tags?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Investment {
  id: string;
  user_id: string;
  name: string;
  symbol?: string | null;
  asset_type: string;
  quantity: number;
  average_buy_price: number;
  invested_amount: number;
  current_unit_price: number;
  current_valuation: number;
  realized_gain: number;
  unrealized_gain: number;
  unrealized_return_pct: number;
  currency: string;
  valuation_source: "manual" | "imported" | "external_api";
  valuation_updated_at?: string | null;
  purchase_date?: string | null;
  maturity_date?: string | null;
  interest_rate?: number | null;
  notes?: string | null;
  created_at: string;
}

export interface BudgetCategoryStatus {
  category_name: string;
  allocated_amount: number;
  actual_spent: number;
  remaining_amount: number;
  utilization_pct: number;
  is_overspent: boolean;
  alert_triggered: boolean;
}

export interface Budget {
  id: string;
  name: string;
  period_type: string;
  start_date: string;
  end_date: string;
  total_limit: number;
  actual_spent: number;
  remaining_amount: number;
  utilization_pct: number;
  alert_threshold_pct: number;
  is_overspent: boolean;
  alert_triggered: boolean;
  currency: string;
  is_active: boolean;
  notes?: string | null;
  categories: BudgetCategoryStatus[];
  created_at: string;
}

export interface FinancialGoal {
  id: string;
  user_id: string;
  name: string;
  goal_type: string;
  target_amount: number;
  current_amount: number;
  remaining_amount: number;
  completion_pct: number;
  monthly_required: number;
  currency: string;
  target_date: string;
  status: string;
  priority: string;
  notes?: string | null;
  created_at: string;
}

export interface ReportItem {
  id: string;
  title: string;
  report_type: string;
  export_format: "csv" | "xlsx" | "pdf";
  start_date: string;
  end_date: string;
  currency: string;
  file_name: string;
  file_size_bytes: number;
  status: string;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: string;
  severity: "info" | "warning" | "critical" | "success";
  is_read: boolean;
  action_url?: string | null;
  created_at: string;
}
