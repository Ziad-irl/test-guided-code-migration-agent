import argparse
import json
import logging
import shutil
import uuid
from dataclasses import asdict
from pathlib import Path

from agent.migration_agent import CodeMigrationAgent
from agent.planner import MigrationPlanner
from aws.aws_storage import AWSMigrationStore, AWSStorageError
from config.settings import settings
from engine.code_migrator import CodeMigrator
from engine.diff_manager import DiffManager
from engine.repair_engine import RepairEngine
from engine.repository_reader import RepositoryReader
from engine.test_runner import TestRunner

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def reset_workspace(repo_path: Path, workspace_path: Path) -> None:
    """Create a fresh isolated copy of the repository inside workspace/."""
    if workspace_path.exists():
        shutil.rmtree(workspace_path)
    shutil.copytree(
        repo_path,
        workspace_path,
        ignore=shutil.ignore_patterns(
            ".git", "__pycache__", ".pytest_cache", "venv", ".venv", ".migration_backup"
        ),
    )


def simulated_success_llm(system_prompt: str, user_prompt: str) -> tuple[str, int, int]:
    """Simulates Bedrock Claude 3.5 Sonnet upgrading Pydantic v1 -> v2."""
    fixed_models = '''from typing import List
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class OrderItem(BaseModel):
    name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)

    model_config = ConfigDict(from_attributes=True)


class Order(BaseModel):
    order_id: str
    customer_email: str
    items: List[OrderItem]
    discount_code: str | None = None

    @field_validator("customer_email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("Invalid email address")
        return v.lower()

    @model_validator(mode="after")
    def check_discount_eligibility(self) -> "Order":
        total = sum(item.quantity * item.unit_price for item in self.items)
        if self.discount_code == "VIP50" and total < 100:
            raise ValueError("VIP50 requires a minimum order total of 100")
        return self
'''

    fixed_processor = '''from src.models import Order


def process_order(raw_data: dict) -> dict:
    order = Order.model_validate(raw_data)
    subtotal = sum(item.quantity * item.unit_price for item in order.items)
    discount = 50.0 if order.discount_code == "VIP50" else 0.0

    result = order.model_dump()
    result["subtotal"] = subtotal
    result["final_total"] = max(0.0, subtotal - discount)
    return result
'''

    reply = (
        f"### FILE: src/models.py\n```python\n{fixed_models}```\n\n"
        f"### FILE: src/processor.py\n```python\n{fixed_processor}```"
    )
    return reply, 1250, 420


def simulated_failing_llm(system_prompt: str, user_prompt: str) -> tuple[str, int, int]:
    """Simulates an incomplete/broken patch that fails to resolve breaking changes (Scenario S2)."""
    broken_patch = '''from typing import List
from pydantic import BaseModel, Field, validator


class OrderItem(BaseModel):
    name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)
'''
    reply = f"### FILE: src/models.py\n```python\n{broken_patch}```"
    return reply, 900, 110


def build_deterministic_repair_callback(repo_path: Path, workspace_path: Path, plan):
    """Wrap the deterministic CodeMigrator as a RepairEngine callback (zero LLM cost)."""
    migrator = CodeMigrator(repository_path=repo_path, workspace_path=workspace_path)

    def _callback(attempt_num: int, error_msg: str, raw_output: str) -> str:
        results = migrator.migrate_plan(plan)
        summaries = [
            f"{r.file_path} ({r.changes_count} changes)"
            for r in results
            if r.success and r.changes_count > 0
        ]
        if not summaries:
            return "Deterministic migrator found no further rule-based changes."
        return "Deterministic migration applied: " + ", ".join(summaries)

    return _callback


def build_hybrid_repair_callback(
    repo_path: Path, workspace_path: Path, plan, agent: CodeMigrationAgent
):
    """Stage 1: deterministic CodeMigrator; Stage 2+: Amazon Bedrock LLM fallback."""
    deterministic_cb = build_deterministic_repair_callback(repo_path, workspace_path, plan)

    def _callback(attempt_num: int, error_msg: str, raw_output: str) -> str:
        if attempt_num == 1:
            return deterministic_cb(attempt_num, error_msg, raw_output)
        return agent.repair_callback(attempt_num, error_msg, raw_output)

    return _callback


def main() -> None:
    parser = argparse.ArgumentParser(description="Test-Guided Code Migration Agent")
    parser.add_argument(
        "--mode",
        choices=["deterministic", "demo", "fail-demo", "bedrock", "hybrid"],
        default="deterministic",
        help=(
            "Execution mode: deterministic rule engine (core), offline simulated LLM demo, "
            "offline broken-patch demo (S2), live AWS Bedrock, or hybrid (deterministic + Bedrock)"
        ),
    )
    parser.add_argument("--repo", default="sample_repo", help="Source repository path")
    parser.add_argument("--workspace", default="workspace", help="Isolated workspace path")
    parser.add_argument("--reports", default="reports", help="Output reports directory")
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=settings.max_attempts,
        help="Maximum repair attempts",
    )
    parser.add_argument("--s3-bucket", default=settings.s3_bucket, help="Target S3 bucket")
    parser.add_argument(
        "--ddb-table", default=settings.dynamodb_table, help="Target DynamoDB table"
    )
    parser.add_argument("--region", default=settings.aws_region, help="AWS region")
    parser.add_argument("--profile", default=settings.aws_profile, help="AWS CLI profile name")
    parser.add_argument(
        "--model-id", default=settings.bedrock_model_id, help="Amazon Bedrock model or inference profile ID"
    )
    parser.add_argument(
        "--live-aws", action="store_true", help="Push artifacts to real AWS S3 & DynamoDB"
    )
    args = parser.parse_args()

    task_id = f"mig-{uuid.uuid4().hex[:8]}"
    repo_path = Path(args.repo).resolve()
    workspace_path = Path(args.workspace).resolve()
    reports_path = Path(args.reports).resolve()

    print(f"[1/6] Task {task_id}: Snapshotting & cloning '{repo_path.name}' into isolated workspace...")
    before_hashes = DiffManager.snapshot_directory_hashes(repo_path)
    reset_workspace(repo_path, workspace_path)

    print("[2/6] Analyzing repository and building migration plan...")
    reader = RepositoryReader(repo_path)
    repo_files = reader.load_repository()
    planner = MigrationPlanner(source_version="1", target_version="2")
    plan = planner.create_plan(repo_files)

    llm_fn = None
    if args.mode == "demo":
        llm_fn = simulated_success_llm
    elif args.mode == "fail-demo":
        llm_fn = simulated_failing_llm

    runner = TestRunner(repository_path=repo_path, workspace_path=workspace_path)
    agent = CodeMigrationAgent(
        repository_path=repo_path,
        workspace_path=workspace_path,
        model_id=args.model_id,
        region_name=args.region,
        profile_name=args.profile,
        custom_llm_fn=llm_fn,
    )

    if args.mode == "deterministic":
        repair_cb = build_deterministic_repair_callback(repo_path, workspace_path, plan)
    elif args.mode == "hybrid":
        repair_cb = build_hybrid_repair_callback(repo_path, workspace_path, plan, agent)
    else:
        repair_cb = agent.repair_callback

    engine = RepairEngine(
        test_runner=runner,
        repair_callback=repair_cb,
        workspace_path=workspace_path,
        max_attempts=args.max_attempts,
    )

    print(
        f"[3/6] Running Test-Guided Repair Loop (mode={args.mode}, max_attempts={args.max_attempts})..."
    )
    repair_report = engine.run()

    print("[4/6] Generating Unified Diff, Source Preservation Check & Evaluation Metrics...")
    after_hashes = DiffManager.snapshot_directory_hashes(repo_path)
    source_preserved = before_hashes == after_hashes

    final_report = agent.generate_diff_and_report(repair_report, output_dir=reports_path)
    final_report["task_id"] = task_id
    final_report["execution_mode"] = args.mode
    final_report["source_preserved"] = source_preserved
    final_report["migration_plan"] = asdict(plan)

    print(f"[5/6] Syncing state with AWS Store (live_aws={args.live_aws})...")
    store = AWSMigrationStore(
        s3_bucket=args.s3_bucket,
        dynamodb_table=args.ddb_table,
        region_name=args.region,
        profile_name=args.profile,
        dry_run=not args.live_aws,
        max_retries=settings.aws_max_retries,
        cloudwatch_log_group=settings.cloudwatch_log_group if args.live_aws else None,
    )

    try:
        s3_uris = store.upload_artifacts(
            task_id=task_id, repo_path=repo_path, reports_path=reports_path
        )
        final_report["artifacts"] = s3_uris
        final_report["aws_sync_status"] = "SYNCED" if args.live_aws else "DRY_RUN"
        ddb_record = store.record_task_state(
            task_id=task_id, report_payload=final_report, s3_uris=s3_uris
        )
        store.log_run_event(
            task_id=task_id,
            event={
                "task_id": task_id,
                "mode": args.mode,
                "status": final_report["metrics"]["review_status"],
                "tests_passed": final_report["metrics"]["tests_passed"],
                "tests_total": final_report["metrics"]["tests_total"],
                "source_preserved": source_preserved,
            },
        )
    except AWSStorageError as exc:
        logger.error("AWS sync failed safely after bounded retries: %s", exc)
        final_report["aws_sync_status"] = "FAILED"
        final_report["aws_sync_error"] = {
            "operation": exc.operation,
            "retry_count": exc.retry_count,
            "message": str(exc),
        }
        final_report["metrics"]["review_status"] = "AWS_SYNC_FAILED"
        ddb_record = {
            "task_id": task_id,
            "status": "AWS_SYNC_FAILED",
            "error": final_report["aws_sync_error"],
        }

    (reports_path / "migration_report.json").write_text(
        json.dumps(final_report, indent=2), encoding="utf-8"
    )
    (reports_path / "aws_sync_log.json").write_text(
        json.dumps(ddb_record, indent=2, default=str), encoding="utf-8"
    )

    print("\n=== MIGRATION SUMMARY ===")
    print(json.dumps(final_report["metrics"], indent=2))
    print(f"Source Preserved: {source_preserved}")
    print(f"AWS Sync Status:  {final_report['aws_sync_status']}")
    print(f"Stop Reason:      {final_report['stop_reason']}")
    print(f"[6/6] Artifacts & AWS sync log saved in: {reports_path}")


if __name__ == "__main__":
    main()
