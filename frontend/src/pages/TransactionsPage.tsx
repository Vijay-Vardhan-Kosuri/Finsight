import React, { useCallback, useEffect, useState } from "react";
import { Plus, Search, Trash2, Edit2, Upload, Repeat } from "lucide-react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { ConfirmDialog, EmptyState, ErrorState, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Category, FinancialAccount, Transaction } from "../types";
import { formatCurrency, formatDate } from "../utils/formatters";

export const TransactionsPage: React.FC<{ defaultType?: "expense" | "income" | "" }> = ({
  defaultType = "",
}) => {
  const { currency } = useAuth();
  const { showToast } = useToast();

  const [items, setItems] = useState<Transaction[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [accounts, setAccounts] = useState<FinancialAccount[]>([]);
  const [expenseCats, setExpenseCats] = useState<Category[]>([]);
  const [incomeCats, setIncomeCats] = useState<Category[]>([]);

  // Filters
  const [txType, setTxType] = useState<string>(defaultType);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [paymentMethodFilter, setPaymentMethodFilter] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editingTx, setEditingTx] = useState<Transaction | null>(null);
  const [deleteId, setDeleteId] = useState<string | null>(null);

  // Form fields
  const [formType, setFormType] = useState<"expense" | "income" | "transfer">(
    defaultType || "expense"
  );
  const [formTitle, setFormTitle] = useState("");
  const [formCategory, setFormCategory] = useState("Food");
  const [formAmount, setFormAmount] = useState("");
  const [formDate, setFormDate] = useState(new Date().toISOString().slice(0, 10));
  const [formMethod, setFormMethod] = useState("bank_transfer");
  const [formAccountId, setFormAccountId] = useState("");
  const [formMerchant, setFormMerchant] = useState("");
  const [formNotes, setFormNotes] = useState("");

  const loadMeta = useCallback(async () => {
    try {
      const [acctRes, expRes, incRes] = await Promise.all([
        apiClient.get<FinancialAccount[]>("/accounts"),
        apiClient.get<Category[]>("/categories/expense"),
        apiClient.get<Category[]>("/categories/income"),
      ]);
      setAccounts(acctRes.data);
      setExpenseCats(expRes.data);
      setIncomeCats(incRes.data);
    } catch {
      // ignore metadata load errors
    }
  }, []);

  const loadTransactions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string | number> = { page, page_size: 15 };
      if (txType) params.transaction_type = txType;
      if (search.trim()) params.search = search.trim();
      if (categoryFilter) params.category = categoryFilter;
      if (paymentMethodFilter) params.payment_method = paymentMethodFilter;
      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;

      const res = await apiClient.get("/transactions", { params });
      setItems(res.data.items);
      setTotal(res.data.total);
      setTotalPages(res.data.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page, txType, search, categoryFilter, paymentMethodFilter, startDate, endDate]);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  useEffect(() => {
    loadTransactions();
  }, [loadTransactions]);

  const openCreateModal = () => {
    setEditingTx(null);
    const initialType = defaultType || "expense";
    setFormType(initialType);
    setFormTitle("");
    setFormCategory(initialType === "income" ? "Salary" : "Food");
    setFormAmount("");
    setFormDate(new Date().toISOString().slice(0, 10));
    setFormMethod("bank_transfer");
    setFormAccountId(accounts[0]?.id || "");
    setFormMerchant("");
    setFormNotes("");
    setModalOpen(true);
  };

  const openEditModal = (tx: Transaction) => {
    setEditingTx(tx);
    setFormType(tx.transaction_type);
    setFormTitle(tx.title);
    setFormCategory(tx.category_name);
    setFormAmount(String(tx.amount));
    setFormDate(tx.transaction_date);
    setFormMethod(tx.payment_method);
    setFormAccountId(tx.account_id || "");
    setFormMerchant(tx.merchant_or_source || "");
    setFormNotes(tx.notes || "");
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const numericAmount = parseFloat(formAmount);
    if (!formTitle.trim() || !Number.isFinite(numericAmount) || numericAmount <= 0) {
      showToast("Please provide a valid title and positive amount", "error");
      return;
    }
    const payload = {
      transaction_type: formType,
      category_name: formCategory,
      title: formTitle.trim(),
      amount: numericAmount,
      currency,
      transaction_date: formDate,
      payment_method: formMethod,
      account_id: formAccountId || null,
      merchant_or_source: formMerchant.trim() || null,
      notes: formNotes.trim() || null,
    };
    try {
      if (editingTx) {
        await apiClient.put(`/transactions/${editingTx.id}`, payload);
        showToast("Transaction updated", "success");
      } else {
        await apiClient.post("/transactions", payload);
        showToast("Transaction recorded", "success");
      }
      setModalOpen(false);
      await loadTransactions();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await apiClient.delete(`/transactions/${deleteId}`);
      showToast("Transaction deleted", "success");
      setDeleteId(null);
      await loadTransactions();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleBulkImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await apiClient.post("/transactions/bulk-import", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      showToast(
        `Imported ${res.data.imported_count} transactions (${res.data.skipped_count} skipped)`,
        "success"
      );
      await loadTransactions();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    } finally {
      e.target.value = "";
    }
  };

  const activeCategories = formType === "income" ? incomeCats : expenseCats;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {defaultType === "income"
              ? "Income Management"
              : defaultType === "expense"
              ? "Expense Management"
              : "Transactions"}
          </h1>
          <p className="text-sm text-slate-500">
            {total} total record{total === 1 ? "" : "s"}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="btn-secondary cursor-pointer">
            <Upload className="h-4 w-4" />
            <span>Import CSV</span>
            <input type="file" accept=".csv" className="hidden" onChange={handleBulkImport} />
          </label>
          <button type="button" onClick={openCreateModal} className="btn-primary">
            <Plus className="h-4 w-4" />
            <span>Add {defaultType || "Transaction"}</span>
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="relative lg:col-span-2">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search title, merchant, notes..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="input-field pl-9"
          />
        </div>

        {!defaultType && (
          <select
            aria-label="Filter by type"
            value={txType}
            onChange={(e) => {
              setTxType(e.target.value);
              setPage(1);
            }}
            className="input-field"
          >
            <option value="">All Types</option>
            <option value="expense">Expenses</option>
            <option value="income">Income</option>
            <option value="transfer">Transfers</option>
          </select>
        )}

        <input
          type="text"
          placeholder="Category..."
          value={categoryFilter}
          onChange={(e) => {
            setCategoryFilter(e.target.value);
            setPage(1);
          }}
          className="input-field"
        />

        <select
          aria-label="Filter by payment method"
          value={paymentMethodFilter}
          onChange={(e) => {
            setPaymentMethodFilter(e.target.value);
            setPage(1);
          }}
          className="input-field"
        >
          <option value="">All Payment Methods</option>
          <option value="bank_transfer">Bank Transfer</option>
          <option value="credit_card">Credit Card</option>
          <option value="debit_card">Debit Card</option>
          <option value="cash">Cash</option>
          <option value="upi">UPI</option>
          <option value="check">Check</option>
        </select>

        <div className="flex gap-2">
          <input
            type="date"
            aria-label="Filter start date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="input-field"
          />
          <input
            type="date"
            aria-label="Filter end date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="input-field"
          />
        </div>
      </div>

      {/* Table */}
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} onRetry={loadTransactions} />
      ) : items.length === 0 ? (
        <EmptyState
          title="No transactions found"
          description="Try adjusting your filters or record a new transaction."
          action={
            <button type="button" onClick={openCreateModal} className="btn-primary">
              Add Transaction
            </button>
          }
        />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Method</th>
                  <th className="px-4 py-3 text-right">Amount</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((tx) => (
                  <tr key={tx.id} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3 whitespace-nowrap text-slate-600">
                      {formatDate(tx.transaction_date)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900 flex items-center gap-1.5">
                        <span>{tx.title}</span>
                        {tx.is_recurring && <Repeat className="h-3.5 w-3.5 text-blue-500" />}
                      </div>
                      {tx.merchant_or_source && (
                        <div className="text-xs text-slate-500">{tx.merchant_or_source}</div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                        {tx.category_name}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600 capitalize">
                      {tx.payment_method.replace(/_/g, " ")}
                    </td>
                    <td
                      className={`px-4 py-3 text-right font-semibold whitespace-nowrap ${
                        tx.transaction_type === "income" ? "text-emerald-600" : "text-slate-900"
                      }`}
                    >
                      {tx.transaction_type === "income" ? "+" : "-"}
                      {formatCurrency(tx.amount, tx.currency)}
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => openEditModal(tx)}
                        aria-label={`Edit ${tx.title}`}
                        className="p-1.5 text-slate-500 hover:text-blue-600"
                      >
                        <Edit2 className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setDeleteId(tx.id)}
                        aria-label={`Delete ${tx.title}`}
                        className="p-1.5 text-slate-500 hover:text-red-600 ml-1"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200 bg-slate-50 text-xs text-slate-600">
            <span>
              Page {page} of {totalPages}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="btn-secondary py-1 px-3 text-xs"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="btn-secondary py-1 px-3 text-xs"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-lg p-6 max-h-[90vh] overflow-y-auto">
            <h2 className="text-lg font-bold text-slate-900">
              {editingTx ? "Edit Transaction" : "New Transaction"}
            </h2>
            <form onSubmit={handleSave} className="mt-4 space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Type</label>
                  <select
                    value={formType}
                    onChange={(e) => {
                      const next = e.target.value as "expense" | "income" | "transfer";
                      setFormType(next);
                      setFormCategory(next === "income" ? "Salary" : "Food");
                    }}
                    className="input-field"
                  >
                    <option value="expense">Expense</option>
                    <option value="income">Income</option>
                    <option value="transfer">Transfer</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
                  <select
                    value={formCategory}
                    onChange={(e) => setFormCategory(e.target.value)}
                    className="input-field"
                  >
                    {activeCategories.map((c) => (
                      <option key={c.id} value={c.name}>
                        {c.name}
                      </option>
                    ))}
                    <option value="Other">Other</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Title</label>
                <input
                  required
                  value={formTitle}
                  onChange={(e) => setFormTitle(e.target.value)}
                  placeholder="e.g., Monthly Rent or Client Retainer"
                  className="input-field"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Amount ({currency})</label>
                  <input
                    required
                    type="number"
                    step="0.01"
                    min="0.01"
                    value={formAmount}
                    onChange={(e) => setFormAmount(e.target.value)}
                    className="input-field"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Date</label>
                  <input
                    required
                    type="date"
                    value={formDate}
                    onChange={(e) => setFormDate(e.target.value)}
                    className="input-field"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Payment Method</label>
                  <select
                    value={formMethod}
                    onChange={(e) => setFormMethod(e.target.value)}
                    className="input-field"
                  >
                    <option value="bank_transfer">Bank Transfer</option>
                    <option value="credit_card">Credit Card</option>
                    <option value="debit_card">Debit Card</option>
                    <option value="cash">Cash</option>
                    <option value="upi">UPI</option>
                    <option value="check">Check</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Account (optional)</label>
                  <select
                    value={formAccountId}
                    onChange={(e) => setFormAccountId(e.target.value)}
                    className="input-field"
                  >
                    <option value="">No linked account</option>
                    {accounts.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Merchant / Source</label>
                <input
                  value={formMerchant}
                  onChange={(e) => setFormMerchant(e.target.value)}
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Notes</label>
                <textarea
                  rows={2}
                  value={formNotes}
                  onChange={(e) => setFormNotes(e.target.value)}
                  className="input-field"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  {editingTx ? "Save Changes" : "Create Transaction"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteId)}
        title="Delete Transaction"
        message="Are you sure you want to delete this transaction? Linked account balances will be adjusted automatically."
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
};
