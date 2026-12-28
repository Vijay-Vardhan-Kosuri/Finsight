import React, { useCallback, useEffect, useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { EmptyState, ErrorState, LoadingState } from "../components/Common";
import { useToast } from "../context/ToastContext";
import type { ReportItem } from "../types";
import { formatBytes, formatDate } from "../utils/formatters";

export const ReportsPage: React.FC = () => {
  const { showToast } = useToast();
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);

  const [reportType, setReportType] = useState("monthly");
  const [exportFormat, setExportFormat] = useState<"csv" | "xlsx" | "pdf">("csv");
  const [startDate, setStartDate] = useState(`${new Date().getFullYear()}-01-01`);
  const [endDate, setEndDate] = useState(new Date().toISOString().slice(0, 10));

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get("/reports");
      setReports(res.data.items || []);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      await apiClient.post("/reports/generate", {
        report_type: reportType,
        export_format: exportFormat,
        start_date: startDate,
        end_date: endDate,
      });
      showToast("Report generated and ready for download", "success");
      await loadReports();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (report: ReportItem) => {
    try {
      const res = await apiClient.get(`/reports/${report.id}/download`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", report.file_name);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Reports & Exports</h1>
        <p className="text-sm text-slate-500">Generate and download CSV, Excel, and PDF reports from live database records</p>
      </div>

      <form onSubmit={handleGenerate} className="card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 items-end">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Report Type</label>
          <select value={reportType} onChange={(e) => setReportType(e.target.value)} className="input-field">
            <option value="monthly">Monthly Financial</option>
            <option value="annual">Annual Financial</option>
            <option value="expense">Expense Report</option>
            <option value="income">Income Report</option>
            <option value="investment">Investment Report</option>
            <option value="budget">Budget Report</option>
            <option value="cash_flow">Cash Flow Report</option>
            <option value="net_worth">Net Worth Report</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Format</label>
          <select
            value={exportFormat}
            onChange={(e) => setExportFormat(e.target.value as "csv" | "xlsx" | "pdf")}
            className="input-field"
          >
            <option value="csv">CSV (.csv)</option>
            <option value="xlsx">Excel (.xlsx)</option>
            <option value="pdf">PDF (.pdf)</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Start Date</label>
          <input type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} className="input-field" />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">End Date</label>
          <input type="date" required value={endDate} onChange={(e) => setEndDate(e.target.value)} className="input-field" />
        </div>

        <button type="submit" disabled={generating} className="btn-primary w-full">
          <FileSpreadsheet className="h-4 w-4" />
          <span>{generating ? "Generating..." : "Generate Report"}</span>
        </button>
      </form>

      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} onRetry={loadReports} />
      ) : reports.length === 0 ? (
        <EmptyState title="No reports generated yet" description="Select a report type, format, and date range above to export." />
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Format</th>
                <th className="px-4 py-3">Size</th>
                <th className="px-4 py-3">Generated</th>
                <th className="px-4 py-3 text-right">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {reports.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">{r.title}</td>
                  <td className="px-4 py-3 capitalize">{r.report_type.replace(/_/g, " ")}</td>
                  <td className="px-4 py-3 uppercase font-semibold text-xs">{r.export_format}</td>
                  <td className="px-4 py-3 text-slate-500">{formatBytes(r.file_size_bytes)}</td>
                  <td className="px-4 py-3 text-slate-500">{formatDate(r.created_at)}</td>
                  <td className="px-4 py-3 text-right">
                    <button type="button" onClick={() => handleDownload(r)} className="btn-secondary py-1 px-3 text-xs">
                      <Download className="h-3.5 w-3.5" />
                      <span>Download</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
