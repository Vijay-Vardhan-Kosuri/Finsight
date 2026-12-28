import React, { useEffect, useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  ArrowLeftRight,
  TrendingUp,
  TrendingDown,
  Briefcase,
  PieChart,
  Activity,
  BarChart3,
  Target,
  FileSpreadsheet,
  Bell,
  UserCircle,
  Settings,
  Users,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { apiClient } from "../api/client";
import { useAuth } from "../context/AuthContext";

const SUPPORTED_CURRENCIES = ["USD", "EUR", "GBP", "INR", "CAD", "AUD", "JPY"];

export const AppLayout: React.FC = () => {
  const { user, logout, currency, setCurrency, hasRole } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    apiClient
      .get("/notifications?unread_only=true")
      .then((res) => setUnreadCount(res.data.unread_count || 0))
      .catch(() => {});
  }, [location.pathname]);

  const navItems = [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/transactions", label: "Transactions", icon: ArrowLeftRight },
    { to: "/income", label: "Income", icon: TrendingUp },
    { to: "/expenses", label: "Expenses", icon: TrendingDown },
    { to: "/investments", label: "Investments", icon: Briefcase },
    { to: "/budgets", label: "Budgets", icon: PieChart },
    { to: "/cash-flow", label: "Cash Flow", icon: Activity },
    { to: "/analytics", label: "Analytics", icon: BarChart3 },
    { to: "/goals", label: "Financial Goals", icon: Target },
    { to: "/reports", label: "Reports", icon: FileSpreadsheet },
    { to: "/notifications", label: "Notifications", icon: Bell, badge: unreadCount },
    { to: "/profile", label: "Profile", icon: UserCircle },
    { to: "/settings", label: "Settings", icon: Settings },
  ];

  if (hasRole("super_admin", "admin")) {
    navItems.push({ to: "/admin/users", label: "User Management", icon: Users });
  }

  const handleLogout = async () => {
    await logout(false);
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Fixed Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-slate-900 text-slate-100 flex flex-col transition-transform lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between h-16 px-5 border-b border-slate-800">
          <Link to="/dashboard" className="flex items-center gap-2.5 font-bold text-lg tracking-tight text-white">
            <span className="h-8 w-8 rounded-lg bg-blue-600 flex items-center justify-center text-sm font-extrabold">
              FS
            </span>
            <span>FinSight</span>
          </Link>
          <button
            type="button"
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" aria-label="Main Navigation">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-blue-600 text-white"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </span>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="rounded-full bg-red-500 px-2 py-0.5 text-xs font-semibold text-white">
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800">
          <div className="text-xs text-slate-400 truncate">{user?.email}</div>
          <div className="text-xs font-medium text-blue-400 capitalize mt-0.5">
            {user?.roles.join(", ").replace(/_/g, " ")}
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="mt-3 w-full flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
          >
            <LogOut className="h-4 w-4" />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between">
          <button
            type="button"
            onClick={() => setSidebarOpen(true)}
            className="lg:hidden rounded-lg p-2 text-slate-600 hover:bg-slate-100"
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="hidden sm:block text-sm text-slate-500">
            Welcome back, <span className="font-semibold text-slate-900">{user?.full_name}</span>
          </div>

          <div className="flex items-center gap-3 ml-auto">
            <label htmlFor="global-currency" className="text-xs font-medium text-slate-500">
              Currency
            </label>
            <select
              id="global-currency"
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 focus:border-blue-500 focus:outline-none"
            >
              {SUPPORTED_CURRENCIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>

            <Link
              to="/notifications"
              className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100"
              aria-label="Notifications"
            >
              <Bell className="h-5 w-5" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 h-2 w-2 rounded-full bg-red-500" />
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
