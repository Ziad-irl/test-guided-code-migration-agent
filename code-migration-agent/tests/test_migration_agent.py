from dataclasses import dataclass
import pytest

from agent.migration_agent import CodeMigrationAgent
from agent.tools import ConstrainedWorkspaceTools, ToolPermissionError
from engine.repair_engine import RepairEngine


def test_tools_block_writing_to_protected_tests(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_app.py").write_text("assert True\n", encoding="utf-8")

    tools = ConstrainedWorkspaceTools(workspace_path=tmp_path)
    with pytest.raises(ToolPermissionError):
        tools.write_copy("tests/test_app.py", "assert False\n")


def test_end_to_end_agent_migration_and_diff_report(tmp_path):
    repo = tmp_path / "repo"
    work = tmp_path / "workspace"
    reports = tmp_path / "reports"

    for base in (repo, work):
        (base / "src").mkdir(parents=True)
        (base / "docs").mkdir(parents=True)
        (base / "tests").mkdir(parents=True)

    # Original v1 code
    v1_code = "from pydantic import BaseModel, validator\nclass User(BaseModel):\n    name: str\n"
    v2_code = "from pydantic import BaseModel, field_validator\nclass User(BaseModel):\n    name: str\n"

    (repo / "src" / "models.py").write_text(v1_code, encoding="utf-8")
    (work / "src" / "models.py").write_text(v1_code, encoding="utf-8")
    (work / "docs" / "guide.md").write_text("Use field_validator\n", encoding="utf-8")
    (work / "tests" / "test_user.py").write_text("assert True\n", encoding="utf-8")

    @dataclass
    class Res:
        failed: int
        errors: int = 0
        duration: float = 0.05
        output: str = ""
        error_message: str = ""

    class ControlledRunner:
        def run(self):
            current = (work / "src" / "models.py").read_text(encoding="utf-8")
            if "field_validator" in current:
                return Res(failed=0, output="1 passed")
            return Res(failed=1, error_message="ImportError: validator deprecated", output="FAILED")

    def fake_bedrock(sys_p, usr_p):
        reply = f"### FILE: src/models.py\n```python\n{v2_code}```"
        return reply, 500, 150

    agent = CodeMigrationAgent(repository_path=repo, workspace_path=work, custom_llm_fn=fake_bedrock)
    engine = RepairEngine(
        test_runner=ControlledRunner(),
        repair_callback=agent.repair_callback,
        workspace_path=work,
        max_attempts=3,
    )

    repair_report = engine.run()
    final_report = agent.generate_diff_and_report(repair_report, output_dir=reports)

    assert repair_report.success is True
    assert repair_report.total_attempts == 2
    assert final_report["metrics"]["files_changed"] == 1
    assert final_report["metrics"]["total_change_size"] == 2
    assert final_report["metrics"]["review_status"] == "READY_FOR_HUMAN_REVIEW"
    assert (reports / "migration.patch").exists()
    assert (reports / "migration_report.json").exists()
    