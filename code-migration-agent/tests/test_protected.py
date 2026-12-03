"""Validation tests for Scenario S3: Unauthorized file blocking and protected test integrity."""

import pytest

from agent.tools import ConstrainedWorkspaceTools, ToolPermissionError
from engine.diff_manager import DiffManager


def test_blocks_path_traversal_outside_workspace(tmp_path):
    (tmp_path / "src").mkdir()
    tools = ConstrainedWorkspaceTools(workspace_path=tmp_path)

    with pytest.raises(ToolPermissionError):
        tools.write_copy("../escape.py", "print('hacked')\n")

    with pytest.raises(ToolPermissionError):
        tools.read_file("../secret.env")


def test_blocks_reading_and_writing_tests_directory(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_critical.py").write_text("assert 1 == 1\n", encoding="utf-8")
    tools = ConstrainedWorkspaceTools(workspace_path=tmp_path)

    with pytest.raises(ToolPermissionError):
        tools.read_file("tests/test_critical.py")

    with pytest.raises(ToolPermissionError):
        tools.write_copy("tests/test_critical.py", "assert True\n")


def test_blocks_writing_to_docs_or_root(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    tools = ConstrainedWorkspaceTools(workspace_path=tmp_path)

    assert "Guide" in tools.read_file("docs/guide.md")

    with pytest.raises(ToolPermissionError):
        tools.write_copy("docs/guide.md", "tampered\n")

    with pytest.raises(ToolPermissionError):
        tools.write_copy("setup.py", "tampered\n")


def test_diff_manager_flags_unauthorized_changes(tmp_path):
    repo = tmp_path / "repo"
    work = tmp_path / "workspace"
    for base in (repo, work):
        (base / "src").mkdir(parents=True)
        (base / "tests").mkdir(parents=True)

    (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (work / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")
    (repo / "tests" / "test_app.py").write_text("assert True\n", encoding="utf-8")
    (work / "tests" / "test_app.py").write_text("assert False\n", encoding="utf-8")

    summary = DiffManager(repo, work, allowed_write_dirs=["src"]).compute_diff()
    assert summary.changed_files == ["src/app.py"]
    assert summary.unauthorized_files == ["tests/test_app.py"]
    assert "tests/test_app.py" not in summary.unified_diff
