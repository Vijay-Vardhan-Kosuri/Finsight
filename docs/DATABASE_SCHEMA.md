# FinSight Database Schema Documentation

FinSight uses a normalized relational schema (22 tables) managed via SQLAlchemy 2.0 ORM and Alembic (`backend/alembic/versions/001_initial_schema.py`).

## Design Principles
- **Primary Keys**: UUIDv4 strings (`String(36)`).
- **Monetary Precision**: `NUMERIC(18, 4)` across all balances, amounts, prices, and limits.
- **Timestamps**: UTC `DateTime(timezone=True)` (`created_at`, `updated_at`).
- **Soft Deletion**: `is_deleted` + `deleted_at` on core financial entities.
- **Indexing**: Composite indexes on `(user_id, transaction_date)`, `(transaction_type, transaction_date)`, `(user_id, is_revoked)`, `(actor_user_id, action)`, etc.

## Tables
1. `users` – User accounts, credentials, currency/timezone preferences, verification & reset tokens.
2. `roles` – Canonical RBAC roles (`super_admin`, `admin`, `financial_manager`, `analyst`, `standard_user`) + custom roles.
3. `permissions` – Granular `module:action` permission codes.
4. `user_roles` – Many-to-many user-to-role assignments.
5. `role_permissions` – Many-to-many role-to-permission assignments.
6. `refresh_tokens` – Hashed refresh tokens with session IDs and rotation/revocation state.
7. `organizations` – Multi-user business or household organizations.
8. `organization_memberships` – Scoped organization roles (`owner`, `financial_manager`, `analyst`, `member`).
9. `financial_accounts` – Checking, savings, credit card, cash, investment, and business accounts.
10. `expense_categories` – System and user-defined expense categories.
11. `income_categories` – System and user-defined income categories.
12. `transactions` – Income, expense, and transfer ledger entries.
13. `recurring_transactions` – Scheduled recurring income/expense rules.
14. `investments` – Asset holdings with explicit `valuation_source` (`manual`, `imported`, `external_api`).
15. `investment_transactions` – Buy, sell, dividend, and valuation update history.
16. `budgets` – Monthly, annual, and custom budgets with alert thresholds.
17. `budget_categories` – Category-level budget allocations.
18. `financial_goals` – Savings and milestone goals.
19. `goal_contributions` – Individual goal contribution records.
20. `reports` – Generated CSV, Excel, and PDF report metadata.
21. `notifications` – Budget alerts, goal milestones, and security notifications.
22. `audit_logs` – Immutable security and financial action audit trail.
23. `system_settings` – Super Admin key-value platform configuration.
