import difflib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional

from agent.tools import ConstrainedWorkspaceTools
from engine.repair_engine import RepairReport


@dataclass
class EvaluationMetrics:
    protected_tests_passed: bool
    total_attempts: int
    max_attempts: int
    files_changed: int
    lines_added: int
    lines_removed: int
    total_change_size: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    review_status: str


class CodeMigrationAgent:
    # Claude 3.5 Sonnet pricing per 1M tokens
    INPUT_COST_PER_1M = 3.00
    OUTPUT_COST_PER_1M = 15.00

    def __init__(
        self,
        repository_path: str | Path,
        workspace_path: str | Path,
        model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0",
        region_name: str = "us-east-1",
        custom_llm_fn: Optional[Callable[[str, str], tuple[str, int, int]]] = None,
    ):
        self.repository_path = Path(repository_path).resolve()
        self.workspace_path = Path(workspace_path).resolve()
        self.model_id = model_id
        self.region_name = region_name
        self.custom_llm_fn = custom_llm_fn
        self.tools = ConstrainedWorkspaceTools(workspace_path=self.workspace_path)
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def _invoke_bedrock(self, system_prompt: str, user_prompt: str) -> str:
        if self.custom_llm_fn is not None:
            text, in_tok, out_tok = self.custom_llm_fn(system_prompt, user_prompt)
            self.total_input_tokens += in_tok
            self.total_output_tokens += out_tok
            return text

        import boto3

        client = boto3.client("bedrock-runtime", region_name=self.region_name)
        response = client.converse(
            modelId=self.model_id,
            system=[{"text": system_prompt}],
            messages=[{"role": "user", "content": [{"text": user_prompt}]}],
            inferenceConfig={"temperature": 0.0, "maxTokens": 4096},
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
        diff_chunks: List[str] = []
        files_changed = 0
        lines_added = 0
        lines_removed = 0

        orig_src = self.repository_path / "src"
        work_src = self.workspace_path / "src"

        for orig_file in sorted(orig_src.rglob("*.py")):
            rel = orig_file.relative_to(self.repository_path)
            work_file = self.workspace_path / rel
            if not work_file.exists():
                continue

            orig_lines = orig_file.read_text(encoding="utf-8").splitlines(keepends=True)
            work_lines = work_file.read_text(encoding="utf-8").splitlines(keepends=True)

            if orig_lines != work_lines:
                files_changed += 1
                diff = list(
                    difflib.unified_diff(
                        orig_lines,
                        work_lines,
                        fromfile=f"a/{rel.as_posix()}",
                        tofile=f"b/{rel.as_posix()}",
                    )
                )
                diff_chunks.extend(diff)
                for line in diff:
                    if line.startswith("+") and not line.startswith("+++"):
                        lines_added += 1
                    elif line.startswith("-") and not line.startswith("---"):
                        lines_removed += 1

        cost_usd = round(
            (self.total_input_tokens / 1_000_000) * self.INPUT_COST_PER_1M
            + (self.total_output_tokens / 1_000_000) * self.OUTPUT_COST_PER_1M,
            6,
        )

        metrics = EvaluationMetrics(
            protected_tests_passed=repair_report.success,
            total_attempts=repair_report.total_attempts,
            max_attempts=repair_report.max_attempts,
            files_changed=files_changed,
            lines_added=lines_added,
            lines_removed=lines_removed,
            total_change_size=lines_added + lines_removed,
            input_tokens=self.total_input_tokens,
            output_tokens=self.total_output_tokens,
            estimated_cost_usd=cost_usd,
            review_status="READY_FOR_HUMAN_REVIEW" if repair_report.success else "REJECTED_NEEDS_ATTENTION",
        )

        report_payload = {
            "metrics": asdict(metrics),
            "stop_reason": repair_report.stop_reason,
            "attempts": [asdict(a) for a in repair_report.attempts],
            "unified_diff": "".join(diff_chunks),
        }

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "migration_report.json").write_text(
            json.dumps(report_payload, indent=2), encoding="utf-8"
        )
        (out_path / "migration.patch").write_text("".join(diff_chunks), encoding="utf-8")
        return report_payload