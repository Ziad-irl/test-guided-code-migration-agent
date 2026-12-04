import json
import logging
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)


def _to_dynamodb_safe(obj: Any) -> Any:
    """Convert floats to Decimal so boto3 DynamoDB accepts the payload."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamodb_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamodb_safe(v) for v in obj]
    return obj


class AWSStorageError(RuntimeError):
    """Raised when AWS storage operations fail after exhausting bounded retries."""

    def __init__(self, message: str, retry_count: int, operation: str):
        super().__init__(message)
        self.retry_count = retry_count
        self.operation = operation


class AWSMigrationStore:
    def __init__(
        self,
        s3_bucket: str,
        dynamodb_table: str,
        region_name: str = "eu-north-1",
        profile_name: Optional[str] = None,
        dry_run: bool = False,
        max_retries: int = 3,
        backoff_seconds: float = 0.5,
        cloudwatch_log_group: Optional[str] = None,
        s3_client: Any = None,
        dynamodb_table_resource: Any = None,
        logs_client: Any = None,
    ):
        self.s3_bucket = s3_bucket
        self.dynamodb_table = dynamodb_table
        self.region_name = region_name
        self.profile_name = profile_name
        self.dry_run = dry_run
        self.max_retries = max(1, max_retries)
        self.backoff_seconds = backoff_seconds
        self.cloudwatch_log_group = cloudwatch_log_group

        self.s3 = s3_client
        self.table = dynamodb_table_resource
        self.logs = logs_client

        if not dry_run:
            import boto3
            from botocore.config import Config

            session = boto3.Session(profile_name=profile_name, region_name=region_name)
            client_cfg = Config(retries={"max_attempts": 5, "mode": "adaptive"})

            if self.s3 is None:
                self.s3 = session.client("s3", config=client_cfg)

                def _drop_expect_header(request, **kwargs):
                    request.headers.pop("Expect", None)

                self.s3.meta.events.register("before-send.s3.*", _drop_expect_header)
            if self.table is None:
                dynamodb = session.resource("dynamodb", config=client_cfg)
                self.table = dynamodb.Table(dynamodb_table)
            if self.logs is None and cloudwatch_log_group:
                self.logs = session.client("logs", config=client_cfg)

    def _run_with_retries(self, operation: str, fn: Callable[[], Any]) -> tuple[Any, int]:
        """Execute an AWS call with bounded retries (Scenario S5 compliance)."""
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                return fn(), attempt - 1
            except Exception as exc:
                last_exc = exc
                logger.error(
                    "AWS %s failed (attempt %d/%d): %s",
                    operation,
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries and self.backoff_seconds > 0:
                    time.sleep(self.backoff_seconds * attempt)

        raise AWSStorageError(
            f"AWS {operation} failed after {self.max_retries} attempts: {last_exc}",
            retry_count=self.max_retries,
            operation=operation,
        ) from last_exc

    def upload_artifacts(
        self,
        task_id: str,
        repo_path: Path,
        reports_path: Path,
    ) -> Dict[str, str]:
        """Upload private encrypted code snapshots, patches, and reports to Amazon S3."""
        uris: Dict[str, str] = {}
        extra_args = {"ServerSideEncryption": "AES256"}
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
                self._run_with_retries(
                    f"s3.upload_file({s3_key})",
                    lambda fp=str(file_path), key=s3_key: self.s3.upload_file(
                        fp, self.s3_bucket, key, ExtraArgs=extra_args
                    ),
                )

        # Upload original source snapshot
        src_dir = repo_path / "src"
        if src_dir.exists():
            for src_file in sorted(src_dir.rglob("*.py")):
                rel = src_file.relative_to(repo_path).as_posix()
                s3_key = f"migrations/{task_id}/snapshots/{rel}"
                if not self.dry_run:
                    self._run_with_retries(
                        f"s3.upload_file({s3_key})",
                        lambda fp=str(src_file), key=s3_key: self.s3.upload_file(
                            fp, self.s3_bucket, key, ExtraArgs=extra_args
                        ),
                    )

        uris["snapshot_prefix"] = f"s3://{self.s3_bucket}/migrations/{task_id}/snapshots/"
        uris["encryption"] = "AES256"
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
            "sync_mode": "DRY_RUN" if self.dry_run else "LIVE_AWS",
        }

        if not self.dry_run:
            self._run_with_retries(
                "dynamodb.put_item",
                lambda: self.table.put_item(Item=_to_dynamodb_safe(item)),
            )
        return item

    def update_review_decision(
        self,
        task_id: str,
        decision: str,
        reviewer: str,
        notes: str = "",
    ) -> Dict[str, Any]:
        """Record human reviewer approval/rejection decision in DynamoDB."""
        review_status = "APPROVED_BY_HUMAN" if decision.upper() == "APPROVED" else "REJECTED_BY_HUMAN"
        review_payload = {
            "decision": decision.upper(),
            "reviewer": reviewer,
            "notes": notes,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": review_status,
        }

        if not self.dry_run:
            self._run_with_retries(
                "dynamodb.update_item",
                lambda: self.table.update_item(
                    Key={"task_id": task_id},
                    UpdateExpression="SET #st = :st, human_review = :hr, updated_at = :ua",
                    ExpressionAttributeNames={"#st": "status"},
                    ExpressionAttributeValues={
                        ":st": review_status,
                        ":hr": review_payload,
                        ":ua": review_payload["timestamp"],
                    },
                ),
            )
        return review_payload

    def log_run_event(self, task_id: str, event: Dict[str, Any]) -> bool:
        """Emit structured JSON audit log to Amazon CloudWatch Logs (when configured)."""
        if self.dry_run or not self.logs or not self.cloudwatch_log_group:
            return False

        stream_name = f"run-{task_id}"
        try:
            try:
                self.logs.create_log_group(logGroupName=self.cloudwatch_log_group)
            except Exception:
                pass
            try:
                self.logs.create_log_stream(
                    logGroupName=self.cloudwatch_log_group, logStreamName=stream_name
                )
            except Exception:
                pass
            self.logs.put_log_events(
                logGroupName=self.cloudwatch_log_group,
                logStreamName=stream_name,
                logEvents=[
                    {
                        "timestamp": int(time.time() * 1000),
                        "message": json.dumps(event, default=str),
                    }
                ],
            )
            return True
        except Exception as exc:
            logger.warning("CloudWatch log emission skipped: %s", exc)
            return False
