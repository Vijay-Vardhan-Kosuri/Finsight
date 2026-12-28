# FinSight Functional Acceptance Checklist

- [x] **Authentication**: Registration, Login, JWT access & refresh rotation, Logout, Forgot/Reset Password, Email Verification, Profile & Password Change, Session Revocation, Account Deactivation.
- [x] **RBAC**: 5 roles (`super_admin`, `admin`, `financial_manager`, `analyst`, `standard_user`), backend permission dependencies, resource ownership & organization isolation, audit logging.
- [x] **Dashboard**: Live DB KPIs (Income, Expenses, Balance, Monthly Savings, Investments, Net Worth), Recharts charts, date-range & monthly/quarterly/yearly views, currency selector, empty state with explicit Demo Seed button, CSV export.
- [x] **Transactions, Income & Expenses**: Full CRUD, search, filter, sort, pagination, attachments, bulk CSV import, recurring rules, account balance sync & reconciliation.
- [x] **Investments**: 8 asset types, buy/sell/dividend trades, separate realized vs unrealized P&L, portfolio allocation chart, explicit `valuation_source` & `MarketDataProvider` interface (no fabricated live prices).
- [x] **Budgets & Goals**: Monthly/annual/custom budgets, utilization %, overspending alerts + Notifications, savings goals, contributions, completion %, monthly required savings.
- [x] **Pandas Analytics Engine**: Data cleaning, cash flow, savings/growth rates, MoM/YoY, category & weekday patterns, linear forecasting, z-score anomaly detection, financial ratios.
- [x] **Reports & Exports**: CSV, Excel (`.xlsx`), and PDF generation and download for all 8 report types.
- [x] **CI/CD & Containers**: GitHub Actions (`backend-ci.yml`, `frontend-ci.yml`, `integration-tests.yml`, `security-scan.yml`), `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`.
