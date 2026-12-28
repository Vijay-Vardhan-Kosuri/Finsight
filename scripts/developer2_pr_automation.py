"""Developer 2 PR automation entrypoint (even PRs across Phases 1-10)."""

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pr_automation_core import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main("dev2"))
