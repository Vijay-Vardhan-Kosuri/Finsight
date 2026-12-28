# FinSight Test Inventory Report

Measured via `python scripts/verify_metrics.py`:

| Test Suite | File Count | Framework |
|------------|------------|-----------|
| Backend Unit, API, RBAC, Analytics & Export Tests (`backend/tests/test_*.py`) | 83 | Pytest + FastAPI TestClient / HTTPX |
| Frontend Component, Page, Form & Utility Tests (`frontend/src/**/*.test.ts(x)`) | 50 | Vitest + React Testing Library |
| End-to-End Browser Specs (`frontend/e2e/*.spec.ts`) | 10 | Playwright |
| **Total Test Files** | **143** | **(Within required 100–199 range)** |
