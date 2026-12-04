"""Check AWS Academy Learner Lab credentials and service permissions safely.

Reads credentials from standard AWS locations (~/.aws/credentials, environment,
or code-migration-agent/.env) without ever printing secret keys.
"""

import os
import sys
from pathlib import Path

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass


def main() -> int:
    region = os.getenv("AWS_REGION", "us-east-1")
    print(f"Checking AWS access in region '{region}'...\n")

    try:
        sts = boto3.client("sts", region_name=region)
        ident = sts.get_caller_identity()
        print(f"[OK]   STS Identity : {ident['Arn']} (Account: {ident['Account']})")
    except NoCredentialsError:
        print("[FAIL] No AWS credentials found in ~/.aws/credentials, environment, or .env")
        return 1
    except Exception as exc:
        print(f"[FAIL] STS error: {type(exc).__name__}: {exc}")
        return 1

    checks = [
        ("S3 (list_buckets)", lambda: f"{len(boto3.client('s3', region_name=region).list_buckets().get('Buckets', []))} buckets"),
        ("DynamoDB (list_tables)", lambda: boto3.client("dynamodb", region_name=region).list_tables().get("TableNames", [])),
        ("CloudWatch Logs", lambda: f"{len(boto3.client('logs', region_name=region).describe_log_groups(limit=5).get('logGroups', []))} log groups (first 5)"),
        ("Bedrock (list models)", lambda: [m["modelId"] for m in boto3.client("bedrock", region_name=region).list_foundation_models().get("modelSummaries", [])[:8]]),
        ("Step Functions", lambda: f"{len(boto3.client('stepfunctions', region_name=region).list_state_machines().get('stateMachines', []))} state machines"),
        ("CodeBuild", lambda: boto3.client("codebuild", region_name=region).list_projects().get("projects", [])),
        ("EC2", lambda: f"{len(boto3.client('ec2', region_name=region).describe_instances().get('Reservations', []))} reservations"),
    ]

    for label, fn in checks:
        try:
            res = fn()
            print(f"[OK]   {label:<24}: {res}")
        except ClientError as exc:
            err = exc.response.get("Error", {})
            print(f"[DENY] {label:<24}: {err.get('Code')} — {err.get('Message', '')[:120]}")
        except Exception as exc:
            print(f"[ERR]  {label:<24}: {type(exc).__name__} — {str(exc)[:120]}")

    # Optional quick Bedrock Converse smoke test with Nova Lite / Claude Haiku if Bedrock list succeeded
    try:
        br = boto3.client("bedrock-runtime", region_name=region)
        for test_model in (
            "amazon.nova-lite-v1:0",
            "amazon.nova-micro-v1:0",
            "anthropic.claude-3-haiku-20240307-v1:0",
            "anthropic.claude-3-5-sonnet-20241022-v2:0",
        ):
            try:
                resp = br.converse(
                    modelId=test_model,
                    messages=[{"role": "user", "content": [{"text": "Reply with OK."}]}],
                    inferenceConfig={"maxTokens": 10, "temperature": 0.0},
                )
                reply = resp["output"]["message"]["content"][0]["text"].strip()
                print(f"[OK]   Bedrock Invoke ({test_model}): {reply!r}")
                break
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code")
                msg = exc.response.get("Error", {}).get("Message", "")[:100]
                print(f"[INFO] Bedrock Invoke ({test_model}): {code} — {msg}")
    except Exception as exc:
        print(f"[ERR]  Bedrock Runtime client error: {exc}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
