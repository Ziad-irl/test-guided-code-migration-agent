
from pathlib import Path

from engine.test_runner import TestRunner


def test_runner_success(tmp_path):

    repository = tmp_path / "repository"
    workspace = tmp_path / "workspace"

    repository.mkdir()
    workspace.mkdir()

    # Create migrated application
    (workspace / "app.py").write_text(
        "def add(a, b):\n    return a + b\n",
        encoding="utf-8"
    )

    # Create protected test in original repository
    tests_folder = repository / "tests"
    tests_folder.mkdir()

    protected_test = tests_folder / "test_app.py"

    protected_test.write_text(
        "from app import add\n"
        "\n"
        "def test_add():\n"
        "    assert add(2, 3) == 5\n",
        encoding="utf-8"
    )

    runner = TestRunner(
        repository,
        workspace
    )

    result = runner.run_tests()

    assert result.success is True
    assert result.passed == 1
    assert result.failed == 0

    # Verify original test was not modified
    assert "assert add(2, 3) == 5" in (
        protected_test.read_text(encoding="utf-8")
    )

    # Verify a separate test copy exists
    assert (workspace / "tests" / "test_app.py").exists()


def test_runner_failure(tmp_path):

    repository = tmp_path / "repository"
    workspace = tmp_path / "workspace"

    repository.mkdir()
    workspace.mkdir()

    tests_folder = repository / "tests"
    tests_folder.mkdir()

    (tests_folder / "test_failure.py").write_text(
        "def test_failure():\n"
        "    assert 1 == 2\n",
        encoding="utf-8"
    )

    runner = TestRunner(
        repository,
        workspace
    )

    result = runner.run_tests()

    assert result.success is False
    assert result.failed == 1

    print("Test Runner Failure Detection Passed!")


if __name__ == "__main__":

    import tempfile

    from pathlib import Path

    with tempfile.TemporaryDirectory() as temp:

        temp_path = Path(temp)

        test_runner_success(temp_path)

    with tempfile.TemporaryDirectory() as temp:

        temp_path = Path(temp)

        test_runner_failure(temp_path)

    print("All Test Runner Checks Passed!")
