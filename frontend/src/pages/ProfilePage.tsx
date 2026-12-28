import React, { useEffect, useState } from "react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { ConfirmDialog } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../utils/formatters";

interface SessionItem {
  id: string;
  session_id: string;
  user_agent?: string | null;
  ip_address?: string | null;
  expires_at: string;
  is_revoked: boolean;
  created_at: string;
}

export const ProfilePage: React.FC = () => {
  const { user, refreshUser, logout } = useAuth();
  const { showToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [preferredCurrency, setPreferredCurrency] = useState(user?.preferred_currency || "USD");
  const [timezone, setTimezone] = useState(user?.timezone || "UTC");
  const [phone, setPhone] = useState(user?.phone || "");
  const [jobTitle, setJobTitle] = useState(user?.job_title || "");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [deactivateOpen, setDeactivateOpen] = useState(false);

  const loadSessions = async () => {
    try {
      const res = await apiClient.get<SessionItem[]>("/auth/sessions");
      setSessions(res.data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadSessions();
  }, []);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.put("/auth/profile", {
        full_name: fullName,
        preferred_currency: preferredCurrency,
        timezone,
        phone: phone || null,
        job_title: jobTitle || null,
      });
      await refreshUser();
      showToast("Profile updated", "success");
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      showToast("Password changed successfully", "success");
      setCurrentPassword("");
      setNewPassword("");
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleRevokeSession = async (id: string) => {
    await apiClient.delete(`/auth/sessions/${id}`);
    showToast("Session revoked", "success");
    await loadSessions();
  };

  const handleDeactivate = async () => {
    await apiClient.post("/auth/deactivate");
    await logout(true);
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Profile & Security</h1>
        <p className="text-sm text-slate-500">Manage personal details, password, and active login sessions</p>
      </div>

      <form onSubmit={handleSaveProfile} className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">Personal Details</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
            <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Preferred Currency</label>
            <select value={preferredCurrency} onChange={(e) => setPreferredCurrency(e.target.value)} className="input-field">
              {["USD", "EUR", "GBP", "INR", "CAD", "AUD", "JPY"].map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
            <input value={phone} onChange={(e) => setPhone(e.target.value)} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Job Title</label>
            <input value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} className="input-field" />
          </div>
        </div>
        <button type="submit" className="btn-primary">Save Profile</button>
      </form>

      <form onSubmit={handleChangePassword} className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">Change Password</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Current Password</label>
            <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">New Password</label>
            <input type="password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="input-field" />
          </div>
        </div>
        <button type="submit" className="btn-secondary">Update Password</button>
      </form>

      <div className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">Active & Recent Sessions</h2>
        <div className="divide-y divide-slate-100">
          {sessions.map((s) => (
            <div key={s.id} className="py-2.5 flex items-center justify-between text-sm">
              <div>
                <div className="font-medium text-slate-800">{s.user_agent || "API / Browser Session"}</div>
                <div className="text-xs text-slate-500">
                  IP: {s.ip_address || "unknown"} • Created {formatDate(s.created_at)} •{" "}
                  {s.is_revoked ? "Revoked" : "Active"}
                </div>
              </div>
              {!s.is_revoked && (
                <button type="button" onClick={() => handleRevokeSession(s.id)} className="btn-secondary py-1 px-3 text-xs">
                  Revoke
                </button>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="card border-red-200 p-6 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-red-900">Deactivate Account</h3>
          <p className="text-xs text-red-700">Disable your account and revoke all active sessions.</p>
        </div>
        <button type="button" onClick={() => setDeactivateOpen(true)} className="btn-danger">
          Deactivate
        </button>
      </div>

      <ConfirmDialog
        open={deactivateOpen}
        title="Deactivate Account"
        message="You will be signed out immediately and unable to sign back in until an administrator reactivates your account."
        confirmLabel="Deactivate"
        onConfirm={handleDeactivate}
        onCancel={() => setDeactivateOpen(false)}
      />
    </div>
  );
};
