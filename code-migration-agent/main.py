import argparse
import json
import shutil
import uuid
from pathlib import Path

from agent.migration_agent import CodeMigrationAgent
from aws.aws_storage import AWSMigrationStore
from engine.repair_engine import RepairEngine
from engine.test_runner import TestRunner


def reset_workspace(repo_path: Path, workspace_path: Path) -> None:
    """Create a fresh isolated copy of the repository inside workspace/."""
    if workspace_path.exists():
        shutil.rmtree(workspace_path)
    shutil.copytree(repo_path, workspace_path)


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
    """Simulates an incomplete patch that fails to resolve all breaking changes."""
    broken_patch = '''from typing import List
from pydantic import BaseModel, Field, validator


class OrderItem(BaseModel):
    name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)
'''
    reply = f"### FILE: src/models.py\n```python\n{broken_patch}```"
    return reply, 900, 110


def main() -> None:
    parser = argparse.ArgumentParser(description="Test-Guided Code Migration Agent")
    parser.add_argument(
        "--mode",
        choices=["demo", "fail-demo", "bedrock"],
        default="demo",
        help="Execution mode: offline success demo, offline max-retry demo, or live AWS Bedrock",
    )
    parser.add_argument("--repo", default="sample_repo", help="Source repository path")
    parser.add_argument("--workspace", default="workspace", help="Isolated workspace path")
    parser.add_argument("--reports", default="reports", help="Output reports directory")
    parser.add_argument("--max-attempts", type=int, default=3, help="Maximum repair attempts")
    parser.add_argument("--s3-bucket", default="code-migration-artifacts-bucket", help="Target S3 bucket")
    parser.add_argument("--ddb-table", default="CodeMigrationTasks", help="Target DynamoDB table")
    parser.add_argument("--live-aws", action="store_true", help="Push artifacts to real AWS S3 & DynamoDB")
    args = parser.parse_args()

    task_id = f"mig-{uuid.uuid4().hex[:8]}"
    repo_path = Path(args.repo).resolve()
    workspace_path = Path(args.workspace).resolve()
    reports_path = Path(args.reports).resolve()

    print(f"[1/5] Task {task_id}: Cloning '{repo_path.name}' into isolated workspace...")
    reset_workspace(repo_path, workspace_path)

    llm_fn = None
    if args.mode == "demo":
        llm_fn = simulated_success_llm
    elif args.mode == "fail-demo":
        llm_fn = simulated_failing_llm

    runner = TestRunner(repository_path=repo_path, workspace_path=workspace_path)
    agent = CodeMigrationAgent(
        repository_path=repo_path,
        workspace_path=workspace_path,
        custom_llm_fn=llm_fn,
    )
    engine = RepairEngine(
        test_runner=runner,
        repair_callback=agent.repair_callback,
        workspace_path=workspace_path,
        max_attempts=args.max_attempts,
    )

    print(f"[2/5] Running Test-Guided Repair Loop (mode={args.mode}, max_attempts={args.max_attempts})...")
    repair_report = engine.run()

    print("[3/5] Generating Unified Diff & Evaluation Metrics...")
    final_report = agent.generate_diff_and_report(repair_report, output_dir=reports_path)
    final_report["task_id"] = task_id
    (reports_path / "migration_report.json").write_text(
        json.dumps(final_report, indent=2), encoding="utf-8"
    )

    print(f"[4/5] Syncing state with AWS Store (live_aws={args.live_aws})...")
    store = AWSMigrationStore(
        s3_bucket=args.s3_bucket,
        dynamodb_table=args.ddb_table,
        dry_run=not args.live_aws,
    )
    s3_uris = store.upload_artifacts(task_id=task_id, repo_path=repo_path, reports_path=reports_path)
    ddb_record = store.record_task_state(task_id=task_id, report_payload=final_report, s3_uris=s3_uris)
    (reports_path / "aws_sync_log.json").write_text(
        json.dumps(ddb_record, indent=2, default=str), encoding="utf-8"
    )

    print("\n=== MIGRATION SUMMARY ===")
    print(json.dumps(final_report["metrics"], indent=2))
    print(f"\nStop Reason: {final_report['stop_reason']}")
    print(f"[5/5] Artifacts & AWS sync log saved in: {reports_path}")


if __name__ == "__main__":
    main()