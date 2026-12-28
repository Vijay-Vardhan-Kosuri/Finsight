import React, { useCallback, useEffect, useState } from "react";
import { Plus, Trash2, ArrowUpDown, RefreshCw } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { apiClient, getApiErrorMessage } from "../api/client";
import { ConfirmDialog, EmptyState, ErrorState, KpiCard, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Investment } from "../types";
import { formatCurrency, formatPercent } from "../utils/formatters";

const COLORS = ["#2563eb", "#10b981", "#f59e0b", "#8b5cf6", "#06b6d4", "#ec4899", "#64748b"];

interface PortfolioSummary {
  total_invested: number;
  total_current_valuation: number;
  total_unrealized_gain: number;
  total_realized_gain: number;
  overall_return_pct: number;
  holdings_count: number;
  allocation: Array<{ asset_type: string; current_valuation: number; allocation_pct: number }>;
}

export const InvestmentsPage: React.FC = () => {
  const { currency } = useAuth();
  const { showToast } = useToast();

  const [holdings, setHoldings] = useState<Investment[]>([]);
  const [summary, setSummary] = useState<PortfolioSummary | null>(null);
  const [assetFilter, setAssetFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [tradeTarget, setTradeTarget] = useState<Investment | null>(null);
  const [valuationTarget, setValuationTarget] = useState<Investment | null>(null);
  const [deleteId, setDeleteId] = useState<string | null>(null);

  // Create form
  const [name, setName] = useState("");
  const [symbol, setSymbol] = useState("");
  const [assetType, setAssetType] = useState("stocks");
  const [qty, setQty] = useState("");
  const [avgPrice, setAvgPrice] = useState("");
  const [currPrice, setCurrPrice] = useState("");
  const [valSource, setValSource] = useState<"manual" | "imported" | "external_api">("manual");

  // Trade form
  const [tradeAction, setTradeAction] = useState<"buy" | "sell" | "dividend">("buy");
  const [tradeQty, setTradeQty] = useState("");
  const [tradePrice, setTradePrice] = useState("");
  const [tradeDate, setTradeDate] = useState(new Date().toISOString().slice(0, 10));

  // Valuation update form
  const [newUnitPrice, setNewUnitPrice] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = {};
      if (assetFilter) params.asset_type = assetFilter;
      const [hRes, sRes] = await Promise.all([
        apiClient.get<Investment[]>("/investments", { params }),
        apiClient.get<PortfolioSummary>("/investments/summary"),
      ]);
      setHoldings(hRes.data);
      setSummary(sRes.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [assetFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post("/investments", {
        name,
        symbol: symbol || null,
        asset_type: assetType,
        quantity: parseFloat(qty),
        average_buy_price: parseFloat(avgPrice),
        current_unit_price: currPrice ? parseFloat(currPrice) : parseFloat(avgPrice),
        currency,
        valuation_source: valSource,
      });
      showToast("Investment holding added", "success");
      setCreateOpen(false);
      setName("");
      setSymbol("");
      setQty("");
      setAvgPrice("");
      setCurrPrice("");
      await loadData();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleTrade = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tradeTarget) return;
    try {
      await apiClient.post(`/investments/${tradeTarget.id}/trade`, {
        action: tradeAction,
        quantity: parseFloat(tradeQty),
        unit_price: parseFloat(tradePrice),
        transaction_date: tradeDate,
        valuation_source: "manual",
      });
      showToast(`Recorded ${tradeAction} transaction`, "success");
      setTradeTarget(null);
      await loadData();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleValuationUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!valuationTarget) return;
    try {
      await apiClient.put(`/investments/${valuationTarget.id}`, {
        current_unit_price: parseFloat(newUnitPrice),
        valuation_source: "manual",
      });
      showToast("Valuation updated", "success");
      setValuationTarget(null);
      await loadData();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await apiClient.delete(`/investments/${deleteId}`);
      showToast("Investment deleted", "success");
      setDeleteId(null);
      await loadData();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  if (loading) return <LoadingState message="Loading portfolio..." />;
  if (error) return <ErrorState message={error} onRetry={loadData} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Investment Portfolio</h1>
          <p className="text-sm text-slate-500">
            Track holdings, realized vs unrealized returns, and explicit valuation sources
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Filter asset type"
            value={assetFilter}
            onChange={(e) => setAssetFilter(e.target.value)}
            className="input-field w-auto"
          >
            <option value="">All Asset Types</option>
            <option value="stocks">Stocks</option>
            <option value="mutual_funds">Mutual Funds</option>
            <option value="etfs">ETFs</option>
            <option value="fixed_deposits">Fixed Deposits</option>
            <option value="recurring_deposits">Recurring Deposits</option>
            <option value="bonds">Bonds</option>
            <option value="gold">Gold</option>
            <option value="other">Other</option>
          </select>
          <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
            <Plus className="h-4 w-4" />
            <span>Add Holding</span>
          </button>
        </div>
      </div>

      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard label="Total Invested" value={formatCurrency(summary.total_invested, currency)} />
          <KpiCard label="Current Valuation" value={formatCurrency(summary.total_current_valuation, currency)} />
          <KpiCard
            label="Unrealized Gain"
            value={formatCurrency(summary.total_unrealized_gain, currency)}
            sublabel={`Return: ${formatPercent(summary.overall_return_pct)}`}
            trend={summary.total_unrealized_gain >= 0 ? "up" : "down"}
          />
          <KpiCard
            label="Realized Gain"
            value={formatCurrency(summary.total_realized_gain, currency)}
            trend={summary.total_realized_gain >= 0 ? "up" : "down"}
          />
        </div>
      )}

      {holdings.length === 0 ? (
        <EmptyState
          title="No investments tracked"
          description="Add stocks, ETFs, mutual funds, bonds, fixed deposits, or gold to monitor portfolio performance."
          action={
            <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
              Add First Holding
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="card lg:col-span-2 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Holding</th>
                    <th className="px-4 py-3">Qty</th>
                    <th className="px-4 py-3">Invested</th>
                    <th className="px-4 py-3">Valuation</th>
                    <th className="px-4 py-3">Unrealized</th>
                    <th className="px-4 py-3">Source</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {holdings.map((h) => (
                    <tr key={h.id} className="hover:bg-slate-50/50">
                      <td className="px-4 py-3">
                        <div className="font-semibold text-slate-900">{h.name}</div>
                        <div className="text-xs text-slate-500 uppercase">
                          {h.symbol || "-"} • {h.asset_type.replace(/_/g, " ")}
                        </div>
                      </td>
                      <td className="px-4 py-3">{Number(h.quantity).toFixed(2)}</td>
                      <td className="px-4 py-3">{formatCurrency(h.invested_amount, h.currency)}</td>
                      <td className="px-4 py-3 font-medium">{formatCurrency(h.current_valuation, h.currency)}</td>
                      <td
                        className={`px-4 py-3 font-semibold ${
                          Number(h.unrealized_gain) >= 0 ? "text-emerald-600" : "text-red-600"
                        }`}
                      >
                        {formatCurrency(h.unrealized_gain, h.currency)} ({formatPercent(h.unrealized_return_pct)})
                      </td>
                      <td className="px-4 py-3">
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700 capitalize">
                          {h.valuation_source.replace(/_/g, " ")}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() => {
                            setTradeTarget(h);
                            setTradeQty("1");
                            setTradePrice(String(h.current_unit_price));
                          }}
                          title="Record Buy/Sell/Dividend"
                          className="p-1.5 text-slate-500 hover:text-blue-600"
                        >
                          <ArrowUpDown className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setValuationTarget(h);
                            setNewUnitPrice(String(h.current_unit_price));
                          }}
                          title="Update Valuation"
                          className="p-1.5 text-slate-500 hover:text-emerald-600 ml-1"
                        >
                          <RefreshCw className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeleteId(h.id)}
                          title="Delete Holding"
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
          </div>

          <div className="card p-5">
            <h2 className="text-base font-semibold text-slate-900 mb-4">Portfolio Allocation</h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={summary?.allocation || []}
                    dataKey="current_valuation"
                    nameKey="asset_type"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label={({ asset_type, allocation_pct }) => `${asset_type} (${allocation_pct}%)`}
                  >
                    {(summary?.allocation || []).map((_e, idx) => (
                      <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Create Holding Modal */}
      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-md p-6">
            <h2 className="text-lg font-bold text-slate-900">Add Investment Holding</h2>
            <form onSubmit={handleCreate} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Asset Name</label>
                <input required value={name} onChange={(e) => setName(e.target.value)} className="input-field" placeholder="e.g., Vanguard S&P 500" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Symbol</label>
                  <input value={symbol} onChange={(e) => setSymbol(e.target.value)} className="input-field" placeholder="VOO" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Asset Type</label>
                  <select value={assetType} onChange={(e) => setAssetType(e.target.value)} className="input-field">
                    <option value="stocks">Stocks</option>
                    <option value="mutual_funds">Mutual Funds</option>
                    <option value="etfs">ETFs</option>
                    <option value="fixed_deposits">Fixed Deposits</option>
                    <option value="recurring_deposits">Recurring Deposits</option>
                    <option value="bonds">Bonds</option>
                    <option value="gold">Gold</option>
                    <option value="other">Other</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Quantity</label>
                  <input required type="number" step="0.0001" min="0.0001" value={qty} onChange={(e) => setQty(e.target.value)} className="input-field" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Buy Price</label>
                  <input required type="number" step="0.01" min="0.01" value={avgPrice} onChange={(e) => setAvgPrice(e.target.value)} className="input-field" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Current Price</label>
                  <input type="number" step="0.01" min="0.01" value={currPrice} onChange={(e) => setCurrPrice(e.target.value)} className="input-field" placeholder="Optional" />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Valuation Source</label>
                <select value={valSource} onChange={(e) => setValSource(e.target.value as "manual" | "imported" | "external_api")} className="input-field">
                  <option value="manual">Manual Entry</option>
                  <option value="imported">Imported Statement</option>
                  <option value="external_api">External Data Interface</option>
                </select>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setCreateOpen(false)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Add Holding</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Trade Modal */}
      {tradeTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-md p-6">
            <h2 className="text-lg font-bold text-slate-900">Record Trade: {tradeTarget.name}</h2>
            <form onSubmit={handleTrade} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Action</label>
                <select value={tradeAction} onChange={(e) => setTradeAction(e.target.value as "buy" | "sell" | "dividend")} className="input-field">
                  <option value="buy">Buy</option>
                  <option value="sell">Sell</option>
                  <option value="dividend">Dividend</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Quantity</label>
                  <input required type="number" step="0.0001" min="0.0001" value={tradeQty} onChange={(e) => setTradeQty(e.target.value)} className="input-field" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Unit Price</label>
                  <input required type="number" step="0.01" min="0.01" value={tradePrice} onChange={(e) => setTradePrice(e.target.value)} className="input-field" />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Date</label>
                <input required type="date" value={tradeDate} onChange={(e) => setTradeDate(e.target.value)} className="input-field" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setTradeTarget(null)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Submit Trade</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Update Valuation Modal */}
      {valuationTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-sm p-6">
            <h2 className="text-lg font-bold text-slate-900">Update Valuation</h2>
            <p className="text-xs text-slate-500 mt-1">{valuationTarget.name}</p>
            <form onSubmit={handleValuationUpdate} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Current Unit Price ({valuationTarget.currency})</label>
                <input required type="number" step="0.01" min="0.01" value={newUnitPrice} onChange={(e) => setNewUnitPrice(e.target.value)} className="input-field" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setValuationTarget(null)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Update</button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteId)}
        title="Delete Investment Holding"
        message="This will remove the holding and its valuation from your portfolio."
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
};
