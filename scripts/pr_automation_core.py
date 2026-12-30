"""Shared PR catalog and Git/GitHub automation engine for FinSight (PR 001 - PR 110)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
import re
import ssl
import subprocess
import sys
import time
from typing import List, Optional
from urllib import error, request


@dataclass(frozen=True)
class PRSpec:
    number: int
    phase: str
    title: str
    implementation: List[str]
    commit_message: str
    owner: str  # "dev1" or "dev2"

    @property
    def branch_name(self) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", self.title.lower()).strip("-")[:48].strip("-")
        return f"feature/pr-{self.number:03d}-{slug}"

    @property
    def pr_title(self) -> str:
        return f"PR {self.number:03d}: {self.title}"

    @property
    def pr_body(self) -> str:
        bullets = "\n".join(f"- {item}" for item in self.implementation)
        return (
            f"### {self.phase}\n\n"
            f"**{self.pr_title}**\n\n"
            f"#### Implementation\n{bullets}\n\n"
            f"#### Commit\n`{self.commit_message}`\n"
        )


def _p(
    num: int,
    phase: str,
    title: str,
    impl: List[str],
    commit: str,
) -> PRSpec:
    # Alternating ownership across all 10 phases: Dev 1 = odd PRs (55), Dev 2 = even PRs (55)
    owner = "dev1" if num % 2 == 1 else "dev2"
    return PRSpec(number=num, phase=phase, title=title, implementation=impl, commit_message=commit, owner=owner)


P1 = "PHASE 1: PROJECT FOUNDATION AND ARCHITECTURE"
P2 = "PHASE 2: DATABASE DESIGN AND CORE DATA MODELS"
P3 = "PHASE 3: AUTHENTICATION AND SECURITY"
P4 = "PHASE 4: RBAC AND ADMINISTRATION"
P5 = "PHASE 5: TRANSACTION, INCOME AND EXPENSE MANAGEMENT"
P6 = "PHASE 6: INVESTMENTS AND BUDGET MANAGEMENT"
P7 = "PHASE 7: FINANCIAL ANALYTICS ENGINE"
P8 = "PHASE 8: DASHBOARD, VISUALIZATION AND FRONTEND"
P9 = "PHASE 9: REPORTING, EXPORTS AND NOTIFICATIONS"
P10 = "PHASE 10: TESTING, CI/CD, DOCUMENTATION AND RELEASE"

PR_CATALOG: List[PRSpec] = [
    # PHASE 1 (001 - 011)
    _p(1, P1, "Initialize FinSight repository structure", ["Create backend, frontend, database, docs, and scripts directories.", "Add README.md and LICENSE.", "Add .gitignore.", "Establish the initial project architecture."], "chore: initialize FinSight project structure"),
    _p(2, P1, "Configure Python backend environment", ["Create Python virtual environment instructions.", "Add requirements.txt.", "Configure Python dependencies.", "Establish backend package structure."], "chore(backend): configure Python development environment"),
    _p(3, P1, "Initialize FastAPI application", ["Create FastAPI application entry point.", "Configure application metadata.", "Add health-check endpoint.", "Configure API startup and shutdown events."], "feat(backend): initialize FastAPI application"),
    _p(4, P1, "Initialize React frontend with Vite", ["Create React and TypeScript application.", "Configure Vite.", "Establish frontend source structure.", "Add initial application entry point."], "chore(frontend): initialize React and Vite application"),
    _p(5, P1, "Configure frontend routing", ["Install React Router.", "Create route configuration.", "Add initial application layout.", "Configure fallback routes."], "feat(frontend): configure application routing"),
    _p(6, P1, "Establish backend configuration management", ["Add environment variable configuration.", "Configure development and production settings.", "Add .env.example.", "Validate required environment variables."], "feat(backend): implement environment configuration"),
    _p(7, P1, "Configure PostgreSQL connectivity", ["Configure SQLAlchemy.", "Establish PostgreSQL connection management.", "Implement database session handling.", "Add database connectivity validation."], "feat(database): configure PostgreSQL connectivity"),
    _p(8, P1, "Introduce SQLAlchemy base models", ["Create reusable database model base.", "Add common timestamps.", "Configure primary key conventions.", "Establish shared model utilities."], "feat(database): introduce reusable SQLAlchemy model base"),
    _p(9, P1, "Configure Alembic migrations", ["Initialize Alembic.", "Configure model metadata integration.", "Add migration execution configuration.", "Document migration commands."], "chore(database): configure Alembic migrations"),
    _p(10, P1, "Implement centralized application logging", ["Configure structured logging.", "Add request logging.", "Configure log levels.", "Add application error logging."], "feat(core): implement centralized application logging"),
    _p(11, P1, "Establish common API response and exception handling", ["Create standardized API error responses.", "Add global exception handlers.", "Configure validation error responses.", "Establish consistent HTTP status handling."], "feat(api): standardize response and exception handling"),

    # PHASE 2 (012 - 022)
    _p(12, P2, "Implement user database model", ["Create user model.", "Add email uniqueness.", "Add account status.", "Add timestamps."], "feat(users): introduce user database model"),
    _p(13, P2, "Implement RBAC role and permission models", ["Create roles table.", "Create permissions table.", "Add role-permission relationships.", "Add user-role relationships."], "feat(rbac): introduce role and permission models"),
    _p(14, P2, "Implement financial account model", ["Create financial accounts.", "Add account ownership.", "Add account types.", "Add currency configuration."], "feat(accounts): implement financial account model"),
    _p(15, P2, "Implement transaction database model", ["Create transaction records.", "Add transaction types.", "Add amount and transaction date.", "Add account relationships."], "feat(transactions): introduce financial transaction model"),
    _p(16, P2, "Implement expense category model", ["Create expense categories.", "Add default categories.", "Support custom user categories."], "feat(expenses): introduce expense category management model"),
    _p(17, P2, "Implement income category model", ["Create income categories.", "Add default income classifications.", "Support custom income categories."], "feat(income): introduce income category model"),
    _p(18, P2, "Implement investment portfolio models", ["Create investment holdings model.", "Add investment asset types.", "Create investment transaction model.", "Establish portfolio relationships."], "feat(investments): introduce portfolio database models"),
    _p(19, P2, "Implement budget database models", ["Create budgets.", "Create budget category allocations.", "Add budget periods.", "Establish transaction relationships."], "feat(budgets): introduce budget database models"),
    _p(20, P2, "Implement financial goal models", ["Create financial goals.", "Add target amounts and dates.", "Create goal contribution records.", "Establish user ownership."], "feat(goals): introduce financial goal database models"),
    _p(21, P2, "Implement audit log and notification models", ["Create audit log model.", "Create notification model.", "Add event timestamps.", "Establish user relationships."], "feat(core): introduce audit and notification models"),
    _p(22, P2, "Add database indexes and integrity constraints", ["Add indexes for transaction queries.", "Add foreign key constraints.", "Add unique constraints.", "Add monetary precision rules.", "Validate database relationships."], "perf(database): optimize indexes and integrity constraints"),

    # PHASE 3 (023 - 033)
    _p(23, P3, "Implement secure password hashing", ["Add password hashing utilities.", "Implement password verification.", "Configure secure hashing parameters."], "feat(auth): implement secure password hashing"),
    _p(24, P3, "Implement user registration API", ["Add registration endpoint.", "Validate registration data.", "Prevent duplicate accounts.", "Persist user information."], "feat(auth): implement user registration endpoint"),
    _p(25, P3, "Implement user login API", ["Validate credentials.", "Authenticate registered users.", "Return authentication tokens.", "Handle invalid login attempts."], "feat(auth): implement user login endpoint"),
    _p(26, P3, "Implement JWT access token management", ["Generate access tokens.", "Validate token signatures.", "Implement token expiration.", "Add token claims."], "feat(auth): implement JWT access token management"),
    _p(27, P3, "Implement refresh token rotation", ["Generate refresh tokens.", "Rotate refresh tokens.", "Revoke previous tokens.", "Handle expired refresh sessions."], "feat(auth): implement refresh token rotation"),
    _p(28, P3, "Implement logout and session revocation", ["Revoke active refresh sessions.", "Implement logout endpoint.", "Handle invalidated sessions."], "feat(auth): implement secure logout and session revocation"),
    _p(29, P3, "Implement forgot-password workflow", ["Generate password reset tokens.", "Add reset request endpoint.", "Implement token expiration.", "Prevent token reuse."], "feat(auth): implement password recovery workflow"),
    _p(30, P3, "Implement password reset functionality", ["Validate reset tokens.", "Update password securely.", "Revoke existing sessions where appropriate."], "feat(auth): implement password reset functionality"),
    _p(31, P3, "Implement user profile management", ["Retrieve user profile.", "Update profile information.", "Validate editable fields.", "Protect sensitive account fields."], "feat(users): implement profile management"),
    _p(32, P3, "Implement API rate limiting and security headers", ["Configure request rate limits.", "Add security headers.", "Configure trusted hosts where appropriate.", "Improve authentication endpoint protection."], "feat(security): implement API rate limiting and security headers"),
    _p(33, P3, "Implement centralized authentication dependencies", ["Create reusable current-user dependency.", "Protect private API endpoints.", "Standardize unauthorized responses."], "feat(auth): centralize authenticated API dependencies"),

    # PHASE 4 (034 - 044)
    _p(34, P4, "Define application role hierarchy", ["Configure Super Admin.", "Configure Admin.", "Configure Financial Manager.", "Configure Analyst.", "Configure Standard User."], "feat(rbac): define application role hierarchy"),
    _p(35, P4, "Implement permission assignment service", ["Create permission assignment logic.", "Associate permissions with roles.", "Support permission revocation."], "feat(rbac): implement role permission assignment service"),
    _p(36, P4, "Implement backend role authorization", ["Add reusable role dependencies.", "Restrict protected endpoints.", "Handle unauthorized role access."], "feat(rbac): enforce backend role authorization"),
    _p(37, P4, "Implement permission-based authorization", ["Validate permissions independently of frontend visibility.", "Support multiple permissions per operation.", "Handle missing permissions."], "feat(rbac): implement permission-based API authorization"),
    _p(38, P4, "Implement financial record ownership validation", ["Validate user ownership.", "Prevent cross-user record access.", "Apply ownership checks to financial resources."], "feat(security): enforce financial resource ownership"),
    _p(39, P4, "Implement organization-level data isolation", ["Add organization membership validation.", "Restrict organization resources.", "Support assigned financial account access."], "feat(security): implement organization data isolation"),
    _p(40, P4, "Implement Super Admin user management", ["List users.", "Create users.", "Update user status.", "Assign roles.", "Disable accounts."], "feat(admin): implement Super Admin user management"),
    _p(41, P4, "Implement administrative user management", ["Add authorized user search.", "Add account status management.", "Restrict administrative operations."], "feat(admin): implement administrative user management"),
    _p(42, P4, "Implement role management interface", ["Display application roles.", "Display role permissions.", "Implement authorized role assignment.", "Add role update controls."], "feat(rbac): implement role management interface"),
    _p(43, P4, "Implement audit event recording", ["Record authentication events.", "Record financial modifications.", "Record administrative operations.", "Store actor and timestamp information."], "feat(audit): record security and financial events"),
    _p(44, P4, "Implement RBAC frontend route protection", ["Add protected routes.", "Add role-aware navigation.", "Hide unauthorized actions.", "Handle forbidden page access."], "feat(rbac): implement role-aware frontend navigation"),

    # PHASE 5 (045 - 055)
    _p(45, P5, "Implement transaction creation API", ["Add transaction creation endpoint.", "Validate amounts and dates.", "Associate transactions with financial accounts."], "feat(transactions): implement transaction creation API"),
    _p(46, P5, "Implement transaction retrieval and pagination", ["Retrieve authorized transactions.", "Add pagination.", "Add sorting.", "Support transaction detail retrieval."], "feat(transactions): implement transaction retrieval and pagination"),
    _p(47, P5, "Implement transaction update functionality", ["Update transaction information.", "Validate ownership.", "Preserve audit history."], "feat(transactions): implement transaction update functionality"),
    _p(48, P5, "Implement transaction deletion functionality", ["Add authorized deletion.", "Implement appropriate soft-delete behavior.", "Record deletion audit events."], "feat(transactions): implement transaction deletion"),
    _p(49, P5, "Implement transaction search and filtering", ["Search transaction descriptions.", "Filter by category.", "Filter by date.", "Filter by amount.", "Filter by transaction type."], "feat(transactions): implement advanced search and filtering"),
    _p(50, P5, "Implement expense management APIs", ["Add expense creation.", "Retrieve expenses.", "Update expenses.", "Delete expenses."], "feat(expenses): implement expense management APIs"),
    _p(51, P5, "Implement expense category customization", ["Create custom categories.", "Rename categories.", "Restrict category deletion when referenced.", "Support user-specific categories."], "feat(expenses): support custom expense categories"),
    _p(52, P5, "Implement income management APIs", ["Add income records.", "Retrieve income history.", "Update income.", "Delete income."], "feat(income): implement income management APIs"),
    _p(53, P5, "Implement recurring transaction management", ["Configure recurring transactions.", "Define recurrence frequency.", "Track next execution date.", "Handle recurrence status."], "feat(transactions): implement recurring transaction management"),
    _p(54, P5, "Implement bulk transaction CSV import", ["Upload CSV files.", "Validate columns.", "Preview imported records.", "Detect duplicate records.", "Provide import error reports."], "feat(imports): implement CSV transaction import"),
    _p(55, P5, "Implement transaction management frontend", ["Create transaction listing page.", "Add transaction forms.", "Add editing and deletion controls.", "Connect search and filters to APIs.", "Implement pagination."], "feat(frontend): implement transaction management interface"),

    # PHASE 6 (056 - 066)
    _p(56, P6, "Implement investment creation API", ["Add investment holdings.", "Validate asset types.", "Associate investments with accounts."], "feat(investments): implement investment creation API"),
    _p(57, P6, "Implement investment purchase and sale records", ["Record purchases.", "Record sales.", "Track units and prices.", "Validate transaction quantities."], "feat(investments): track investment purchases and sales"),
    _p(58, P6, "Implement portfolio valuation calculations", ["Calculate invested capital.", "Calculate current portfolio valuation.", "Separate realized and unrealized returns.", "Support manually entered valuations."], "feat(investments): implement portfolio valuation calculations"),
    _p(59, P6, "Implement portfolio allocation analytics", ["Calculate asset allocation.", "Group investments by asset type.", "Calculate portfolio allocation percentages."], "feat(investments): implement portfolio allocation analytics"),
    _p(60, P6, "Implement investment performance history", ["Record historical valuations.", "Calculate period returns.", "Support portfolio performance comparisons."], "feat(investments): implement historical portfolio performance"),
    _p(61, P6, "Implement budget creation and management APIs", ["Create budgets.", "Update budgets.", "Retrieve budgets.", "Delete budgets."], "feat(budgets): implement budget management APIs"),
    _p(62, P6, "Implement category-wise budget allocation", ["Allocate amounts by expense category.", "Validate total budget allocations.", "Support allocation updates."], "feat(budgets): implement category-wise budget allocation"),
    _p(63, P6, "Implement budget utilization calculations", ["Calculate actual expenses.", "Compare spending with budget.", "Calculate utilization percentages.", "Identify overspending."], "feat(budgets): calculate budget utilization and overspending"),
    _p(64, P6, "Implement budget alerts and notifications", ["Configure spending thresholds.", "Generate overspending notifications.", "Store notification history."], "feat(budgets): implement budget threshold notifications"),
    _p(65, P6, "Implement financial goal management APIs", ["Create goals.", "Update target amounts.", "Record contributions.", "Calculate remaining amounts.", "Track completion status."], "feat(goals): implement financial goal management APIs"),
    _p(66, P6, "Implement investment and budget frontend", ["Create investment management pages.", "Create portfolio overview.", "Create budget management pages.", "Implement budget progress indicators.", "Connect all actions to backend APIs."], "feat(frontend): implement investments and budgets interface"),

    # PHASE 7 (067 - 077)
    _p(67, P7, "Establish Pandas analytics service", ["Create analytics module.", "Configure DataFrame processing.", "Add reusable financial data preparation functions."], "feat(analytics): establish Pandas analytics service"),
    _p(68, P7, "Implement financial data cleaning", ["Handle missing values.", "Normalize financial categories.", "Validate transaction data.", "Handle invalid analytical records."], "feat(analytics): implement financial data cleaning"),
    _p(69, P7, "Implement monthly and yearly financial aggregation", ["Aggregate income.", "Aggregate expenses.", "Group transactions by month.", "Generate annual summaries."], "feat(analytics): implement monthly and yearly aggregation"),
    _p(70, P7, "Implement income and expense trend analysis", ["Calculate monthly income trends.", "Calculate monthly expense trends.", "Compare historical periods.", "Calculate growth rates."], "feat(analytics): implement income and expense trend analysis"),
    _p(71, P7, "Implement cash flow analytics", ["Calculate cash inflows.", "Calculate cash outflows.", "Calculate net cash flow.", "Generate cash flow summaries."], "feat(analytics): implement cash flow analytics"),
    _p(72, P7, "Implement savings rate calculations", ["Calculate savings amounts.", "Calculate savings percentages.", "Handle zero-income periods.", "Support period comparisons."], "feat(analytics): implement savings rate calculations"),
    _p(73, P7, "Implement expense category analytics", ["Calculate category totals.", "Rank spending categories.", "Calculate category percentages.", "Compare category trends."], "feat(analytics): implement expense category analysis"),
    _p(74, P7, "Implement financial KPI calculations", ["Calculate total income.", "Calculate total expenses.", "Calculate net worth.", "Calculate savings rate.", "Calculate investment returns."], "feat(analytics): implement financial KPI calculations"),
    _p(75, P7, "Implement period-over-period financial comparisons", ["Month-over-month comparisons.", "Quarter-over-quarter comparisons.", "Year-over-year comparisons.", "Calculate absolute and percentage changes."], "feat(analytics): implement financial period comparisons"),
    _p(76, P7, "Implement financial analytics API endpoints", ["Expose analytical summaries.", "Add date-range filters.", "Validate account ownership.", "Return structured analytical results."], "feat(api): expose financial analytics endpoints"),
    _p(77, P7, "Optimize Pandas analytics processing", ["Optimize DataFrame operations.", "Reduce repeated calculations.", "Improve aggregation efficiency.", "Handle large financial datasets."], "perf(analytics): optimize Pandas processing"),

    # PHASE 8 (078 - 088)
    _p(78, P8, "Implement dashboard KPI APIs", ["Expose income metrics.", "Expose expense metrics.", "Expose balance metrics.", "Expose savings and net worth metrics."], "feat(dashboard): implement financial KPI endpoints"),
    _p(79, P8, "Implement main financial dashboard layout", ["Create dashboard page.", "Add sidebar navigation.", "Add header and content sections.", "Implement responsive layout."], "feat(frontend): implement financial dashboard layout"),
    _p(80, P8, "Implement financial KPI cards", ["Display income.", "Display expenses.", "Display current balance.", "Display savings.", "Display investment value."], "feat(frontend): implement financial KPI cards"),
    _p(81, P8, "Implement income versus expense chart", ["Create monthly comparison chart.", "Connect analytical API.", "Support date-range updates."], "feat(charts): implement income versus expense visualization"),
    _p(82, P8, "Implement expense category distribution chart", ["Create category distribution visualization.", "Display category percentages.", "Support interactive chart tooltips."], "feat(charts): implement expense distribution visualization"),
    _p(83, P8, "Implement cash flow trend chart", ["Display monthly cash flow.", "Differentiate inflows and outflows.", "Support period filters."], "feat(charts): implement cash flow trend visualization"),
    _p(84, P8, "Implement investment portfolio visualization", ["Display portfolio allocation.", "Display investment performance.", "Support asset category filtering."], "feat(charts): implement investment portfolio visualization"),
    _p(85, P8, "Implement dashboard date-range filters", ["Add custom date selection.", "Add monthly, quarterly, and yearly filters.", "Refresh dashboard analytics."], "feat(dashboard): implement interactive date-range filters"),
    _p(86, P8, "Implement financial goal progress dashboard", ["Display goal progress.", "Display target and remaining amounts.", "Display completion percentages."], "feat(dashboard): display financial goal progress"),
    _p(87, P8, "Implement dashboard recent transactions", ["Display recent transactions.", "Add transaction detail navigation.", "Add quick transaction actions."], "feat(dashboard): display recent financial transactions"),
    _p(88, P8, "Implement responsive frontend and loading states", ["Improve mobile layouts.", "Add loading indicators.", "Add empty states.", "Add error states.", "Improve accessibility."], "feat(frontend): improve responsive layouts and loading states"),

    # PHASE 9 (089 - 099)
    _p(89, P9, "Implement monthly financial report generation", ["Generate monthly summaries.", "Include income and expenses.", "Include savings and cash flow.", "Support date selection."], "feat(reports): implement monthly financial reports"),
    _p(90, P9, "Implement annual financial report generation", ["Generate annual summaries.", "Compare yearly income and expenses.", "Display annual savings trends."], "feat(reports): implement annual financial reports"),
    _p(91, P9, "Implement expense report generation", ["Generate category-wise expense reports.", "Include transaction details.", "Support custom date ranges."], "feat(reports): implement expense reports"),
    _p(92, P9, "Implement investment report generation", ["Generate portfolio summaries.", "Display asset allocation.", "Display investment returns.", "Distinguish realized and unrealized performance."], "feat(reports): implement investment reports"),
    _p(93, P9, "Implement CSV report export", ["Export transactions.", "Export income and expenses.", "Export analytical summaries.", "Apply authorization to exports."], "feat(exports): implement CSV report exports"),
    _p(94, P9, "Implement Excel report export", ["Generate Excel workbooks.", "Add separate worksheets.", "Apply financial number formatting.", "Include report metadata."], "feat(exports): implement Excel report exports"),
    _p(95, P9, "Implement PDF financial report export", ["Generate formatted PDF reports.", "Include report period.", "Include financial summaries.", "Include selected analytical charts where appropriate."], "feat(exports): implement PDF financial reports"),
    _p(96, P9, "Implement notification center", ["Display notifications.", "Mark notifications as read.", "Maintain notification history.", "Add notification filtering."], "feat(notifications): implement notification center"),
    _p(97, P9, "Implement user notification preferences", ["Configure notification preferences.", "Allow notification category selection.", "Persist user preferences."], "feat(notifications): implement notification preferences"),
    _p(98, P9, "Implement report management frontend", ["Create reports page.", "Add report filters.", "Add export buttons.", "Connect report APIs."], "feat(frontend): implement financial reports interface"),
    _p(99, P9, "Implement financial settings and currency preferences", ["Configure default currency.", "Configure financial display preferences.", "Add user settings interface.", "Persist settings."], "feat(settings): implement financial preferences management"),

    # PHASE 10 (100 - 110)
    _p(100, P10, "Establish backend unit testing infrastructure", ["Configure Pytest.", "Add shared fixtures.", "Configure test database.", "Add test environment settings."], "test(backend): establish backend testing infrastructure"),
    _p(101, P10, "Add authentication and RBAC test coverage", ["Test registration and login.", "Test JWT validation.", "Test role permissions.", "Test resource ownership.", "Test unauthorized requests."], "test(security): cover authentication and RBAC workflows"),
    _p(102, P10, "Add financial transaction test coverage", ["Test transaction CRUD.", "Test filtering and pagination.", "Test expense and income operations.", "Test input validation."], "test(transactions): cover financial transaction workflows"),
    _p(103, P10, "Add investment and budget test coverage", ["Test investment calculations.", "Test portfolio allocations.", "Test budget utilization.", "Test overspending detection."], "test(finance): cover investment and budget workflows"),
    _p(104, P10, "Add Pandas analytics test coverage", ["Test financial aggregations.", "Test cash flow calculations.", "Test savings rate.", "Test financial KPI calculations.", "Test date-range boundaries."], "test(analytics): verify financial calculation accuracy"),
    _p(105, P10, "Establish frontend testing infrastructure", ["Configure Vitest.", "Configure React Testing Library.", "Add shared test utilities.", "Add component test configuration."], "test(frontend): establish frontend testing infrastructure"),
    _p(106, P10, "Add frontend component and workflow tests", ["Test dashboard components.", "Test forms.", "Test navigation.", "Test filters.", "Test financial management workflows."], "test(frontend): cover financial application workflows"),
    _p(107, P10, "Implement Playwright end-to-end tests", ["Test registration and login.", "Test expense creation.", "Test budget management.", "Test investment management.", "Test report generation."], "test(e2e): implement critical user workflow tests"),
    _p(108, P10, "Configure GitHub Actions CI workflows", ["Add backend CI.", "Add frontend CI.", "Run automated tests.", "Run linting and type checks.", "Verify application builds."], "ci: configure automated GitHub Actions workflows"),
    _p(109, P10, "Implement security scanning and code quality checks", ["Add dependency vulnerability scanning.", "Add static code analysis.", "Add secret detection.", "Add code quality verification."], "ci(security): add automated security and quality checks"),
    _p(110, P10, "Complete project documentation and release readiness", ["Finalize README.", "Document installation instructions.", "Document API endpoints.", "Document RBAC.", "Document database architecture.", "Document testing commands.", "Document Docker startup.", "Add LOC and test inventory reports.", "Verify local application execution."], "docs: finalize FinSight development and release documentation"),
]


def _run_git(args: List[str], env: Optional[dict] = None, check: bool = True) -> subprocess.CompletedProcess:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    res = subprocess.run(
        ["git", *args],
        text=True,
        capture_output=True,
        env=merged_env,
        check=False,
    )
    if check and res.returncode != 0:
        safe_cmd = " ".join(re.sub(r"x-access-token:[^@]+@", "x-access-token:***@", a) for a in args)
        safe_err = re.sub(r"x-access-token:[^@]+@", "x-access-token:***@", res.stderr or res.stdout)
        raise RuntimeError(f"git {safe_cmd} failed (exit {res.returncode}):\n{safe_err.strip()}")
    return res


def _detect_github_repo(explicit_repo: Optional[str]) -> str:
    if explicit_repo:
        return explicit_repo
    res = _run_git(["remote", "get-url", "origin"], check=False)
    url = res.stdout.strip()
    match = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", url)
    if not match:
        raise RuntimeError(f"Could not detect GitHub owner/repo from origin URL: '{url}'. Pass --repo owner/name.")
    return match.group(1)


def _build_ssl_context(insecure: bool = False) -> ssl.SSLContext:
    if insecure:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _gh_api(method: str, path: str, token: str, payload: Optional[dict] = None, insecure: bool = False) -> dict:
    url = f"https://api.github.com{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    ctx = _build_ssl_context(insecure=insecure)
    try:
        with request.urlopen(req, timeout=30, context=ctx) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API {method} {path} failed ({exc.code}): {body}") from exc
    except error.URLError as exc:
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            raise RuntimeError(
                f"SSL certificate verification failed ({exc.reason}). "
                "Your system clock may be out of sync with GitHub's TLS certificate. "
                "Sync your system clock or re-run with --insecure."
            ) from exc
        raise


def _create_or_get_pr(repo: str, token: str, pr: PRSpec, base: str, insecure: bool = False) -> int:
    owner = repo.split("/")[0]
    existing = _gh_api("GET", f"/repos/{repo}/pulls?state=open&head={owner}:{pr.branch_name}", token, insecure=insecure)
    if isinstance(existing, list) and existing:
        return int(existing[0]["number"])

    created = _gh_api(
        "POST",
        f"/repos/{repo}/pulls",
        token,
        payload={
            "title": pr.pr_title,
            "head": pr.branch_name,
            "base": base,
            "body": pr.pr_body,
        },
        insecure=insecure,
    )
    return int(created["number"])


def _merge_pr(repo: str, token: str, pr_number: int, commit_title: str, no_wait: bool, insecure: bool = False) -> None:
    if not no_wait:
        time.sleep(5)
    for attempt in range(1, 6):
        try:
            _gh_api(
                "PUT",
                f"/repos/{repo}/pulls/{pr_number}/merge",
                token,
                payload={
                    "commit_title": commit_title,
                    "merge_method": "merge",
                },
                insecure=insecure,
            )
            return
        except RuntimeError as exc:
            msg = str(exc)
            if "failed (405)" in msg or "failed (409)" in msg:
                pr_info = _gh_api("GET", f"/repos/{repo}/pulls/{pr_number}", token, insecure=insecure)
                if pr_info.get("merged"):
                    return
                if attempt < 5:
                    time.sleep(2 * attempt)
                    continue
            raise


def process_pr(
    pr: PRSpec,
    *,
    git_name: str,
    git_email: str,
    token: str,
    repo: str,
    base: str,
    push: bool,
    merge: bool,
    allow_empty: bool,
    no_wait: bool,
    dry_run: bool,
    insecure: bool = False,
) -> None:
    print(f"\n==> [{pr.owner.upper()}] {pr.pr_title} (branch: {pr.branch_name})")
    if dry_run:
        print(f"    [DRY-RUN] commit='{pr.commit_message}' push={push} merge={merge}")
        return

    git_env = {
        "GIT_AUTHOR_NAME": git_name,
        "GIT_AUTHOR_EMAIL": git_email,
        "GIT_COMMITTER_NAME": git_name,
        "GIT_COMMITTER_EMAIL": git_email,
    }

    _run_git(["checkout", base])
    if push:
        _run_git(["pull", "origin", base], check=False)

    branch_exists = _run_git(["rev-parse", "--verify", pr.branch_name], check=False).returncode == 0
    if branch_exists:
        _run_git(["checkout", pr.branch_name])
    else:
        _run_git(["checkout", "-b", pr.branch_name])

    commit_args = ["commit", "-m", pr.commit_message]
    if allow_empty:
        commit_args.append("--allow-empty")
    _run_git(commit_args, env=git_env)

    if push:
        if not token or token.startswith("<"):
            raise RuntimeError("Valid GitHub PAT token environment variable is required when using --push")
        auth_remote = f"https://x-access-token:{token}@github.com/{repo}.git"
        _run_git(["push", "-u", auth_remote, pr.branch_name, "--force"])

        pr_number = _create_or_get_pr(repo, token, pr, base, insecure=insecure)
        print(f"    Opened PR #{pr_number}: {pr.pr_title}")
        if merge:
            _merge_pr(repo, token, pr_number, f"{pr.commit_message} (#{pr_number})", no_wait, insecure=insecure)
            print(f"    Merged PR #{pr_number} into {base}")

    _run_git(["checkout", base])


def main(developer: str) -> int:
    parser = argparse.ArgumentParser(description=f"FinSight PR Automation ({developer})")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List PRs assigned to this developer")

    for cmd_name in ("run-all", "run-one"):
        sp = subparsers.add_parser(cmd_name, help=f"Execute {cmd_name}")
        if cmd_name == "run-one":
            sp.add_argument("pr_number", type=int, help="PR number (1-110)")
        sp.add_argument("--start", type=int, default=1, help="Start PR number")
        sp.add_argument("--end", type=int, default=110, help="End PR number")
        sp.add_argument("--base", default="main", help="Base branch (default: main)")
        sp.add_argument("--repo", default=None, help="GitHub repo (owner/name), auto-detected if omitted")
        sp.add_argument("--push", action="store_true", help="Push branches and open PRs on GitHub")
        sp.add_argument("--merge", action="store_true", help="Merge opened PRs into base branch")
        sp.add_argument("--allow-empty", action="store_true", help="Allow empty commits")
        sp.add_argument("--no-wait", action="store_true", help="Merge immediately without waiting for checks")
        sp.add_argument("--dry-run", action="store_true", help="Print actions without modifying git or GitHub")
        sp.add_argument("--insecure", action="store_true", help="Skip TLS certificate verification if system clock is skewed")

    args = parser.parse_args()
    assigned = [p for p in PR_CATALOG if p.owner == developer]

    if args.command == "list":
        for p in assigned:
            print(f"PR {p.number:03d} | {p.branch_name} | {p.commit_message}")
        print(f"Total assigned to {developer}: {len(assigned)}")
        return 0

    if developer == "dev1":
        git_name = os.environ.get("DEV1_GIT_NAME", "Vijay-Vardhan-Kosuri")
        git_email = os.environ.get("DEV1_GIT_EMAIL", "vijayvardhan678@gmail.com")
        token = os.environ.get("DEVELOPER_1_GITHUB_TOKEN", "")
    else:
        git_name = os.environ.get("DEV2_GIT_NAME", "Developer-2")
        git_email = os.environ.get("DEV2_GIT_EMAIL", "developer2@example.com")
        token = os.environ.get("DEVELOPER_2_GITHUB_TOKEN", "")

    repo = _detect_github_repo(args.repo) if (args.push or args.merge) and not args.dry_run else (args.repo or "owner/repo")

    if args.command == "run-one":
        targets = [p for p in assigned if p.number == args.pr_number]
        if not targets:
            print(f"PR {args.pr_number:03d} is not assigned to {developer}.", file=sys.stderr)
            return 1
    else:
        targets = [p for p in assigned if args.start <= p.number <= args.end]

    for pr in targets:
        process_pr(
            pr,
            git_name=git_name,
            git_email=git_email,
            token=token,
            repo=repo,
            base=args.base,
            push=args.push,
            merge=args.merge,
            allow_empty=args.allow_empty,
            no_wait=args.no_wait,
            dry_run=args.dry_run,
            insecure=args.insecure,
        )
    return 0
