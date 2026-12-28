import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiClient, getApiErrorMessage } from "../api/client";
import { ErrorState, KpiCard, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { formatCurrency, formatPercent } from "../utils/formatters";

interface AnalyticsData {
  kpis: {
    total_income: number;
    total_expenses: number;
    net_savings: number;
    savings_rate_pct: number;
    avg_daily_expense: number;
    avg_transaction_size: number;
    top_expense_category: string | null;
    investment_roi_pct: number;
  };
  mom_comparison: { income_change_pct: number; expense_change_pct: number };
  yoy_comparison: { income_change_pct: number; expense_change_pct: number };
  category_breakdown: Array<{ category: string; total: number; count: number; average: number; share_pct: number }>;
  expense_patterns: Array<{ day_of_week: string; total: number; average: number; count: number }>;
}

export const AnalyticsPage: React.FC = () => {
  const { currency } = useAuth();
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get<AnalyticsData>("/analytics");
      setData(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  if (loading) return <LoadingState message="Running Pandas analytics engine..." />;
  if (error) return <ErrorState message={error} onRetry={loadAnalytics} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Financial Analytics Engine</h1>
        <p className="text-sm text-slate-500">Time-series trends, MoM/YoY comparisons, and spending pattern analysis</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Avg Daily Expense" value={formatCurrency(data.kpis.avg_daily_expense, currency)} />
        <KpiCard label="Avg Transaction" value={formatCurrency(data.kpis.avg_transaction_size, currency)} />
        <KpiCard label="Top Expense Category" value={data.kpis.top_expense_category || "N/A"} />
        <KpiCard
          label="MoM Expense Change"
          value={formatPercent(data.mom_comparison.expense_change_pct)}
          sublabel={`YoY: ${formatPercent(data.yoy_comparison.expense_change_pct)}`}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Spending by Category</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="total" name="Total Spent" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Weekday Spending Patterns</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.expense_patterns}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="day_of_week" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="total" name="Total Spent" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
