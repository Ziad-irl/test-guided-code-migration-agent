from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, List, Optional


@dataclass
class RepairAttempt:
    attempt_number: int
    passed: bool
    passed_count: int = 0
    failed_count: int = 0
    error_count: int = 0
    duration: float = 0.0
    error_message: str = ""
    patch_summary: str = ""


@dataclass
class RepairReport:
    success: bool
    total_attempts: int
    max_attempts: int
    stop_reason: str
    total_duration: float = 0.0
    attempts: List[RepairAttempt] = field(default_factory=list)


class ProtectedFileViolationError(PermissionError):
    """Raised when a repair step attempts to modify or delete protected test files."""


class RepairEngine:
    def __init__(
        self,
        test_runner: Any,
        repair_callback: Callable[[int, str, str], str],
        workspace_path: str | Path,
        protected_dirs: Optional[List[str]] = None,
        max_attempts: int = 3,
    ):
        self.test_runner = test_runner
        self.repair_callback = repair_callback
        self.workspace_path = Path(workspace_path).resolve()
        self.protected_dirs = protected_dirs or ["tests"]
        self.max_attempts = max_attempts

    def _snapshot_protected_files(self) -> dict[str, str]:
        snapshot: dict[str, str] = {}
        for folder_name in self.protected_dirs:
            target_dir = self.workspace_path / folder_name
            if not target_dir.exists():
                continue
            for file_path in sorted(target_dir.rglob("*.py")):
                rel_path = str(file_path.relative_to(self.workspace_path))
                snapshot[rel_path] = file_path.read_text(encoding="utf-8")
        return snapshot

    def _verify_protected_files_intact(self, baseline: dict[str, str]) -> None:
        current = self._snapshot_protected_files()
        if set(baseline.keys()) != set(current.keys()):
            raise ProtectedFileViolationError(
                "Security violation: Protected test files were added or deleted."
            )
        for rel_path, original_content in baseline.items():
            if current[rel_path] != original_content:
                raise ProtectedFileViolationError(
                    f"Security violation: Protected test file '{rel_path}' was modified."
                )

    @staticmethod
    def _is_passing(result: Any) -> bool:
        if hasattr(result, "success"):
            return bool(result.success) and result.failed == 0 and result.errors == 0
        return result.failed == 0 and result.errors == 0

    def _invoke_runner(self, attempt_num: int = 1) -> Any:
        if hasattr(self.test_runner, "run_tests"):
            try:
                return self.test_runner.run_tests(
                    sync_protected_tests=(attempt_num == 1)
                )
            except TypeError:
                return self.test_runner.run_tests()
        return self.test_runner.run()

    def run(self) -> RepairReport:
        attempts: List[RepairAttempt] = []
        protected_baseline = self._snapshot_protected_files()

        for attempt_num in range(1, self.max_attempts + 1):
            if attempt_num > 1:
                self._verify_protected_files_intact(protected_baseline)

            test_result = self._invoke_runner(attempt_num)
            if attempt_num == 1 and not protected_baseline:
                protected_baseline = self._snapshot_protected_files()
            self._verify_protected_files_intact(protected_baseline)

            passed = self._is_passing(test_result)
            passed_count = getattr(test_result, "passed", 0)
            error_msg = getattr(test_result, "error_message", "") or ""
            raw_output = getattr(test_result, "output", "") or ""

            if passed:
                attempts.append(
                    RepairAttempt(
                        attempt_number=attempt_num,
                        passed=True,
                        passed_count=passed_count,
                        failed_count=0,
                        error_count=0,
                        duration=getattr(test_result, "duration", 0.0),
                        patch_summary="All protected tests passed.",
                    )
                )
                total_dur = round(sum(a.duration for a in attempts), 3)
                return RepairReport(
                    success=True,
                    total_attempts=attempt_num,
                    max_attempts=self.max_attempts,
                    stop_reason="All tests passed successfully.",
                    total_duration=total_dur,
                    attempts=attempts,
                )

            patch_summary = ""
            if attempt_num < self.max_attempts:
                patch_summary = self.repair_callback(attempt_num, error_msg, raw_output)
                self._verify_protected_files_intact(protected_baseline)

            attempts.append(
                RepairAttempt(
                    attempt_number=attempt_num,
                    passed=False,
                    passed_count=passed_count,
                    failed_count=getattr(test_result, "failed", 1),
                    error_count=getattr(test_result, "errors", 0),
                    duration=getattr(test_result, "duration", 0.0),
                    error_message=error_msg,
                    patch_summary=patch_summary or "No further repair executed (limit reached).",
                )
            )

        last_error = attempts[-1].error_message if attempts else "Unknown error"
        total_dur = round(sum(a.duration for a in attempts), 3)
        return RepairReport(
            success=False,
            total_attempts=self.max_attempts,
            max_attempts=self.max_attempts,
            stop_reason=f"Stopped after reaching max attempts ({self.max_attempts}). Last error: {last_error}",
            total_duration=total_dur,
            attempts=attempts,
        )