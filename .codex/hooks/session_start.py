"""Provide the project's two session-start reminders to Codex."""

from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[2]
    for args in (
        ("progress", "--remind", "--for-assistant"),
        ("ideas", "requests", "--for-assistant"),
    ):
        try:
            result = subprocess.run(
                [sys.executable, str(root / "make_video.py"), *args],
                cwd=root, capture_output=True, text=True, timeout=15,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0 and result.stdout:
            print(result.stdout, end="")


if __name__ == "__main__":
    main()
