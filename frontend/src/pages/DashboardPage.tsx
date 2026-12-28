import React, { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowDownRight,
  ArrowUpRight,
  Briefcase,
  Download,
  Landmark,
  PiggyBank,
  Sparkles,
  Wallet,
} from "lucide-react";
import { Link } from "react-router-dom";
import { apiClient, getApiErrorMessage } from "../api/client";
import { EmptyState, ErrorState, KpiCard, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, formatPercent } from "../utils/formatters";

const COLORS = ["#2563eb", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4", "#ec4899", "#64748b"];

interface DashboardData {
  currency: string;
  kpis: {
    total_income: number;
    total_expenses: number;
    current_balance: number;
    monthly_savings: number;
    total_investments: number;
    net_worth: number;
    savings_rate_pct: number;
  };
  cash_flow_series: Array<{ period: string; inflows: number; outflows: number; net_cash_flow: number }>;
  monthly_trends: Array<{ month: string; income: number; expense: number; net: number }>;
  expense_category_distribution: Array<{ category: string; total: number; share_pct: number }>;
  recent_transactions: Array<{
    id: string;
    title: string;
    transaction_type: string;
    category_name: string;
    amount: number;
    currency: string;
    transaction_date: string;
  }>;
  goal_progress: Array<{
    id: string;
    name: string;
    target_amount: number;
    current_amount: number;
    completion_pct: number;
    status: string;
  }>;
}

export const DashboardPage: React.FC = () => {
  const { currency } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<"monthly" | "quarterly" | "yearly">("monthly");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [seeding, setSeeding] = useState(false);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = { view, currency };
      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;
      const res = await apiClient.get<DashboardData>("/dashboard", { params });
      setData(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [view, currency, startDate, endDate]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleSeedDemo = async () => {
    setSeeding(true);
    try {
      await apiClient.post("/demo/seed");
      showToast("Sample demo data loaded into your account", "success");
      await loadDashboard();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    } finally {
      setSeeding(false);
    }
  };

  const handleQuickExport = async () => {
    try {
      const today = new Date().toISOString().slice(0, 10);
      const yearStart = `${new Date().getFullYear()}-01-01`;
      const res = await apiClient.post("/reports/generate", {
        report_type: "monthly",
        export_format: "csv",
        start_date: startDate || yearStart,
        end_date: endDate || today,
      });
      const dl = await apiClient.get(`/reports/${res.data.id}/download`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([dl.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", res.data.file_name);
      document.body.appendChild(link);
      link.click();
      link.remove();
      showToast("Financial report exported", "success");
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  if (loading) return <LoadingState message="Calculating financial metrics..." />;
  if (error) return <ErrorState message={error} onRetry={loadDashboard} />;
  if (!data) return null;

  const isEmpty =
    data.kpis.total_income === 0 &&
    data.kpis.total_expenses === 0 &&
    data.kpis.total_investments === 0 &&
    data.recent_transactions.length === 0;

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Financial Dashboard</h1>
          <p className="text-sm text-slate-500">Live metrics calculated from persisted database records</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            aria-label="Start date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="input-field w-auto"
          />
          <input
            type="date"
            aria-label="End date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="input-field w-auto"
          />
          <select
            aria-label="Time view"
            value={view}
            onChange={(e) => setView(e.target.value as "monthly" | "quarterly" | "yearly")}
            className="input-field w-auto font-medium"
          >
            <option value="monthly">Monthly View</option>
            <option value="quarterly">Quarterly View</option>
            <option value="yearly">Yearly View</option>
          </select>
          <button type="button" onClick={handleQuickExport} className="btn-secondary">
            <Download className="h-4 w-4" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {isEmpty ? (
        <EmptyState
          title="Your financial workspace is ready"
          description="Add your first income, expense, or investment record — or load clearly labeled sample demo data to explore analytics immediately."
          action={
            <div className="flex flex-wrap justify-center gap-3">
              <Link to="/transactions" className="btn-primary">
                Add Transaction
              </Link>
              <button type="button" onClick={handleSeedDemo} disabled={seeding} className="btn-secondary">
                <Sparkles className="h-4 w-4" />
                <span>{seeding ? "Loading Demo Data..." : "Load Sample Demo Data"}</span>
              </button>
            </div>
          }
        />
      ) : (
        <>
          {/* KPI Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
            <KpiCard
              label="Total Income"
              value={formatCurrency(data.kpis.total_income, currency)}
              trend="up"
              icon={<ArrowUpRight className="h-4 w-4 text-emerald-500" />}
            />
            <KpiCard
              label="Total Expenses"
              value={formatCurrency(data.kpis.total_expenses, currency)}
              trend="down"
              icon={<ArrowDownRight className="h-4 w-4 text-red-500" />}
            />
            <KpiCard
              label="Current Balance"
              value={formatCurrency(data.kpis.current_balance, currency)}
              icon={<Wallet className="h-4 w-4 text-blue-500" />}
            />
            <KpiCard
              label="Monthly Savings"
              value={formatCurrency(data.kpis.monthly_savings, currency)}
              sublabel={`Savings rate: ${formatPercent(data.kpis.savings_rate_pct)}`}
              trend={data.kpis.monthly_savings >= 0 ? "up" : "down"}
              icon={<PiggyBank className="h-4 w-4 text-emerald-600" />}
            />
            <KpiCard
              label="Investments"
              value={formatCurrency(data.kpis.total_investments, currency)}
              icon={<Briefcase className="h-4 w-4 text-indigo-500" />}
            />
            <KpiCard
              label="Net Worth"
              value={formatCurrency(data.kpis.net_worth, currency)}
              icon={<Landmark className="h-4 w-4 text-slate-700" />}
            />
          </div>

          {/* Charts Row 1 */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="card p-5">
              <h2 className="text-base font-semibold text-slate-900 mb-4">Income vs Expenses ({view})</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.cash_flow_series}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="inflows" name="Income" fill="#10b981" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="outflows" name="Expenses" fill="#ef4444" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5">
              <h2 className="text-base font-semibold text-slate-900 mb-4">Net Cash Flow Trend</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.cash_flow_series}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="net_cash_flow"
                      name="Net Cash Flow"
                      stroke="#2563eb"
                      fill="#dbeafe"
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Charts Row 2 + Lists */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="card p-5">
              <h2 className="text-base font-semibold text-slate-900 mb-4">Expense Distribution</h2>
              {data.expense_category_distribution.length === 0 ? (
                <p className="text-sm text-slate-500 py-12 text-center">No expense data in selected range</p>
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={data.expense_category_distribution}
                        dataKey="total"
                        nameKey="category"
                        cx="50%"
                        cy="50%"
                        outerRadius={80}
                        label={({ category, share_pct }) => `${category} (${share_pct}%)`}
                      >
                        {data.expense_category_distribution.map((_entry, idx) => (
                          <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-semibold text-slate-900">Recent Transactions</h2>
                <Link to="/transactions" className="text-xs font-semibold text-blue-600 hover:underline">
                  View all
                </Link>
              </div>
              <div className="divide-y divide-slate-100">
                {data.recent_transactions.slice(0, 6).map((tx) => (
                  <div key={tx.id} className="py-2.5 flex items-center justify-between text-sm">
                    <div>
                      <div className="font-medium text-slate-900">{tx.title}</div>
                      <div className="text-xs text-slate-500">
                        {tx.category_name} • {formatDate(tx.transaction_date)}
                      </div>
                    </div>
                    <span
                      className={`font-semibold ${
                        tx.transaction_type === "income" ? "text-emerald-600" : "text-slate-900"
                      }`}
                    >
                      {tx.transaction_type === "income" ? "+" : "-"}
                      {formatCurrency(tx.amount, tx.currency)}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-semibold text-slate-900">Financial Goals</h2>
                <Link to="/goals" className="text-xs font-semibold text-blue-600 hover:underline">
                  Manage
                </Link>
              </div>
              {data.goal_progress.length === 0 ? (
                <p className="text-sm text-slate-500 py-10 text-center">No goals created yet</p>
              ) : (
                <div className="space-y-4">
                  {data.goal_progress.map((goal) => (
                    <div key={goal.id}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="font-medium text-slate-800">{goal.name}</span>
                        <span className="text-xs font-semibold text-slate-600">
                          {formatPercent(goal.completion_pct)}
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                        <div
                          className="h-full bg-blue-600 rounded-full"
                          style={{ width: `${Math.min(100, goal.completion_pct)}%` }}
                        />
                      </div>
                      <div className="mt-1 text-xs text-slate-500">
                        {formatCurrency(goal.current_amount, currency)} of{" "}
                        {formatCurrency(goal.target_amount, currency)}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
