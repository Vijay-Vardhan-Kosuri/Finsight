import React, { useCallback, useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { FinancialAccount } from "../types";
import { formatCurrency } from "../utils/formatters";

export const SettingsPage: React.FC = () => {
  const { currency } = useAuth();
  const { showToast } = useToast();

  const [accounts, setAccounts] = useState<FinancialAccount[]>([]);
  const [name, setName] = useState("");
  const [accountType, setAccountType] = useState("checking");
  const [institution, setInstitution] = useState("");
  const [initialBalance, setInitialBalance] = useState("0");

  const loadAccounts = useCallback(async () => {
    try {
      const res = await apiClient.get<FinancialAccount[]>("/accounts");
      setAccounts(res.data);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadAccounts();
  }, [loadAccounts]);

  const handleAddAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post("/accounts", {
        name,
        account_type: accountType,
        institution_name: institution || null,
        currency,
        initial_balance: parseFloat(initialBalance) || 0,
      });
      showToast("Financial account created", "success");
      setName("");
      setInstitution("");
      setInitialBalance("0");
      await loadAccounts();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleDeleteAccount = async (id: string) => {
    try {
      await apiClient.delete(`/accounts/${id}`);
      showToast("Account removed", "success");
      await loadAccounts();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Account & Workspace Settings</h1>
        <p className="text-sm text-slate-500">Manage connected bank, cash, credit card, and business accounts</p>
      </div>

      <form onSubmit={handleAddAccount} className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">Add Financial Account</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <input required placeholder="Account name" value={name} onChange={(e) => setName(e.target.value)} className="input-field" />
          <select value={accountType} onChange={(e) => setAccountType(e.target.value)} className="input-field">
            <option value="checking">Checking</option>
            <option value="savings">Savings</option>
            <option value="credit_card">Credit Card</option>
            <option value="cash">Cash</option>
            <option value="investment">Investment</option>
            <option value="business">Business</option>
          </select>
          <input placeholder="Institution (optional)" value={institution} onChange={(e) => setInstitution(e.target.value)} className="input-field" />
          <input type="number" step="0.01" placeholder="Opening balance" value={initialBalance} onChange={(e) => setInitialBalance(e.target.value)} className="input-field" />
        </div>
        <button type="submit" className="btn-primary">
          <Plus className="h-4 w-4" />
          <span>Add Account</span>
        </button>
      </form>

      <div className="card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-200 font-semibold text-sm text-slate-900">
          Your Financial Accounts
        </div>
        <div className="divide-y divide-slate-100">
          {accounts.length === 0 ? (
            <div className="p-6 text-sm text-slate-500 text-center">No accounts configured yet.</div>
          ) : (
            accounts.map((a) => (
              <div key={a.id} className="px-5 py-3 flex items-center justify-between text-sm">
                <div>
                  <div className="font-semibold text-slate-900">{a.name}</div>
                  <div className="text-xs text-slate-500 capitalize">
                    {a.account_type.replace(/_/g, " ")} {a.institution_name ? `• ${a.institution_name}` : ""}
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="font-bold text-slate-900">{formatCurrency(a.current_balance, a.currency)}</span>
                  <button type="button" onClick={() => handleDeleteAccount(a.id)} className="text-slate-400 hover:text-red-600" aria-label={`Delete ${a.name}`}>
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
