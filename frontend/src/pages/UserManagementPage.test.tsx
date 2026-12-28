import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { UserManagementPage } from "./UserManagementPage";
import { apiClient } from "../api/client";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    currency: "USD",
    user: {
      id: "u1",
      email: "admin@example.com",
      full_name: "Admin User",
      preferred_currency: "USD",
      timezone: "UTC",
      roles: ["super_admin"],
      permissions: [],
    },
    hasRole: () => true,
    hasPermission: () => true,
    refreshUser: vi.fn(),
    logout: vi.fn(),
  }),
}));

vi.mock("../context/ToastContext", () => ({
  useToast: () => ({ showToast: vi.fn() }),
}));

describe("UserManagementPage", () => {
  it("renders User & RBAC Management heading after data loads", async () => {
    vi.spyOn(apiClient, "get").mockImplementation((url: string) => {
      if (url.includes("/investments/summary")) {
        return Promise.resolve({
          data: {
            total_invested: 0,
            total_current_valuation: 0,
            total_unrealized_gain: 0,
            total_realized_gain: 0,
            overall_return_pct: 0,
            holdings_count: 0,
            allocation: [],
          },
        });
      }
      if (url.includes("/cash-flow")) {
        return Promise.resolve({
          data: {
            total_inflows: 0,
            total_outflows: 0,
            net_cash_flow: 0,
            savings_rate_pct: 0,
            income_growth_rate_pct: 0,
            expense_growth_rate_pct: 0,
            series: [],
          },
        });
      }
      if (url.includes("/analytics")) {
        return Promise.resolve({
          data: {
            kpis: {
              total_income: 0,
              total_expenses: 0,
              net_savings: 0,
              savings_rate_pct: 0,
              avg_daily_expense: 0,
              avg_transaction_size: 0,
              top_expense_category: null,
              investment_roi_pct: 0,
            },
            mom_comparison: { income_change_pct: 0, expense_change_pct: 0 },
            yoy_comparison: { income_change_pct: 0, expense_change_pct: 0 },
            category_breakdown: [],
            expense_patterns: [],
          },
        });
      }
      if (url.includes("/transactions") || url.includes("/reports") || url.includes("/notifications") || url.includes("/users")) {
        return Promise.resolve({ data: { items: [], total: 0, total_pages: 1, unread_count: 0 } });
      }
      return Promise.resolve({ data: [] });
    });

    render(
      <MemoryRouter>
        <UserManagementPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /User & RBAC Management/i })).toBeInTheDocument();
    });
  });
});
