import os
from dataclasses import dataclass
from typing import Optional

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


@dataclass(frozen=True)
class Settings:
    aws_profile: Optional[str] = os.getenv("AWS_PROFILE") or None
    aws_region: str = os.getenv("AWS_REGION", "eu-north-1")
    s3_bucket: str = os.getenv("MIGRATION_S3_BUCKET", "code-migration-artifacts-bucket")
    dynamodb_table: str = os.getenv("MIGRATION_DDB_TABLE", "CodeMigrationTasks")
    cloudwatch_log_group: str = os.getenv(
        "MIGRATION_CW_LOG_GROUP", "/code-migration-agent/runs"
    )
    bedrock_model_id: str = os.getenv("BEDROCK_MODEL_ID", "eu.amazon.nova-pro-v1:0")
    max_attempts: int = int(os.getenv("MIGRATION_MAX_ATTEMPTS", "3"))
    test_timeout_seconds: int = int(os.getenv("MIGRATION_TEST_TIMEOUT", "60"))
    aws_max_retries: int = int(os.getenv("MIGRATION_AWS_MAX_RETRIES", "3"))


settings = Settings()
