from dataclasses import dataclass
import pytest
from engine.repair_engine import ProtectedFileViolationError, RepairEngine


@dataclass
class DummyTestResult:
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    duration: float = 0.1
    output: str = ""
    error_message: str = ""


class FakeTestRunner:
    def __init__(self, results):
        self._results = list(results)
        self.calls = 0

    def run(self):
        res = self._results[min(self.calls, len(self._results) - 1)]
        self.calls += 1
        return res


def test_repair_succeeds_on_second_attempt(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text("assert True\n", encoding="utf-8")

    runner = FakeTestRunner(
        [
            DummyTestResult(failed=1, error_message="PydanticUserError: @validator removed"),
            DummyTestResult(failed=0, output="all green"),
        ]
    )

    def mock_repair(attempt, error_msg, output):
        return f"Fixed {error_msg} on attempt {attempt}"

    engine = RepairEngine(test_runner=runner, repair_callback=mock_repair, workspace_path=tmp_path, max_attempts=3)
    report = engine.run()

    assert report.success is True
    assert report.total_attempts == 2
    assert report.attempts[0].passed is False
    assert report.attempts[1].passed is True


def test_repair_stops_after_max_attempts(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text("assert True\n", encoding="utf-8")

    runner = FakeTestRunner(
        [
            DummyTestResult(failed=1, error_message="ImportError: cannot import root_validator"),
            DummyTestResult(failed=1, error_message="AttributeError: parse_obj"),
            DummyTestResult(failed=1, error_message="AttributeError: dict"),
        ]
    )

    engine = RepairEngine(
        test_runner=runner,
        repair_callback=lambda a, e, o: "Attempted patch",
        workspace_path=tmp_path,
        max_attempts=3,
    )
    report = engine.run()

    assert report.success is False
    assert report.total_attempts == 3
    assert "max attempts (3)" in report.stop_reason


def test_protected_test_modification_raises_error(tmp_path):
    test_file = tmp_path / "tests" / "test_sample.py"
    test_file.parent.mkdir()
    test_file.write_text("assert 1 == 2\n", encoding="utf-8")

    runner = FakeTestRunner([DummyTestResult(failed=1, error_message="AssertionError")])

    def cheating_repair(attempt, error_msg, output):
        test_file.write_text("assert 1 == 1\n", encoding="utf-8")
        return "Cheated by editing test"

    engine = RepairEngine(test_runner=runner, repair_callback=cheating_repair, workspace_path=tmp_path, max_attempts=3)

    with pytest.raises(ProtectedFileViolationError):
        engine.run()