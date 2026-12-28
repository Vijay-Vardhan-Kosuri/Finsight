import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiClient, getApiErrorMessage } from "../api/client";
import { EmptyState, ErrorState, KpiCard, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { formatCurrency, formatPercent } from "../utils/formatters";

interface CashFlowData {
  total_inflows: number;
  total_outflows: number;
  net_cash_flow: number;
  savings_rate_pct: number;
  income_growth_rate_pct: number;
  expense_growth_rate_pct: number;
  series: Array<{
    period: string;
    inflows: number;
    outflows: number;
    net_cash_flow: number;
    savings_rate_pct: number;
  }>;
}

export const CashFlowPage: React.FC = () => {
  const { currency } = useAuth();
  const [data, setData] = useState<CashFlowData | null>(null);
  const [granularity, setGranularity] = useState<"monthly" | "quarterly" | "yearly">("monthly");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadCashFlow = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get<CashFlowData>("/cash-flow", { params: { granularity } });
      setData(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [granularity]);

  useEffect(() => {
    loadCashFlow();
  }, [loadCashFlow]);

  if (loading) return <LoadingState message="Analyzing cash flow..." />;
  if (error) return <ErrorState message={error} onRetry={loadCashFlow} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Cash Flow Analytics</h1>
          <p className="text-sm text-slate-500">Pandas-powered inflows, outflows, savings rate, and growth metrics</p>
        </div>
        <select
          aria-label="Cash flow granularity"
          value={granularity}
          onChange={(e) => setGranularity(e.target.value as "monthly" | "quarterly" | "yearly")}
          className="input-field w-auto font-medium"
        >
          <option value="monthly">Monthly</option>
          <option value="quarterly">Quarterly</option>
          <option value="yearly">Yearly</option>
        </select>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard label="Total Inflows" value={formatCurrency(data.total_inflows, currency)} trend="up" />
        <KpiCard label="Total Outflows" value={formatCurrency(data.total_outflows, currency)} trend="down" />
        <KpiCard
          label="Net Cash Flow"
          value={formatCurrency(data.net_cash_flow, currency)}
          trend={data.net_cash_flow >= 0 ? "up" : "down"}
        />
        <KpiCard label="Savings Rate" value={formatPercent(data.savings_rate_pct)} />
        <KpiCard
          label="Income Growth"
          value={formatPercent(data.income_growth_rate_pct)}
          sublabel={`Expense growth: ${formatPercent(data.expense_growth_rate_pct)}`}
        />
      </div>

      {data.series.length === 0 ? (
        <EmptyState title="No cash flow data" description="Record income and expense transactions to view cash flow trends." />
      ) : (
        <div className="card p-5">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Cash Flow Over Time</h2>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="inflows" name="Inflows" fill="#10b981" />
                <Bar dataKey="outflows" name="Outflows" fill="#ef4444" />
                <Bar dataKey="net_cash_flow" name="Net Cash Flow" fill="#2563eb" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};
