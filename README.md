# FinSight – Financial Analytics Platform

FinSight is a full-stack financial analytics and portfolio management web application built with **React + TypeScript + Vite + Tailwind CSS + Recharts** on the frontend and **Python + FastAPI + Pandas + SQLAlchemy + Alembic + PostgreSQL** on the backend.

---

## Core Modules

- **Authentication & User Management**: Registration, Login/Logout, JWT Access & Refresh Token Rotation, Forgot/Reset Password, Email Verification, Profile Management, Password Change, Session Tracking/Revocation, Account Deactivation, Bcrypt Hashing.
- **Role-Based Access Control (RBAC)**: 5 canonical roles (`super_admin`, `admin`, `financial_manager`, `analyst`, `standard_user`), 26 granular permissions, resource ownership & organization isolation, immutable audit logging.
- **Financial Dashboard**: Real-time DB-calculated KPIs (Income, Expenses, Current Balance, Monthly Savings, Investments, Net Worth), Recharts visualizations, date-range & granularity filters (`monthly`, `quarterly`, `yearly`), currency selector, CSV export, and clearly labeled Demo Data seeding.
- **Transactions, Expenses & Income**: Full CRUD, search, multi-filter (type, category, payment method, date range, amount range), pagination, sorting, attachments, bulk CSV import, and recurring transaction rules.
- **Investment Portfolio**: Stocks, Mutual Funds, ETFs, Fixed Deposits, Recurring Deposits, Bonds, Gold, Other. Separate tracking of **realized** vs **unrealized** P&L, portfolio allocation, and explicit valuation source attribution (`manual`, `imported`, `external_api`).
- **Budgets & Financial Goals**: Monthly/annual/custom budgets, category allocations, utilization %, overspending alerts with Notifications, savings goals, contributions, completion %, and required monthly savings.
- **Pandas Analytics Engine & Reports**: Cash flow analysis, savings & growth rates, MoM & YoY comparisons, linear-regression forecasting, z-score anomaly detection, financial ratios, and **CSV / Excel (.xlsx) / PDF** exports.

---

## Local Development Setup (Windows / macOS / Linux)

### 1. Environment Configuration
```bash
cp .env.example .env
# For instant local dev without PostgreSQL running, set in backend/.env or environment:
# DATABASE_URL=sqlite:///./finsight.db
```

### 2. Backend Setup & Execution
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Interactive Swagger API Docs: `http://localhost:8000/docs`
- ReDoc API Docs: `http://localhost:8000/redoc`
- Default Super Admin (bootstrapped on startup): `admin@finsight.com` / `Admin@FinSight123!`

### 3. Frontend Setup & Execution
```bash
cd frontend
npm install
npm run dev
```
- Web Application: `http://localhost:5173`

### 4. Docker Compose (PostgreSQL + Backend + Frontend)
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- PostgreSQL: `localhost:5432`

---

## Running Tests
```bash
# Backend Pytest suite
cd backend
pytest -c pytest.ini tests/ -v

# Frontend Vitest suite
cd frontend
npm run test

# Frontend TypeScript & Vite build check
npm run build

# Playwright E2E suite (with frontend/backend running)
npm run test:e2e
```
