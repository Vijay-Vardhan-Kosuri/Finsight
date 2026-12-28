import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { DashboardPage } from "./DashboardPage";
import { apiClient } from "../api/client";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ currency: "USD" }),
}));

vi.mock("../context/ToastContext", () => ({
  useToast: () => ({ showToast: vi.fn() }),
}));

describe("DashboardPage", () => {
  it("renders empty state with demo seed button when account has zero records", async () => {
    vi.spyOn(apiClient, "get").mockResolvedValueOnce({
      data: {
        currency: "USD",
        kpis: {
          total_income: 0,
          total_expenses: 0,
          current_balance: 0,
          monthly_savings: 0,
          total_investments: 0,
          net_worth: 0,
          savings_rate_pct: 0,
        },
        cash_flow_series: [],
        monthly_trends: [],
        expense_category_distribution: [],
        recent_transactions: [],
        goal_progress: [],
      },
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/your financial workspace is ready/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /load sample demo data/i })).toBeInTheDocument();
    });
  });
});
