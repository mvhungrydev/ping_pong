"""Runs one test from a VS Code cell. Not a test file, so pytest does not collect it."""

import subprocess
import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parents[1]


# The test runs through pytest, not by calling the function, so fixtures,
# conftest.py and parametrize work as they do in a normal run. pytest is started
# as a new process: it picks up edits to the app code without a kernel restart,
# and the event loop of the interactive window does not get in the way.
def run_test(test_file: str, test_name: str, timeout: int = 60) -> None:
    print(f"adhoc.py: Running {test_name} with pytest")
    # The timeout matters: a WebSocket test that never gets a reply hangs forever.
    result = subprocess.run(
        [sys.executable, "-m", "pytest", f"{test_file}::{test_name}", "-s", "-v"],
        cwd=SERVER_DIR,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    # Captured and printed, because the interactive window does not show what a
    # child process writes by itself.
    print(result.stdout + result.stderr)
