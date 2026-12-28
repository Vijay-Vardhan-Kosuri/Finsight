import React, { useCallback, useEffect, useState } from "react";
import { Plus, Trash2, Coins } from "lucide-react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { ConfirmDialog, EmptyState, ErrorState, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { FinancialGoal } from "../types";
import { formatCurrency, formatDate, formatPercent } from "../utils/formatters";

export const GoalsPage: React.FC = () => {
  const { currency } = useAuth();
  const { showToast } = useToast();

  const [goals, setGoals] = useState<FinancialGoal[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [contribTarget, setContribTarget] = useState<FinancialGoal | null>(null);
  const [deleteId, setDeleteId] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [goalType, setGoalType] = useState("emergency_fund");
  const [targetAmt, setTargetAmt] = useState("");
  const [currentAmt, setCurrentAmt] = useState("0");
  const [targetDate, setTargetDate] = useState("");
  const [contribAmt, setContribAmt] = useState("");
  const [contribDate, setContribDate] = useState(new Date().toISOString().slice(0, 10));

  const loadGoals = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get<FinancialGoal[]>("/goals");
      setGoals(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadGoals();
  }, [loadGoals]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post("/goals", {
        name,
        goal_type: goalType,
        target_amount: parseFloat(targetAmt),
        current_amount: parseFloat(currentAmt) || 0,
        currency,
        target_date: targetDate,
      });
      showToast("Financial goal created", "success");
      setCreateOpen(false);
      setName("");
      setTargetAmt("");
      await loadGoals();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleContribute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!contribTarget) return;
    try {
      await apiClient.post(`/goals/${contribTarget.id}/contributions`, {
        amount: parseFloat(contribAmt),
        contribution_date: contribDate,
      });
      showToast("Contribution recorded", "success");
      setContribTarget(null);
      setContribAmt("");
      await loadGoals();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await apiClient.delete(`/goals/${deleteId}`);
      showToast("Goal deleted", "success");
      setDeleteId(null);
      await loadGoals();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  if (loading) return <LoadingState message="Loading financial goals..." />;
  if (error) return <ErrorState message={error} onRetry={loadGoals} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Financial Goals</h1>
          <p className="text-sm text-slate-500">Set savings targets, record contributions, and track monthly progress</p>
        </div>
        <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" />
          <span>New Goal</span>
        </button>
      </div>

      {goals.length === 0 ? (
        <EmptyState
          title="No financial goals yet"
          description="Create an emergency fund, vehicle purchase, home purchase, or education savings goal."
          action={
            <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
              Create Goal
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {goals.map((g) => (
            <div key={g.id} className="card p-5 flex flex-col justify-between space-y-4">
              <div>
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="text-base font-bold text-slate-900">{g.name}</h3>
                    <p className="text-xs text-slate-500 capitalize">
                      {g.goal_type.replace(/_/g, " ")} • Target {formatDate(g.target_date)}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDeleteId(g.id)}
                    aria-label={`Delete ${g.name}`}
                    className="p-1 text-slate-400 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="mt-4">
                  <div className="flex justify-between text-sm mb-1">
                    <span className="font-semibold text-slate-900">{formatCurrency(g.current_amount, g.currency)}</span>
                    <span className="text-slate-500">{formatCurrency(g.target_amount, g.currency)}</span>
                  </div>
                  <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${g.status === "completed" ? "bg-emerald-600" : "bg-blue-600"}`}
                      style={{ width: `${Math.min(100, Number(g.completion_pct))}%` }}
                    />
                  </div>
                  <div className="mt-1.5 flex justify-between text-xs text-slate-500">
                    <span>{formatPercent(g.completion_pct)} complete</span>
                    <span>{formatCurrency(g.monthly_required, g.currency)}/mo needed</span>
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setContribTarget(g)}
                className="btn-secondary w-full"
              >
                <Coins className="h-4 w-4" />
                <span>Record Contribution</span>
              </button>
            </div>
          ))}
        </div>
      )}

      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-md p-6">
            <h2 className="text-lg font-bold text-slate-900">Create Financial Goal</h2>
            <form onSubmit={handleCreate} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Goal Name</label>
                <input required value={name} onChange={(e) => setName(e.target.value)} className="input-field" placeholder="e.g., 6-Month Emergency Fund" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
                <select value={goalType} onChange={(e) => setGoalType(e.target.value)} className="input-field">
                  <option value="emergency_fund">Emergency Fund</option>
                  <option value="vehicle_purchase">Vehicle Purchase</option>
                  <option value="home_purchase">Home Purchase</option>
                  <option value="education_savings">Education Savings</option>
                  <option value="general_savings">General Savings</option>
                  <option value="retirement">Retirement</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Target Amount ({currency})</label>
                  <input required type="number" step="0.01" min="1" value={targetAmt} onChange={(e) => setTargetAmt(e.target.value)} className="input-field" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Initial Saved</label>
                  <input type="number" step="0.01" min="0" value={currentAmt} onChange={(e) => setCurrentAmt(e.target.value)} className="input-field" />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Target Date</label>
                <input required type="date" value={targetDate} onChange={(e) => setTargetDate(e.target.value)} className="input-field" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setCreateOpen(false)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Create Goal</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {contribTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-sm p-6">
            <h2 className="text-lg font-bold text-slate-900">Contribute to {contribTarget.name}</h2>
            <form onSubmit={handleContribute} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Amount ({contribTarget.currency})</label>
                <input required type="number" step="0.01" min="0.01" value={contribAmt} onChange={(e) => setContribAmt(e.target.value)} className="input-field" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Date</label>
                <input required type="date" value={contribDate} onChange={(e) => setContribDate(e.target.value)} className="input-field" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setContribTarget(null)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Save Contribution</button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteId)}
        title="Delete Goal"
        message="Are you sure you want to remove this financial goal?"
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
};
