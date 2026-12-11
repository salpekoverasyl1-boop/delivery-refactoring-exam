"""Устанавливает Quality Gate в .git/hooks/pre-commit (Linux, macOS, Windows/Git Bash)."""

from __future__ import annotations

import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "hooks" / "pre-commit"


def git_hooks_dir() -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--git-path", "hooks"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return (ROOT / result.stdout.strip()).resolve()


def main() -> int:
    target = git_hooks_dir() / "pre-commit"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE, target)
    target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"pre-commit хук установлен: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
