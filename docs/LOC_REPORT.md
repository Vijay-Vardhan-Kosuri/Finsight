# FinSight Lines of Code (LOC) Report

Measured via `python scripts/verify_metrics.py` (excluding `node_modules`, `dist`, `__pycache__`, `.git`, `package-lock.json`, and build artifacts):

| Category | Meaningful Source LOC |
|----------|----------------------|
| Backend Source (`backend/app/`, `backend/alembic/`) | 5,851 |
| Frontend Source (`frontend/src/` non-test) | 3,855 |
| Test Suite (`backend/tests/`, `frontend/src/**/*.test.*`, `frontend/e2e/`) | 5,465 |
| Configuration & CI (`.github/workflows/`, Dockerfiles, configs) | 509 |
| **Total Meaningful LOC** | **15,680** |

> Note: We prioritized clean, modular, non-duplicated production code without artificial padding.
