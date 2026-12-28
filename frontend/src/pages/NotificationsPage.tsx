import React, { useCallback, useEffect, useState } from "react";
import { CheckCheck } from "lucide-react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { EmptyState, ErrorState, LoadingState } from "../components/Common";
import { useToast } from "../context/ToastContext";
import type { NotificationItem } from "../types";
import { formatDate } from "../utils/formatters";

export const NotificationsPage: React.FC = () => {
  const { showToast } = useToast();
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get("/notifications");
      setItems(res.data.items || []);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const markAllRead = async () => {
    await apiClient.post("/notifications/read-all");
    showToast("All notifications marked as read", "success");
    await loadNotifications();
  };

  const markOneRead = async (id: string) => {
    await apiClient.post(`/notifications/${id}/read`);
    await loadNotifications();
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={loadNotifications} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Notifications</h1>
          <p className="text-sm text-slate-500">Budget alerts, goal milestones, and security events</p>
        </div>
        {items.some((n) => !n.is_read) && (
          <button type="button" onClick={markAllRead} className="btn-secondary">
            <CheckCheck className="h-4 w-4" />
            <span>Mark all read</span>
          </button>
        )}
      </div>

      {items.length === 0 ? (
        <EmptyState title="No notifications" description="You are all caught up." />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              className={`card p-4 flex items-start justify-between gap-4 ${
                !n.is_read ? "border-l-4 border-l-blue-600" : "opacity-80"
              }`}
            >
              <div>
                <div className="font-semibold text-slate-900 text-sm">{n.title}</div>
                <p className="text-sm text-slate-600 mt-0.5">{n.message}</p>
                <div className="text-xs text-slate-400 mt-1">{formatDate(n.created_at)}</div>
              </div>
              {!n.is_read && (
                <button type="button" onClick={() => markOneRead(n.id)} className="btn-secondary py-1 px-3 text-xs shrink-0">
                  Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
