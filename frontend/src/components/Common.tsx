import React from "react";
import { AlertTriangle, Inbox, Loader2 } from "lucide-react";

export const LoadingState: React.FC<{ message?: string }> = ({ message = "Loading data..." }) => (
  <div className="flex flex-col items-center justify-center py-16 text-slate-500" role="status">
    <Loader2 className="h-8 w-8 animate-spin text-blue-600 mb-3" />
    <p className="text-sm font-medium">{message}</p>
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="card flex flex-col items-center justify-center py-14 px-6 text-center">
    <div className="rounded-full bg-slate-100 p-3 mb-3">
      <Inbox className="h-6 w-6 text-slate-500" />
    </div>
    <h3 className="text-base font-semibold text-slate-900">{title}</h3>
    <p className="mt-1 text-sm text-slate-500 max-w-md">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const ErrorState: React.FC<{
  message: string;
  onRetry?: () => void;
}> = ({ message, onRetry }) => (
  <div className="card border-red-200 bg-red-50/50 p-6 flex items-center justify-between gap-4">
    <div className="flex items-center gap-3">
      <AlertTriangle className="h-5 w-5 text-red-600 shrink-0" />
      <div>
        <h4 className="text-sm font-semibold text-red-900">Unable to load data</h4>
        <p className="text-sm text-red-700">{message}</p>
      </div>
    </div>
    {onRetry && (
      <button type="button" onClick={onRetry} className="btn-secondary">
        Retry
      </button>
    )}
  </div>
);

export const ConfirmDialog: React.FC<{
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  onConfirm: () => void;
  onCancel: () => void;
}> = ({ open, title, message, confirmLabel = "Confirm", onConfirm, onCancel }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
      <div className="card w-full max-w-md p-6">
        <h3 className="text-lg font-semibold text-slate-900">{title}</h3>
        <p className="mt-2 text-sm text-slate-600">{message}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" onClick={onCancel} className="btn-secondary">
            Cancel
          </button>
          <button type="button" onClick={onConfirm} className="btn-danger">
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
};

export const KpiCard: React.FC<{
  label: string;
  value: string;
  sublabel?: string;
  trend?: "up" | "down" | "neutral";
  icon?: React.ReactNode;
}> = ({ label, value, sublabel, trend = "neutral", icon }) => (
  <div className="card p-5">
    <div className="flex items-center justify-between">
      <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">{label}</span>
      {icon && <div className="text-slate-400">{icon}</div>}
    </div>
    <div className="mt-2 text-2xl font-bold text-slate-900">{value}</div>
    {sublabel && (
      <div
        className={`mt-1 text-xs font-medium ${
          trend === "up"
            ? "text-emerald-600"
            : trend === "down"
            ? "text-red-600"
            : "text-slate-500"
        }`}
      >
        {sublabel}
      </div>
    )}
  </div>
);
