import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional

from agent.tools import ConstrainedWorkspaceTools
from config.settings import settings
from engine.diff_manager import DiffManager
from engine.repair_engine import RepairReport


@dataclass
class EvaluationMetrics:
    protected_tests_passed: bool
    tests_passed: int
    tests_failed: int
    tests_errors: int
    tests_total: int
    test_pass_rate: float
    total_attempts: int
    max_attempts: int
    duration_seconds: float
    files_changed: int
    changed_files: List[str] = field(default_factory=list)
    unauthorized_changes: int = 0
    lines_added: int = 0
    lines_removed: int = 0
    total_change_size: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    review_status: str = "REJECTED_NEEDS_ATTENTION"


class CodeMigrationAgent:
    # Default pricing per 1M tokens (overridden per model when known)
    MODEL_PRICING_PER_1M: Dict[str, tuple[float, float]] = {
        "eu.amazon.nova-lite-v1:0": (0.06, 0.24),
        "amazon.nova-lite-v1:0": (0.06, 0.24),
        "eu.amazon.nova-pro-v1:0": (0.80, 3.20),
        "amazon.nova-pro-v1:0": (0.80, 3.20),
        "eu.anthropic.claude-sonnet-4-6": (3.00, 15.00),
        "anthropic.claude-3-5-sonnet-20241022-v2:0": (3.00, 15.00),
    }
    INPUT_COST_PER_1M = 3.00
    OUTPUT_COST_PER_1M = 15.00

    def __init__(
        self,
        repository_path: str | Path,
        workspace_path: str | Path,
        model_id: str | None = None,
        region_name: str | None = None,
        profile_name: str | None = None,
        custom_llm_fn: Optional[Callable[[str, str], tuple[str, int, int]]] = None,
    ):
        self.repository_path = Path(repository_path).resolve()
        self.workspace_path = Path(workspace_path).resolve()
        self.model_id = model_id or settings.bedrock_model_id
        self.region_name = region_name or settings.aws_region
        self.profile_name = profile_name if profile_name is not None else settings.aws_profile
        self.custom_llm_fn = custom_llm_fn
        self.tools = ConstrainedWorkspaceTools(workspace_path=self.workspace_path)
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self._bedrock_client = None

        if self.model_id in self.MODEL_PRICING_PER_1M:
            self.INPUT_COST_PER_1M, self.OUTPUT_COST_PER_1M = self.MODEL_PRICING_PER_1M[
                self.model_id
            ]

    def _get_bedrock_client(self):
        if self._bedrock_client is None:
            import boto3
            from botocore.config import Config

            session = boto3.Session(
                profile_name=self.profile_name,
                region_name=self.region_name,
            )
            self._bedrock_client = session.client(
                "bedrock-runtime",
                config=Config(retries={"max_attempts": 5, "mode": "adaptive"}),
            )
        return self._bedrock_client

    def _invoke_bedrock(self, system_prompt: str, user_prompt: str) -> str:
        if self.custom_llm_fn is not None:
            text, in_tok, out_tok = self.custom_llm_fn(system_prompt, user_prompt)
            self.total_input_tokens += in_tok
            self.total_output_tokens += out_tok
            return text

        client = self._get_bedrock_client()
        response = client.converse(
            modelId=self.model_id,
            system=[{"text": system_prompt}],
            messages=[{"role": "user", "content": [{"text": user_prompt}]}],
            inferenceConfig={"temperature": 0.0, "maxTokens": 2048},
        )
        usage = response.get("usage", {})
        self.total_input_tokens += usage.get("inputTokens", 0)
        self.total_output_tokens += usage.get("outputTokens", 0)
        return response["output"]["message"]["content"][0]["text"]

    def _build_prompt(self, attempt_num: int, error_msg: str, raw_output: str) -> tuple[str, str]:
        system_prompt = (
            "You are a constrained Code Migration Agent. Upgrade the Python files in `src/` "
            "according to `docs/` rules while keeping changes minimal (low unnecessary change size). "
            "Do NOT attempt to modify `tests/`. Return updated files using exact blocks:\n"
            "### FILE: src/filename.py\n```python\n<full updated code>\n```"
        )

        files_context = []
        for rel_path in self.tools.list_permitted_files():
            content = self.tools.read_file(rel_path)
            files_context.append(f"--- {rel_path} ---\n{content}")

        user_prompt = (
            f"Migration Attempt: {attempt_num}\n"
            f"Test Failure Summary:\n{error_msg}\n\n"
            f"Pytest Output:\n{raw_output[-2000:]}\n\n"
            f"Permitted Repository Files:\n" + "\n\n".join(files_context)
        )
        return system_prompt, user_prompt

    def _apply_llm_patches(self, llm_response: str) -> List[str]:
        pattern = re.compile(r"### FILE:\s*([^\n]+)\n```(?:python)?\n(.*?)```", re.DOTALL)
        matches = pattern.findall(llm_response)
        summaries: List[str] = []
        for rel_path, code in matches:
            clean_path = rel_path.strip()
            status = self.tools.write_copy(clean_path, code.strip() + "\n")
            summaries.append(status)
        return summaries

    def repair_callback(self, attempt_num: int, error_msg: str, raw_output: str) -> str:
        """Passed directly into RepairEngine(..., repair_callback=agent.repair_callback)."""
        sys_prompt, usr_prompt = self._build_prompt(attempt_num, error_msg, raw_output)
        llm_reply = self._invoke_bedrock(sys_prompt, usr_prompt)
        applied = self._apply_llm_patches(llm_reply)
        if not applied:
            return "No valid file patches returned by model."
        return "; ".join(applied)

    def generate_diff_and_report(
        self, repair_report: RepairReport, output_dir: str | Path = "reports"
    ) -> Dict:
        diff_mgr = DiffManager(
            repository_path=self.repository_path,
            workspace_path=self.workspace_path,
            allowed_write_dirs=self.tools.allowed_write_dirs,
        )
        diff_summary = diff_mgr.compute_diff()

        cost_usd = round(
            (self.total_input_tokens / 1_000_000) * self.INPUT_COST_PER_1M
            + (self.total_output_tokens / 1_000_000) * self.OUTPUT_COST_PER_1M,
            6,
        )

        last_attempt = repair_report.attempts[-1] if repair_report.attempts else None
        tests_passed = last_attempt.passed_count if last_attempt else 0
        tests_failed = last_attempt.failed_count if last_attempt else 0
        tests_errors = last_attempt.error_count if last_attempt else 0
        tests_total = tests_passed + tests_failed + tests_errors
        pass_rate = round((tests_passed / tests_total) * 100.0, 2) if tests_total > 0 else (
            100.0 if repair_report.success else 0.0
        )

        unauthorized_count = len(diff_summary.unauthorized_files)
        ready = repair_report.success and unauthorized_count == 0

        metrics = EvaluationMetrics(
            protected_tests_passed=repair_report.success,
            tests_passed=tests_passed,
            tests_failed=tests_failed,
            tests_errors=tests_errors,
            tests_total=tests_total,
            test_pass_rate=pass_rate,
            total_attempts=repair_report.total_attempts,
            max_attempts=repair_report.max_attempts,
            duration_seconds=repair_report.total_duration,
            files_changed=diff_summary.files_changed,
            changed_files=diff_summary.changed_files,
            unauthorized_changes=unauthorized_count,
            lines_added=diff_summary.lines_added,
            lines_removed=diff_summary.lines_removed,
            total_change_size=diff_summary.total_change_size,
            input_tokens=self.total_input_tokens,
            output_tokens=self.total_output_tokens,
            estimated_cost_usd=cost_usd,
            review_status="READY_FOR_HUMAN_REVIEW" if ready else "REJECTED_NEEDS_ATTENTION",
        )

        report_payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metrics": asdict(metrics),
            "stop_reason": repair_report.stop_reason,
            "unauthorized_files": diff_summary.unauthorized_files,
            "attempts": [asdict(a) for a in repair_report.attempts],
            "unified_diff": diff_summary.unified_diff,
        }

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "migration_report.json").write_text(
            json.dumps(report_payload, indent=2), encoding="utf-8"
        )
        (out_path / "migration.patch").write_text(
            diff_summary.unified_diff, encoding="utf-8"
        )
        return report_payload
