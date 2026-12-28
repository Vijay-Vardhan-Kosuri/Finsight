# Contributing to FinSight

Thank you for contributing to **FinSight – Financial Analytics Platform**.

## Branching Model
- `main` is the primary protected branch.
- Do **not** create a `develop` branch.
- Create short-lived feature branches from `main` (e.g., `feature/budget-alerts`, `fix/cashflow-rounding`).
- Keep existing feature branches intact.

## Development Workflow
1. Fork or branch from `main`.
2. Set up the backend virtual environment and install `backend/requirements.txt`.
3. Install frontend dependencies in `frontend/` using `npm install`.
4. Run database migrations via `alembic upgrade head`.
5. Write meaningful unit, integration, and E2E tests for every change.
6. Ensure all linters, type checks, and tests pass before opening a Pull Request:
   - Backend: `pytest`, `ruff check`, `mypy`
   - Frontend: `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build`

## Code Quality Standards
- Every backend endpoint must enforce authentication and RBAC permissions independently.
- Never hardcode secrets, credentials, or fake financial data.
- Monetary values must use `Decimal` on the backend and formatted currency helpers on the frontend.
- Keep functions modular, well-typed, and documented with concise docstrings.
