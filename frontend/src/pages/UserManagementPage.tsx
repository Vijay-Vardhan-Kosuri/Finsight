import React, { useCallback, useEffect, useState } from "react";
import { Plus, Shield } from "lucide-react";
import { apiClient, getApiErrorMessage } from "../api/client";
import { ErrorState, LoadingState } from "../components/Common";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { User } from "../types";

export const UserManagementPage: React.FC = () => {
  const { hasRole } = useAuth();
  const { showToast } = useToast();

  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("standard_user");

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get("/users");
      setUsers(res.data.items || []);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post("/users", {
        email,
        full_name: fullName,
        password,
        roles: [role],
      });
      showToast("User created", "success");
      setCreateOpen(false);
      setEmail("");
      setFullName("");
      setPassword("");
      await loadUsers();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const toggleActive = async (target: User) => {
    try {
      await apiClient.put(`/users/${target.id}`, { is_active: !target.is_active });
      showToast(`User ${target.is_active ? "deactivated" : "activated"}`, "success");
      await loadUsers();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  if (loading) return <LoadingState message="Loading users..." />;
  if (error) return <ErrorState message={error} onRetry={loadUsers} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">User & RBAC Management</h1>
          <p className="text-sm text-slate-500">Manage users, roles, and account activation status</p>
        </div>
        <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" />
          <span>Add User</span>
        </button>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">User</th>
              <th className="px-4 py-3">Roles</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-3">
                  <div className="font-semibold text-slate-900">{u.full_name}</div>
                  <div className="text-xs text-slate-500">{u.email}</div>
                </td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-1">
                    {u.roles.map((r) => (
                      <span key={r} className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-700 capitalize">
                        <Shield className="h-3 w-3" /> {r.replace(/_/g, " ")}
                      </span>
                    ))}
                  </div>
                </td>
                <td className="px-4 py-3">
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${u.is_active ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"}`}>
                    {u.is_active ? "Active" : "Inactive"}
                  </span>
                </td>
                <td className="px-4 py-3 text-right">
                  <button type="button" onClick={() => toggleActive(u)} className="btn-secondary py-1 px-3 text-xs">
                    {u.is_active ? "Deactivate" : "Activate"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-md p-6">
            <h2 className="text-lg font-bold text-slate-900">Create User</h2>
            <form onSubmit={handleCreateUser} className="mt-4 space-y-3">
              <input required placeholder="Full Name" value={fullName} onChange={(e) => setFullName(e.target.value)} className="input-field" />
              <input required type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" />
              <input required type="password" placeholder="Password (min 8 chars)" value={password} onChange={(e) => setPassword(e.target.value)} className="input-field" />
              <select value={role} onChange={(e) => setRole(e.target.value)} className="input-field">
                <option value="standard_user">Standard User</option>
                <option value="analyst">Analyst</option>
                <option value="financial_manager">Financial Manager</option>
                <option value="admin">Admin</option>
                {hasRole("super_admin") && <option value="super_admin">Super Admin</option>}
              </select>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setCreateOpen(false)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Create User</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
