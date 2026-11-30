import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict


def _to_dynamodb_safe(obj: Any) -> Any:
    """Convert floats to Decimal so boto3 DynamoDB accepts the payload."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamodb_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamodb_safe(v) for v in obj]
    return obj


class AWSMigrationStore:
    def __init__(
        self,
        s3_bucket: str,
        dynamodb_table: str,
        region_name: str = "us-east-1",
        dry_run: bool = False,
    ):
        self.s3_bucket = s3_bucket
        self.dynamodb_table = dynamodb_table
        self.region_name = region_name
        self.dry_run = dry_run

        if not dry_run:
            import boto3

            self.s3 = boto3.client("s3", region_name=region_name)
            self.dynamodb = boto3.resource("dynamodb", region_name=region_name)
            self.table = self.dynamodb.Table(dynamodb_table)

    def upload_artifacts(
        self,
        task_id: str,
        repo_path: Path,
        reports_path: Path,
    ) -> Dict[str, str]:
        """Upload code snapshots, patches, and experiment logs to Amazon S3."""
        uris: Dict[str, str] = {}
        artifacts = {
            "patch": reports_path / "migration.patch",
            "report": reports_path / "migration_report.json",
        }

        for label, file_path in artifacts.items():
            if not file_path.exists():
                continue
            s3_key = f"migrations/{task_id}/{file_path.name}"
            uris[label] = f"s3://{self.s3_bucket}/{s3_key}"
            if not self.dry_run:
                self.s3.upload_file(str(file_path), self.s3_bucket, s3_key)

        # Upload original source snapshot
        for src_file in sorted((repo_path / "src").rglob("*.py")):
            rel = src_file.relative_to(repo_path).as_posix()
            s3_key = f"migrations/{task_id}/snapshots/{rel}"
            if not self.dry_run:
                self.s3.upload_file(str(src_file), self.s3_bucket, s3_key)

        uris["snapshot_prefix"] = f"s3://{self.s3_bucket}/migrations/{task_id}/snapshots/"
        return uris

    def record_task_state(
        self,
        task_id: str,
        report_payload: Dict[str, Any],
        s3_uris: Dict[str, str],
    ) -> Dict[str, Any]:
        """Save task state, attempt history, and approval status to Amazon DynamoDB."""
        item = {
            "task_id": task_id,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "status": report_payload["metrics"]["review_status"],
            "stop_reason": report_payload["stop_reason"],
            "metrics": report_payload["metrics"],
            "attempts": report_payload["attempts"],
            "artifacts": s3_uris,
        }

        if not self.dry_run:
            self.table.put_item(Item=_to_dynamodb_safe(item))
        return item