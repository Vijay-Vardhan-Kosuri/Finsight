# FinSight API Documentation

Base URL: `/api/v1`  
Interactive OpenAPI (Swagger) UI: `http://localhost:8000/docs`  
ReDoc UI: `http://localhost:8000/redoc`

## Authentication
All protected endpoints require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| POST | `/auth/register` | Register a new standard user | Public |
| POST | `/auth/login` | Authenticate & receive access + refresh tokens | Public |
| POST | `/auth/refresh` | Rotate refresh token | Public |
| POST | `/auth/logout` | Revoke current or all sessions | Authenticated |
| POST | `/auth/forgot-password` | Request password reset token | Public |
| POST | `/auth/reset-password` | Reset password with token | Public |
| POST | `/auth/verify-email` | Verify email token | Public |
| GET | `/auth/me` | Current user profile, roles & permissions | Authenticated |
| PUT | `/auth/profile` | Update user profile | Authenticated |
| POST | `/auth/change-password` | Change password | Authenticated |
| GET | `/auth/sessions` | List active/recent sessions | Authenticated |
| DELETE | `/auth/sessions/{id}` | Revoke specific session | Authenticated |
| POST | `/auth/deactivate` | Deactivate own account | Authenticated |

## RBAC, Users & System
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET / POST | `/users` | List or create users | `users:read` / `users:write` |
| PUT | `/users/{id}` | Update user status or roles | `users:write` |
| GET / POST | `/roles` | List or create roles | `roles:read` / `roles:manage` |
| PUT / DELETE | `/roles/{id}` | Update or delete custom role | `roles:manage` |
| GET | `/permissions` | List all permissions | `roles:read` |
| GET | `/audit-logs` | Query immutable audit logs | `audit:read` |
| GET / PUT | `/settings/{key}` | View/update system settings | `system:settings` |

## Financial Accounts, Transactions & Organizations
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET / POST | `/accounts` | List or create accounts | `accounts:read` / `accounts:manage` |
| GET | `/accounts/reconcile` | Reconcile balances vs ledger | `accounts:read` |
| GET / POST | `/transactions` | Filter/search/paginate or create | `transactions:read` / `transactions:write` |
| GET / PUT / DELETE | `/transactions/{id}` | Read, update, or soft-delete | `transactions:read/write/delete` |
| POST | `/transactions/{id}/attachment` | Upload receipt attachment | `transactions:write` |
| POST | `/transactions/bulk-import` | Bulk CSV transaction import | `transactions:write` |
| GET / POST | `/recurring` | List or create recurring rules | `transactions:read` / `transactions:write` |
| POST | `/recurring/{id}/execute` | Execute recurring rule now | `transactions:write` |

## Investments, Budgets, Goals, Analytics & Reports
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET / POST | `/investments` | List or create holdings | `investments:read` / `investments:manage` |
| GET | `/investments/summary` | Portfolio totals & allocation | `investments:read` |
| POST | `/investments/{id}/trade` | Record buy, sell, or dividend | `investments:manage` |
| GET / POST | `/budgets` | List with utilization or create | `budgets:read` / `budgets:manage` |
| GET / POST | `/goals` | List or create savings goals | `goals:read` / `goals:manage` |
| POST | `/goals/{id}/contributions` | Record goal contribution | `goals:manage` |
| GET | `/dashboard` | Aggregated dashboard KPIs & charts | `analytics:read` |
| GET | `/cash-flow` | Pandas cash-flow & savings metrics | `analytics:read` |
| GET | `/analytics` | Full Pandas trends & MoM/YoY | `analytics:read` |
| GET | `/analytics/forecast` | Linear cash-flow projection | `analytics:read` |
| GET | `/analytics/anomalies` | Z-score expense anomaly detection | `analytics:read` |
| GET | `/analytics/ratios` | Financial health ratios | `analytics:read` |
| GET / POST | `/reports` / `/reports/generate` | List or generate CSV/XLSX/PDF | `reports:read` / `reports:export` |
| GET | `/reports/{id}/download` | Download generated report file | `reports:export` |
