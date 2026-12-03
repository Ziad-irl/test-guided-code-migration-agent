"""End-to-end validation tests covering KPI Register Scenarios S1, S2, S4, S5, and S6."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agent.migration_agent import CodeMigrationAgent
from agent.planner import MigrationPlanner
from aws.aws_storage import AWSMigrationStore, AWSStorageError
from engine.diff_manager import DiffManager
from engine.repair_engine import RepairEngine
from engine.repository_reader import RepositoryReader
from engine.test_runner import TestRunner
from main import (
    build_deterministic_repair_callback,
    reset_workspace,
    simulated_failing_llm,
)

SAMPLE_REPO = Path(__file__).resolve().parent.parent / "sample_repo"


def test_s1_valid_deterministic_migration_end_to_end(tmp_path):
    """S1: Deterministic migration upgrades sample_repo cleanly and passes all 4 protected tests."""
    workspace = tmp_path / "workspace"
    reports = tmp_path / "reports"
    before_hashes = DiffManager.snapshot_directory_hashes(SAMPLE_REPO)

    reset_workspace(SAMPLE_REPO, workspace)
    repo_files = RepositoryReader(SAMPLE_REPO).load_repository()
    plan = MigrationPlanner(source_version="1", target_version="2").create_plan(repo_files)

    assert len(plan.detected_changes) >= 4
    assert "tests/test_processor.py" in plan.protected_files

    runner = TestRunner(repository_path=SAMPLE_REPO, workspace_path=workspace)
    agent = CodeMigrationAgent(repository_path=SAMPLE_REPO, workspace_path=workspace)
    repair_cb = build_deterministic_repair_callback(SAMPLE_REPO, workspace, plan)
    engine = RepairEngine(
        test_runner=runner,
        repair_callback=repair_cb,
        workspace_path=workspace,
        max_attempts=3,
    )

    repair_report = engine.run()
    final_report = agent.generate_diff_and_report(repair_report, output_dir=reports)
    after_hashes = DiffManager.snapshot_directory_hashes(SAMPLE_REPO)

    assert repair_report.success is True
    assert final_report["metrics"]["protected_tests_passed"] is True
    assert final_report["metrics"]["tests_passed"] == 4
    assert final_report["metrics"]["tests_total"] == 4
    assert final_report["metrics"]["test_pass_rate"] == 100.0
    assert final_report["metrics"]["files_changed"] == 2
    assert set(final_report["metrics"]["changed_files"]) == {"src/models.py", "src/processor.py"}
    assert final_report["metrics"]["unauthorized_changes"] == 0
    assert final_report["metrics"]["review_status"] == "READY_FOR_HUMAN_REVIEW"
    assert final_report["unified_diff"].strip() != ""
    assert before_hashes == after_hashes


def test_s2_broken_patch_rejected_and_source_preserved(tmp_path):
    """S2: Broken patch fails tests, stops at max attempts, and leaves original repo untouched."""
    workspace = tmp_path / "workspace"
    reports = tmp_path / "reports"
    before_hashes = DiffManager.snapshot_directory_hashes(SAMPLE_REPO)

    reset_workspace(SAMPLE_REPO, workspace)
    runner = TestRunner(repository_path=SAMPLE_REPO, workspace_path=workspace)
    agent = CodeMigrationAgent(
        repository_path=SAMPLE_REPO,
        workspace_path=workspace,
        custom_llm_fn=simulated_failing_llm,
    )
    engine = RepairEngine(
        test_runner=runner,
        repair_callback=agent.repair_callback,
        workspace_path=workspace,
        max_attempts=2,
    )

    repair_report = engine.run()
    final_report = agent.generate_diff_and_report(repair_report, output_dir=reports)
    after_hashes = DiffManager.snapshot_directory_hashes(SAMPLE_REPO)

    assert repair_report.success is False
    assert repair_report.total_attempts == 2
    assert final_report["metrics"]["review_status"] == "REJECTED_NEEDS_ATTENTION"
    assert before_hashes == after_hashes


def test_s4_test_runner_timeout_stops_safely(tmp_path):
    """S4: Slow test execution halts cleanly when timeout is exceeded."""
    repo = tmp_path / "repo"
    work = tmp_path / "workspace"
    (repo / "tests").mkdir(parents=True)
    work.mkdir(parents=True)
    (repo / "tests" / "test_slow.py").write_text(
        "import time\n\ndef test_hang():\n    time.sleep(5)\n",
        encoding="utf-8",
    )

    runner = TestRunner(repository_path=repo, workspace_path=work)
    result = runner.run_tests(timeout=1)

    assert result.success is False
    assert "timeout" in result.error_message.lower()


def test_s5_aws_storage_failure_retries_bounded_no_false_success(tmp_path):
    """S5: AWS storage error retries up to max_retries and raises AWSStorageError."""
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "migration.patch").write_text("--- a\n+++ b\n", encoding="utf-8")
    (reports / "migration_report.json").write_text("{}", encoding="utf-8")

    failing_s3 = MagicMock()
    failing_s3.upload_file.side_effect = RuntimeError("Simulated S3 outage")

    store = AWSMigrationStore(
        s3_bucket="test-bucket",
        dynamodb_table="TestTable",
        dry_run=False,
        max_retries=3,
        backoff_seconds=0.0,
        s3_client=failing_s3,
        dynamodb_table_resource=MagicMock(),
    )

    with pytest.raises(AWSStorageError) as exc_info:
        store.upload_artifacts("mig-s5", SAMPLE_REPO, reports)

    assert exc_info.value.retry_count == 3
    assert failing_s3.upload_file.call_count == 3


def test_s6_aws_artifact_persistence_encryption_and_review_sync(tmp_path):
    """S6: S3 uploads enforce AES256 encryption and DynamoDB records metadata + review decision."""
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "migration.patch").write_text("--- a\n+++ b\n", encoding="utf-8")
    (reports / "migration_report.json").write_text("{}", encoding="utf-8")

    mock_s3 = MagicMock()
    mock_table = MagicMock()

    store = AWSMigrationStore(
        s3_bucket="secure-migration-bucket",
        dynamodb_table="CodeMigrationTasks",
        dry_run=False,
        backoff_seconds=0.0,
        s3_client=mock_s3,
        dynamodb_table_resource=mock_table,
    )

    uris = store.upload_artifacts("mig-s6", SAMPLE_REPO, reports)
    assert uris["patch"] == "s3://secure-migration-bucket/migrations/mig-s6/migration.patch"
    assert uris["encryption"] == "AES256"

    for call in mock_s3.upload_file.call_args_list:
        assert call.kwargs.get("ExtraArgs") == {"ServerSideEncryption": "AES256"}

    report_payload = {
        "metrics": {"review_status": "READY_FOR_HUMAN_REVIEW", "estimated_cost_usd": 0.0012},
        "stop_reason": "All tests passed successfully.",
        "attempts": [],
    }
    record = store.record_task_state("mig-s6", report_payload, uris)
    assert record["task_id"] == "mig-s6"
    assert record["artifacts"]["report"].startswith("s3://secure-migration-bucket/")
    assert mock_table.put_item.call_count == 1

    decision = store.update_review_decision("mig-s6", "APPROVED", "Ziad", "Verified diff")
    assert decision["status"] == "APPROVED_BY_HUMAN"
    assert mock_table.update_item.call_count == 1
