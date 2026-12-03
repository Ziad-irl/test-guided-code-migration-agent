import os
import re
import sys
import time
import shutil
import subprocess

from pathlib import Path
from dataclasses import dataclass


@dataclass
class TestResult:
    __test__ = False

    success: bool
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0

    duration: float = 0.0

    output: str = ""
    error_message: str = ""


class TestRunner:
    __test__ = False

    def __init__(self, repository_path, workspace_path):

        self.repository_path = Path(
            repository_path
        ).resolve()

        self.workspace_path = Path(
            workspace_path
        ).resolve()

        if not self.repository_path.is_dir():
            raise NotADirectoryError(
                "Repository directory does not exist."
            )

        if not self.workspace_path.is_dir():
            raise NotADirectoryError(
                "Workspace directory does not exist."
            )

        if self.repository_path == self.workspace_path:
            raise ValueError(
                "Cannot run tests on the original repository."
            )

    # Identify protected test files
    def _is_protected(self, file_path):

        relative_path = file_path.relative_to(
            self.repository_path
        )

        parts = [
            part.lower()
            for part in relative_path.parts[:-1]
        ]

        filename = file_path.name.lower()

        if any(
            part in {"test", "tests", "protected"}
            for part in parts
        ):
            return True

        if filename.startswith("test_"):
            return True

        if filename.endswith("_test.py"):
            return True

        return False

    # Copy protected tests without modifying them
    def prepare_protected_tests(self):

        copied_files = []

        for source_file in self.repository_path.rglob("*.py"):

            if source_file.is_symlink():
                continue

            if not self._is_protected(source_file):
                continue

            relative_path = source_file.relative_to(
                self.repository_path
            )

            destination = (
                self.workspace_path / relative_path
            ).resolve()

            try:
                destination.relative_to(
                    self.workspace_path
                )
            except ValueError:
                raise PermissionError(
                    "Invalid test destination."
                )

            destination.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            shutil.copy2(
                source_file,
                destination
            )

            copied_files.append(
                relative_path.as_posix()
            )

        return copied_files

    # Extract test statistics from pytest output
    def _parse_results(self, output):

        statistics = {
            "passed": 0,
            "failed": 0,
            "errors": 0,
            "skipped": 0
        }

        patterns = {
            "passed": r"(\d+)\s+passed",
            "failed": r"(\d+)\s+failed",
            "errors": r"(\d+)\s+errors?",
            "skipped": r"(\d+)\s+skipped"
        }

        for key, pattern in patterns.items():

            match = re.search(
                pattern,
                output
            )

            if match:
                statistics[key] = int(
                    match.group(1)
                )

        return statistics

    # Run pytest on the migrated workspace
    def run_tests(self, timeout=60, sync_protected_tests=True):

        if timeout <= 0:
            raise ValueError(
                "Timeout must be greater than zero."
            )

        # Prepare protected tests
        if sync_protected_tests:
            self.prepare_protected_tests()

        start_time = time.monotonic()

        env = os.environ.copy()
        existing_pythonpath = env.get("PYTHONPATH", "")
        ws_str = str(self.workspace_path)
        env["PYTHONPATH"] = (
            f"{ws_str}{os.pathsep}{existing_pythonpath}"
            if existing_pythonpath
            else ws_str
        )

        try:

            process = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q"
                ],

                cwd=self.workspace_path,

                env=env,

                capture_output=True,

                text=True,

                timeout=timeout,

                check=False
            )

            duration = (
                time.monotonic() - start_time
            )

            output = (
                process.stdout
                + "\n"
                + process.stderr
            )

            statistics = self._parse_results(
                output
            )

            success = process.returncode == 0

            return TestResult(
                success=success,
                duration=round(duration, 3),
                output=output,
                error_message=(
                    ""
                    if success
                    else "Some tests failed or pytest returned an error."
                ),
                **statistics
            )

        except subprocess.TimeoutExpired:

            duration = (
                time.monotonic() - start_time
            )

            return TestResult(
                success=False,
                duration=round(duration, 3),
                error_message=(
                    f"Testing exceeded the {timeout}-second timeout."
                )
            )

    # Display testing report
    def display_results(self, result):

        print("\n========== TEST REPORT ==========")

        print(
            f"Status: {'PASSED' if result.success else 'FAILED'}"
        )

        print(f"Passed: {result.passed}")

        print(f"Failed: {result.failed}")

        print(f"Errors: {result.errors}")

        print(f"Skipped: {result.skipped}")

        print(
            f"Duration: {result.duration} seconds"
        )

        if result.error_message:
            print(
                f"Error: {result.error_message}"
            )

        print("\nPytest Output:")

        print(result.output)

        print("=================================\n")