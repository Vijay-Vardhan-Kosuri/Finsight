"""Verify meaningful source LOC (excluding deps/build artifacts) and test file counts (100-199)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE_DIRS = {
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "build",
    ".git",
    "coverage",
    "playwright-report",
    "test-results",
    "uploads",
    "exports",
}
CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".css", ".html", ".sql", ".yml", ".yaml", ".json", ".ini", ".mako"}
EXCLUDE_FILES = {"package-lock.json"}


def is_excluded(path: Path) -> bool:
    return path.name in EXCLUDE_FILES or any(part in EXCLUDE_DIRS for part in path.parts)


def count_lines(path: Path) -> int:
    try:
        return sum(1 for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip())
    except OSError:
        return 0


def main() -> None:
    backend_src_loc = 0
    frontend_src_loc = 0
    test_loc = 0
    config_loc = 0
    test_files = []

    for p in ROOT.rglob("*"):
        if not p.is_file() or is_excluded(p) or p.suffix.lower() not in CODE_EXTS:
            continue
        rel = p.relative_to(ROOT).as_posix()
        lines = count_lines(p)

        if (
            rel.startswith("backend/tests/") and p.name.startswith("test_") and p.suffix == ".py"
        ) or (
            rel.startswith("frontend/src/") and (".test." in p.name or ".spec." in p.name)
        ) or (
            rel.startswith("frontend/e2e/") and ".spec." in p.name
        ):
            test_files.append(rel)
            test_loc += lines
        elif rel.startswith("backend/app/") or rel.startswith("backend/alembic/"):
            backend_src_loc += lines
        elif rel.startswith("frontend/src/"):
            frontend_src_loc += lines
        else:
            config_loc += lines

    total_loc = backend_src_loc + frontend_src_loc + test_loc + config_loc
    print(f"Backend Source LOC : {backend_src_loc}")
    print(f"Frontend Source LOC: {frontend_src_loc}")
    print(f"Test Suite LOC     : {test_loc}")
    print(f"Config & CI LOC    : {config_loc}")
    print(f"Total Meaningful LOC: {total_loc}")
    print(f"Total Test Files   : {len(test_files)}")


if __name__ == "__main__":
    main()
