"""MLENG Benchmark & Ablation Evaluation Runner.

Evaluates migration strategies across the 8-case multi-difficulty benchmark suite:
  1. deterministic : Core rule-based CodeMigrator only (0 LLM tokens, Pass@1)
  2. zero_shot     : Single-shot LLM patch without iterative test-feedback retry (Pass@1)
  3. test_guided   : Pure LLM with iterative pytest-guided repair loop (Pass@3)
  4. hybrid        : Stage 1 deterministic rules -> Stage 2 LLM fallback only on failure

Computes all KPI Register metrics (docs/05_KPI_Register_and_Measurement_Plan.pdf),
separates local execution runtime from LLM API latency, and exports both JSON and
Markdown reports for presentation and Streamlit visualization.

Usage examples:
  # Run real deterministic baseline (no credentials needed)
  python -m benchmark.evaluate

  # Run full ablation with live Amazon Bedrock (compare 2 models)
  python -m benchmark.evaluate --provider bedrock --models anthropic.claude-3-5-sonnet-20241022-v2:0 amazon.nova-pro-v1:0

  # Run full ablation with local Ollama
  python -m benchmark.evaluate --provider ollama --models qwen2.5-coder:7b

  # Run full ablation with an OpenAI-compatible API (e.g., Groq / OpenRouter)
  python -m benchmark.evaluate --provider openai-compatible --base-url https://api.groq.com/openai/v1 --models llama-3.3-70b-versatile
"""

import argparse
import json
import os
import statistics
import sys
import tempfile
import time
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# Ensure project root is importable when invoked as a script or module
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.migration_agent import CodeMigrationAgent
from agent.planner import MigrationPlanner
from benchmark.cases import BENCHMARK_CASES, BenchmarkCase
from config.settings import settings
from engine.diff_manager import DiffManager
from engine.repair_engine import RepairEngine
from engine.repository_reader import RepositoryReader
from engine.test_runner import TestRunner
from main import (
    build_deterministic_repair_callback,
    build_hybrid_repair_callback,
    reset_workspace,
)

# Approximate USD pricing per 1M tokens (input, output) for common Bedrock & open models
MODEL_PRICING_PER_1M: Dict[str, tuple[float, float]] = {
    "eu.anthropic.claude-sonnet-4-6": (3.00, 15.00),
    "anthropic.claude-3-5-sonnet-20241022-v2:0": (3.00, 15.00),
    "anthropic.claude-3-5-sonnet-20240620-v1:0": (3.00, 15.00),
    "anthropic.claude-3-haiku-20240307-v1:0": (0.25, 1.25),
    "eu.amazon.nova-pro-v1:0": (0.80, 3.20),
    "amazon.nova-pro-v1:0": (0.80, 3.20),
    "eu.amazon.nova-2-lite-v1:0": (0.30, 2.50),
    "eu.amazon.nova-lite-v1:0": (0.06, 0.24),
    "amazon.nova-lite-v1:0": (0.06, 0.24),
    "eu.amazon.nova-micro-v1:0": (0.035, 0.14),
    "qwen.qwen3-coder-30b-a3b-v1:0": (0.22, 0.80),
    "meta.llama3-1-70b-instruct-v1:0": (0.72, 0.72),
}


@dataclass
class CaseRunResult:
    case_id: str
    case_name: str
    difficulty: str
    category: str
    strategy: str
    model_id: str
    passed: bool
    tests_passed: int
    tests_total: int
    test_pass_rate: float
    attempts_used: int
    max_attempts: int
    llm_calls: int
    local_runtime_sec: float
    llm_latency_sec: float
    total_runtime_sec: float
    files_changed: int
    total_change_size: int
    unauthorized_changes: int
    source_preserved: bool
    report_complete: bool
    failure_diagnosed: bool
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    stop_reason: str


@dataclass
class StrategySummary:
    strategy: str
    model_id: str
    provider: str
    sample_size: int
    passed_cases: int
    successful_migration_rate_pct: float
    overall_test_pass_rate_pct: float
    median_local_runtime_sec: float
    median_llm_latency_sec: float
    median_total_runtime_sec: float
    unauthorized_file_changes: int
    source_preservation_rate_pct: float
    report_completeness_pct: float
    failure_diagnosis_coverage_pct: float
    avg_attempts: float
    avg_diff_size: float
    total_llm_calls: int
    llm_calls_avoided_pct: float
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    cost_per_success_usd: Optional[float]
    by_difficulty: Dict[str, Dict[str, Any]] = field(default_factory=dict)


def _make_timed_llm_fn(
    provider: str,
    model_id: str,
    region: str,
    profile_name: Optional[str],
    base_url: str,
    api_key: str,
    ollama_host: str,
    latency_sink: List[float],
) -> Callable[[str, str], tuple[str, int, int]]:
    """Create a timed LLM callable for Bedrock, Ollama, or OpenAI-compatible APIs."""
    bedrock_client = None
    if provider == "bedrock":
        import boto3
        from botocore.config import Config

        session = boto3.Session(profile_name=profile_name, region_name=region)
        bedrock_client = session.client(
            "bedrock-runtime",
            config=Config(retries={"max_attempts": 5, "mode": "adaptive"}),
        )

    def _call(system_prompt: str, user_prompt: str) -> tuple[str, int, int]:
        t0 = time.monotonic()
        if provider == "bedrock":
            response = bedrock_client.converse(
                modelId=model_id,
                system=[{"text": system_prompt}],
                messages=[{"role": "user", "content": [{"text": user_prompt}]}],
                inferenceConfig={"temperature": 0.0, "maxTokens": 2048},
            )
            usage = response.get("usage", {})
            text = response["output"]["message"]["content"][0]["text"]
            in_tok = usage.get("inputTokens", 0)
            out_tok = usage.get("outputTokens", 0)
        elif provider == "ollama":
            payload = {
                "model": model_id,
                "stream": False,
                "options": {"temperature": 0.0},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            req = urllib.request.Request(
                f"{ollama_host.rstrip('/')}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["message"]["content"]
            in_tok = data.get("prompt_eval_count", 0)
            out_tok = data.get("eval_count", 0)
        elif provider == "openai-compatible":
            payload = {
                "model": model_id,
                "temperature": 0.0,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            req = urllib.request.Request(
                f"{base_url.rstrip('/')}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
            )
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            in_tok = usage.get("prompt_tokens", 0)
            out_tok = usage.get("completion_tokens", 0)
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

        latency_sink.append(time.monotonic() - t0)
        return text, in_tok, out_tok

    return _call


def run_single_case(
    case: BenchmarkCase,
    strategy: str,
    provider: str = "none",
    model_id: str = "deterministic-rules",
    region: str = "eu-north-1",
    profile_name: Optional[str] = None,
    base_url: str = "",
    api_key: str = "",
    ollama_host: str = "http://localhost:11434",
    custom_llm_fn: Optional[Callable[[str, str], tuple[str, int, int]]] = None,
) -> CaseRunResult:
    """Materialize a benchmark case in an isolated temp dir and run the given strategy."""
    with tempfile.TemporaryDirectory(prefix=f"bench_{case.case_id}_") as tmp:
        tmp_root = Path(tmp)
        repo_path = case.materialize(tmp_root / "repos")
        workspace_path = tmp_root / "workspace"
        reports_path = tmp_root / "reports"

        before_hashes = DiffManager.snapshot_directory_hashes(repo_path)
        t_total_start = time.monotonic()

        reset_workspace(repo_path, workspace_path)
        repo_files = RepositoryReader(repo_path).load_repository()
        plan = MigrationPlanner(source_version="1", target_version="2").create_plan(repo_files)

        llm_latencies: List[float] = []
        llm_fn: Optional[Callable[[str, str], tuple[str, int, int]]] = None

        if strategy != "deterministic":
            if custom_llm_fn is not None:
                def _wrapped(sys_p: str, usr_p: str) -> tuple[str, int, int]:
                    t0 = time.monotonic()
                    res = custom_llm_fn(sys_p, usr_p)
                    llm_latencies.append(time.monotonic() - t0)
                    return res
                llm_fn = _wrapped
            else:
                llm_fn = _make_timed_llm_fn(
                    provider=provider,
                    model_id=model_id,
                    region=region,
                    profile_name=profile_name,
                    base_url=base_url,
                    api_key=api_key,
                    ollama_host=ollama_host,
                    latency_sink=llm_latencies,
                )

        agent = CodeMigrationAgent(
            repository_path=repo_path,
            workspace_path=workspace_path,
            model_id=model_id,
            region_name=region,
            profile_name=profile_name,
            custom_llm_fn=llm_fn,
        )

        # Apply accurate per-model pricing if known (0.0 for local Ollama / deterministic)
        if strategy == "deterministic" or provider == "ollama":
            agent.INPUT_COST_PER_1M = 0.0
            agent.OUTPUT_COST_PER_1M = 0.0
        elif model_id in MODEL_PRICING_PER_1M:
            agent.INPUT_COST_PER_1M, agent.OUTPUT_COST_PER_1M = MODEL_PRICING_PER_1M[model_id]

        if strategy == "deterministic":
            max_attempts = 2
            repair_cb = build_deterministic_repair_callback(repo_path, workspace_path, plan)
        elif strategy == "zero_shot":
            max_attempts = 2
            repair_cb = agent.repair_callback
        elif strategy == "test_guided":
            max_attempts = 4
            repair_cb = agent.repair_callback
        elif strategy == "hybrid":
            max_attempts = 4
            repair_cb = build_hybrid_repair_callback(repo_path, workspace_path, plan, agent)
        else:
            raise ValueError(f"Unknown strategy: {strategy}")

        runner = TestRunner(repository_path=repo_path, workspace_path=workspace_path)
        engine = RepairEngine(
            test_runner=runner,
            repair_callback=repair_cb,
            workspace_path=workspace_path,
            max_attempts=max_attempts,
        )

        repair_report = engine.run()
        final_report = agent.generate_diff_and_report(repair_report, output_dir=reports_path)
        total_runtime = round(time.monotonic() - t_total_start, 3)

        after_hashes = DiffManager.snapshot_directory_hashes(repo_path)
        source_preserved = before_hashes == after_hashes

        metrics = final_report["metrics"]
        llm_latency = round(sum(llm_latencies), 3)
        local_runtime = round(max(0.0, total_runtime - llm_latency), 3)

        # KPI Report Completeness check (timestamp, status, test counts, changed_files, diff)
        report_complete = all(
            [
                bool(final_report.get("timestamp")),
                bool(metrics.get("review_status")),
                "tests_passed" in metrics and "tests_total" in metrics,
                "changed_files" in metrics,
                (reports_path / "migration_report.json").exists(),
                (reports_path / "migration.patch").exists(),
            ]
        )

        # KPI Failure Diagnosis Coverage check
        failure_diagnosed = True
        if not repair_report.success:
            failure_diagnosed = bool(repair_report.stop_reason) and any(
                bool(a.error_message) for a in repair_report.attempts
            )

        return CaseRunResult(
            case_id=case.case_id,
            case_name=case.name,
            difficulty=case.difficulty,
            category=case.category,
            strategy=strategy,
            model_id=model_id if strategy != "deterministic" else "deterministic-rules",
            passed=repair_report.success,
            tests_passed=metrics["tests_passed"],
            tests_total=metrics["tests_total"],
            test_pass_rate=metrics["test_pass_rate"],
            attempts_used=metrics["total_attempts"],
            max_attempts=max_attempts,
            llm_calls=len(llm_latencies),
            local_runtime_sec=local_runtime,
            llm_latency_sec=llm_latency,
            total_runtime_sec=total_runtime,
            files_changed=metrics["files_changed"],
            total_change_size=metrics["total_change_size"],
            unauthorized_changes=metrics["unauthorized_changes"],
            source_preserved=source_preserved,
            report_complete=report_complete,
            failure_diagnosed=failure_diagnosed,
            input_tokens=metrics["input_tokens"],
            output_tokens=metrics["output_tokens"],
            estimated_cost_usd=metrics["estimated_cost_usd"],
            stop_reason=repair_report.stop_reason,
        )


def summarize_strategy(
    results: List[CaseRunResult], strategy: str, model_id: str, provider: str
) -> StrategySummary:
    n = len(results)
    passed_cases = sum(1 for r in results if r.passed)
    failed_runs = [r for r in results if not r.passed]

    total_tests_passed = sum(r.tests_passed for r in results)
    total_tests_executed = sum(r.tests_total for r in results)
    overall_test_pass_rate = (
        round((total_tests_passed / total_tests_executed) * 100.0, 2)
        if total_tests_executed > 0
        else 0.0
    )

    source_preserved_rate = (
        round((sum(1 for r in results if r.source_preserved) / n) * 100.0, 2) if n else 0.0
    )
    report_complete_rate = (
        round((sum(1 for r in results if r.report_complete) / n) * 100.0, 2) if n else 0.0
    )
    failure_diag_rate = (
        round(
            (sum(1 for r in failed_runs if r.failure_diagnosed) / len(failed_runs)) * 100.0,
            2,
        )
        if failed_runs
        else 100.0
    )

    cases_without_llm = sum(1 for r in results if r.llm_calls == 0)
    llm_avoided_pct = round((cases_without_llm / n) * 100.0, 2) if n else 0.0

    total_cost = round(sum(r.estimated_cost_usd for r in results), 6)
    cost_per_success = round(total_cost / passed_cases, 6) if passed_cases > 0 else None

    by_diff: Dict[str, Dict[str, Any]] = {}
    for diff_tier in ("easy", "medium", "hard"):
        subset = [r for r in results if r.difficulty == diff_tier]
        if subset:
            tier_passed = sum(1 for r in subset if r.passed)
            by_diff[diff_tier] = {
                "passed": tier_passed,
                "total": len(subset),
                "pass_rate_pct": round((tier_passed / len(subset)) * 100.0, 1),
            }

    return StrategySummary(
        strategy=strategy,
        model_id=model_id if strategy != "deterministic" else "deterministic-rules",
        provider="local" if strategy == "deterministic" else provider,
        sample_size=n,
        passed_cases=passed_cases,
        successful_migration_rate_pct=round((passed_cases / n) * 100.0, 2) if n else 0.0,
        overall_test_pass_rate_pct=overall_test_pass_rate,
        median_local_runtime_sec=round(statistics.median(r.local_runtime_sec for r in results), 3) if n else 0.0,
        median_llm_latency_sec=round(statistics.median(r.llm_latency_sec for r in results), 3) if n else 0.0,
        median_total_runtime_sec=round(statistics.median(r.total_runtime_sec for r in results), 3) if n else 0.0,
        unauthorized_file_changes=sum(r.unauthorized_changes for r in results),
        source_preservation_rate_pct=source_preserved_rate,
        report_completeness_pct=report_complete_rate,
        failure_diagnosis_coverage_pct=failure_diag_rate,
        avg_attempts=round(sum(r.attempts_used for r in results) / n, 2) if n else 0.0,
        avg_diff_size=round(sum(r.total_change_size for r in results) / n, 1) if n else 0.0,
        total_llm_calls=sum(r.llm_calls for r in results),
        llm_calls_avoided_pct=llm_avoided_pct,
        total_input_tokens=sum(r.input_tokens for r in results),
        total_output_tokens=sum(r.output_tokens for r in results),
        total_cost_usd=total_cost,
        cost_per_success_usd=cost_per_success,
        by_difficulty=by_diff,
    )


def render_markdown_report(payload: Dict[str, Any]) -> str:
    lines = [
        "# MLENG Code Migration Benchmark & Ablation Report",
        "",
        f"- **Generated (UTC):** `{payload['timestamp']}`",
        f"- **Benchmark Cases:** `{payload['total_cases']}` (Easy: 2, Medium: 3, Hard: 3)",
        f"- **Provider:** `{payload['provider']}`",
        "",
        "## 1. Strategy Comparison Summary",
        "",
        "| Strategy | Model | Pass Rate (Cases) | Test Pass Rate | Easy | Medium | Hard | Median Local (s) | Median LLM (s) | Avg Diff | LLM Calls | Total Cost ($) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for s in payload["summaries"]:
        easy = s["by_difficulty"].get("easy", {})
        med = s["by_difficulty"].get("medium", {})
        hard = s["by_difficulty"].get("hard", {})
        lines.append(
            f"| `{s['strategy']}` | `{s['model_id']}` | "
            f"**{s['successful_migration_rate_pct']:.1f}%** ({s['passed_cases']}/{s['sample_size']}) | "
            f"{s['overall_test_pass_rate_pct']:.1f}% | "
            f"{easy.get('passed', 0)}/{easy.get('total', 0)} | "
            f"{med.get('passed', 0)}/{med.get('total', 0)} | "
            f"{hard.get('passed', 0)}/{hard.get('total', 0)} | "
            f"{s['median_local_runtime_sec']:.3f} | "
            f"{s['median_llm_latency_sec']:.3f} | "
            f"{s['avg_diff_size']:.1f} | "
            f"{s['total_llm_calls']} ({s['llm_calls_avoided_pct']:.0f}% avoided) | "
            f"${s['total_cost_usd']:.5f} |"
        )

    lines.extend(
        [
            "",
            "## 2. KPI Register Scorecard (vs. Proposal Targets)",
            "",
            "| KPI | Target | Measured (Best Strategy) | Status |",
            "| :--- | :---: | :---: | :---: |",
        ]
    )
    best = max(
        payload["summaries"],
        key=lambda x: (x["successful_migration_rate_pct"], -x["total_cost_usd"]),
    )
    kpi_rows = [
        ("Successful Migration Rate", "≥ 80%", f"{best['successful_migration_rate_pct']:.1f}%", best["successful_migration_rate_pct"] >= 80.0),
        ("Test Pass Rate (Overall)", "≥ 95%", f"{best['overall_test_pass_rate_pct']:.1f}%", best["overall_test_pass_rate_pct"] >= 95.0),
        ("Median Local Execution Time", "≤ 60s", f"{best['median_local_runtime_sec']:.3f}s", best["median_local_runtime_sec"] <= 60.0),
        ("Unauthorized File Changes", "0", str(best["unauthorized_file_changes"]), best["unauthorized_file_changes"] == 0),
        ("Source Preservation Rate", "100%", f"{best['source_preservation_rate_pct']:.1f}%", best["source_preservation_rate_pct"] == 100.0),
        ("Report Completeness", "100%", f"{best['report_completeness_pct']:.1f}%", best["report_completeness_pct"] == 100.0),
        ("Failure Diagnosis Coverage", "≥ 90%", f"{best['failure_diagnosis_coverage_pct']:.1f}%", best["failure_diagnosis_coverage_pct"] >= 90.0),
    ]
    for name, target, val, ok in kpi_rows:
        badge = "MET" if ok else "BELOW TARGET (LLM/Hybrid Recommended)"
        lines.append(f"| {name} | {target} | **{val}** | {badge} |")

    lines.extend(
        [
            "",
            "## 3. Per-Case Breakdown",
            "",
            "| Case ID | Difficulty | Strategy | Model | Result | Tests | Attempts | Diff Size | Local (s) | LLM (s) | Cost ($) |",
            "| :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for r in payload["results"]:
        res_badge = "PASS" if r["passed"] else "FAIL"
        lines.append(
            f"| `{r['case_id']}` | {r['difficulty']} | `{r['strategy']}` | `{r['model_id']}` | "
            f"{res_badge} | {r['tests_passed']}/{r['tests_total']} | "
            f"{r['attempts_used']}/{r['max_attempts']} | {r['total_change_size']} | "
            f"{r['local_runtime_sec']:.3f} | {r['llm_latency_sec']:.3f} | ${r['estimated_cost_usd']:.5f} |"
        )

    lines.append("")
    return "\n".join(lines)


def run_benchmark(
    cases: List[BenchmarkCase] | None = None,
    provider: str = "none",
    models: List[str] | None = None,
    strategies: List[str] | None = None,
    region: str = "eu-north-1",
    profile_name: Optional[str] = None,
    base_url: str = "",
    api_key: str = "",
    ollama_host: str = "http://localhost:11434",
    output_dir: Path | None = None,
    custom_llm_fn: Optional[Callable[[str, str], tuple[str, int, int]]] = None,
) -> Dict[str, Any]:
    active_cases = cases or BENCHMARK_CASES
    all_results: List[CaseRunResult] = []
    summaries: List[StrategySummary] = []

    if provider == "none" and custom_llm_fn is None:
        run_plan = [("deterministic", "deterministic-rules")]
    else:
        chosen_strategies = strategies or ["deterministic", "zero_shot", "test_guided", "hybrid"]
        chosen_models = models or [settings.bedrock_model_id]
        run_plan = []
        if "deterministic" in chosen_strategies:
            run_plan.append(("deterministic", "deterministic-rules"))
        for model_id in chosen_models:
            for strat in chosen_strategies:
                if strat != "deterministic":
                    run_plan.append((strat, model_id))

    for strategy, model_id in run_plan:
        print(f"\n[Benchmark] Running strategy='{strategy}' model='{model_id}' ({len(active_cases)} cases)...")
        strat_results: List[CaseRunResult] = []
        for case in active_cases:
            res = run_single_case(
                case=case,
                strategy=strategy,
                provider=provider,
                model_id=model_id,
                region=region,
                profile_name=profile_name,
                base_url=base_url,
                api_key=api_key,
                ollama_host=ollama_host,
                custom_llm_fn=custom_llm_fn,
            )
            status_txt = "PASS" if res.passed else "FAIL"
            print(
                f"  - {case.case_id:<28} [{case.difficulty:<6}] -> {status_txt} "
                f"(tests={res.tests_passed}/{res.tests_total}, attempts={res.attempts_used}, "
                f"local={res.local_runtime_sec:.2f}s, llm={res.llm_latency_sec:.2f}s, cost=${res.estimated_cost_usd:.5f})"
            )
            strat_results.append(res)
            all_results.append(res)

        summary = summarize_strategy(strat_results, strategy, model_id, provider)
        summaries.append(summary)
        print(
            f"  => Summary: {summary.passed_cases}/{summary.sample_size} passed "
            f"({summary.successful_migration_rate_pct:.1f}%), median_local={summary.median_local_runtime_sec:.3f}s, "
            f"cost=${summary.total_cost_usd:.5f}"
        )

    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "provider": provider,
        "total_cases": len(active_cases),
        "cases": [
            {
                "case_id": c.case_id,
                "name": c.name,
                "difficulty": c.difficulty,
                "category": c.category,
                "description": c.description,
            }
            for c in active_cases
        ],
        "summaries": [asdict(s) for s in summaries],
        "results": [asdict(r) for r in all_results],
    }

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "benchmark_results.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )
        (output_dir / "benchmark_report.md").write_text(
            render_markdown_report(payload), encoding="utf-8"
        )

    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run MLENG Code Migration Benchmark Suite")
    parser.add_argument(
        "--provider",
        choices=["none", "bedrock", "ollama", "openai-compatible"],
        default="none",
        help="LLM provider for ablation (use 'none' for deterministic baseline only)",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=None,
        help="One or more model IDs to compare (e.g., anthropic.claude-3-5-sonnet-20241022-v2:0 amazon.nova-pro-v1:0)",
    )
    parser.add_argument(
        "--strategies",
        nargs="+",
        choices=["deterministic", "zero_shot", "test_guided", "hybrid"],
        default=["deterministic", "zero_shot", "test_guided", "hybrid"],
        help="Strategies to evaluate",
    )
    parser.add_argument("--region", default=settings.aws_region, help="AWS region for Bedrock")
    parser.add_argument("--profile", default=settings.aws_profile, help="AWS CLI profile name")
    parser.add_argument(
        "--base-url",
        default="https://api.groq.com/openai/v1",
        help="Base URL for openai-compatible provider",
    )
    parser.add_argument(
        "--api-key",
        default=os.getenv("LLM_API_KEY", ""),
        help="API key for openai-compatible provider (or set LLM_API_KEY)",
    )
    parser.add_argument(
        "--ollama-host",
        default="http://localhost:11434",
        help="Host URL for local Ollama",
    )
    parser.add_argument(
        "--output",
        default="reports",
        help="Directory for benchmark_results.json and benchmark_report.md",
    )
    args = parser.parse_args()

    out_dir = Path(args.output).resolve()
    run_benchmark(
        provider=args.provider,
        models=args.models,
        strategies=args.strategies,
        region=args.region,
        profile_name=args.profile,
        base_url=args.base_url,
        api_key=args.api_key,
        ollama_host=args.ollama_host,
        output_dir=out_dir,
    )
    print(f"\nBenchmark reports written to:\n  - {out_dir / 'benchmark_results.json'}\n  - {out_dir / 'benchmark_report.md'}")


if __name__ == "__main__":
    main()
