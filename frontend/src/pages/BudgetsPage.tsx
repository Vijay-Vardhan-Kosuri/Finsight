import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Plus, Trash2 } from "lucide-react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { ConfirmDialog, EmptyState, ErrorState, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Budget } from "../types";
import { formatCurrency, formatDate, formatPercent } from "../utils/formatters";

export const BudgetsPage: React.FC = () => {
  const { currency } = useAuth();
  const { showToast } = useToast();

  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [deleteId, setDeleteId] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [periodType, setPeriodType] = useState<"monthly" | "annual" | "custom">("monthly");
  const [startDate, setStartDate] = useState(
    `${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, "0")}-01`
  );
  const [endDate, setEndDate] = useState(
    `${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, "0")}-28`
  );
  const [totalLimit, setTotalLimit] = useState("");
  const [threshold, setThreshold] = useState("80");

  const loadBudgets = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get<Budget[]>("/budgets");
      setBudgets(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBudgets();
  }, [loadBudgets]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post("/budgets", {
        name,
        period_type: periodType,
        start_date: startDate,
        end_date: endDate,
        total_limit: parseFloat(totalLimit),
        alert_threshold_pct: parseInt(threshold, 10) || 80,
        currency,
      });
      showToast("Budget created", "success");
      setModalOpen(false);
      setName("");
      setTotalLimit("");
      await loadBudgets();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await apiClient.delete(`/budgets/${deleteId}`);
      showToast("Budget deleted", "success");
      setDeleteId(null);
      await loadBudgets();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  if (loading) return <LoadingState message="Calculating budget utilization..." />;
  if (error) return <ErrorState message={error} onRetry={loadBudgets} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Budget Management</h1>
          <p className="text-sm text-slate-500">Compare actual spending against limits and configure alerts</p>
        </div>
        <button type="button" onClick={() => setModalOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" />
          <span>Create Budget</span>
        </button>
      </div>

      {budgets.length === 0 ? (
        <EmptyState
          title="No budgets configured"
          description="Set monthly or annual spending limits to monitor utilization and receive overspending alerts."
          action={
            <button type="button" onClick={() => setModalOpen(true)} className="btn-primary">
              Create First Budget
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {budgets.map((b) => (
            <div key={b.id} className="card p-5 space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-base font-bold text-slate-900">{b.name}</h3>
                  <p className="text-xs text-slate-500 capitalize">
                    {b.period_type} • {formatDate(b.start_date)} – {formatDate(b.end_date)}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {b.is_overspent && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-semibold text-red-700">
                      <AlertTriangle className="h-3 w-3" /> Overspent
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => setDeleteId(b.id)}
                    aria-label={`Delete ${b.name}`}
                    className="p-1 text-slate-400 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div>
                <div className="flex justify-between text-sm mb-1.5">
                  <span className="text-slate-600">
                    Spent: <strong>{formatCurrency(b.actual_spent, b.currency)}</strong>
                  </span>
                  <span className="text-slate-600">
                    Limit: <strong>{formatCurrency(b.total_limit, b.currency)}</strong>
                  </span>
                </div>
                <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      b.is_overspent ? "bg-red-600" : b.alert_triggered ? "bg-amber-500" : "bg-emerald-600"
                    }`}
                    style={{ width: `${Math.min(100, Number(b.utilization_pct))}%` }}
                  />
                </div>
                <div className="mt-1.5 flex justify-between text-xs text-slate-500">
                  <span>{formatPercent(b.utilization_pct)} utilized</span>
                  <span>Remaining: {formatCurrency(b.remaining_amount, b.currency)}</span>
                </div>
              </div>

              {b.categories.length > 0 && (
                <div className="border-t border-slate-100 pt-3 space-y-2">
                  <div className="text-xs font-semibold uppercase text-slate-500">Category Breakdown</div>
                  {b.categories.map((c) => (
                    <div key={c.category_name} className="flex justify-between text-xs">
                      <span className="font-medium text-slate-700">{c.category_name}</span>
                      <span className={c.is_overspent ? "text-red-600 font-semibold" : "text-slate-600"}>
                        {formatCurrency(c.actual_spent, b.currency)} / {formatCurrency(c.allocated_amount, b.currency)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-md p-6">
            <h2 className="text-lg font-bold text-slate-900">Create Budget</h2>
            <form onSubmit={handleCreate} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Budget Name</label>
                <input required value={name} onChange={(e) => setName(e.target.value)} className="input-field" placeholder="e.g., Q1 Household Budget" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Period Type</label>
                  <select value={periodType} onChange={(e) => setPeriodType(e.target.value as "monthly" | "annual" | "custom")} className="input-field">
                    <option value="monthly">Monthly</option>
                    <option value="annual">Annual</option>
                    <option value="custom">Custom</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Alert Threshold (%)</label>
                  <input type="number" min="1" max="100" value={threshold} onChange={(e) => setThreshold(e.target.value)} className="input-field" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Start Date</label>
                  <input required type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="input-field" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">End Date</label>
                  <input required type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="input-field" />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Total Limit ({currency})</label>
                <input required type="number" step="0.01" min="1" value={totalLimit} onChange={(e) => setTotalLimit(e.target.value)} className="input-field" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Create Budget</button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteId)}
        title="Delete Budget"
        message="Are you sure you want to delete this budget?"
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
};
