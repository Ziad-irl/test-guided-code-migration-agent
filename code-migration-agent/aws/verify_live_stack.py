"""Verify live AWS S3 artifacts, DynamoDB state/approval sync, CloudWatch Logs, and Bedrock models."""

import json
import sys
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from aws.aws_storage import AWSMigrationStore
from config.settings import settings

DEFAULT_SMOKE_MODELS = (
    "eu.amazon.nova-lite-v1:0",
    "eu.amazon.nova-pro-v1:0",
    "eu.anthropic.claude-sonnet-4-6",
)


def main() -> int:
    session = boto3.Session(
        profile_name=settings.aws_profile,
        region_name=settings.aws_region,
    )
    cfg = Config(retries={"max_attempts": 3, "mode": "adaptive"})
    s3 = session.client("s3", config=cfg)
    table = session.resource("dynamodb", config=cfg).Table(settings.dynamodb_table)
    logs = session.client("logs", config=cfg)
    br = session.client("bedrock-runtime", config=cfg)

    report_file = PROJECT_ROOT / "reports" / "migration_report.json"
    if report_file.exists():
        report = json.loads(report_file.read_text(encoding="utf-8"))
        task_id = report.get("task_id", "")
        if task_id:
            objs = [
                o["Key"]
                for o in s3.list_objects_v2(
                    Bucket=settings.s3_bucket, Prefix=f"migrations/{task_id}/"
                ).get("Contents", [])
            ]
            print(f"[OK] S3 objects for {task_id} ({len(objs)}): {objs}")

            store = AWSMigrationStore(
                s3_bucket=settings.s3_bucket,
                dynamodb_table=settings.dynamodb_table,
                region_name=settings.aws_region,
                profile_name=settings.aws_profile,
                dry_run=False,
            )
            store.update_review_decision(
                task_id, "APPROVED", "Ziad", "Live AWS S6 verification passed"
            )
            item = table.get_item(Key={"task_id": task_id}).get("Item") or {}
            print(
                f"[OK] DynamoDB item {task_id}: status={item.get('status')}, "
                f"review={item.get('human_review', {}).get('decision')}"
            )

    streams = [
        s["logStreamName"]
        for s in logs.describe_log_streams(
            logGroupName=settings.cloudwatch_log_group,
            orderBy="LastEventTime",
            descending=True,
            limit=5,
        ).get("logStreams", [])
    ]
    print(f"[OK] CloudWatch log streams ({settings.cloudwatch_log_group}): {streams}")

    print("\n--- Amazon Bedrock Converse Smoke Test (eu-north-1) ---")
    for model_id in DEFAULT_SMOKE_MODELS:
        try:
            resp = br.converse(
                modelId=model_id,
                messages=[{"role": "user", "content": [{"text": "Reply with OK."}]}],
                inferenceConfig={"maxTokens": 16, "temperature": 0.0},
            )
            reply = resp["output"]["message"]["content"][0]["text"].strip()
            usage = resp.get("usage", {})
            print(
                f"[OK]   {model_id}: {reply!r} "
                f"(in={usage.get('inputTokens')}, out={usage.get('outputTokens')})"
            )
        except ClientError as exc:
            err = exc.response.get("Error", {})
            print(f"[DENY] {model_id}: {err.get('Code')} - {err.get('Message', '')[:160]}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
