"""Unit tests for the MLENG multi-case benchmark and ablation evaluator."""

from benchmark.cases import BENCHMARK_CASES
from benchmark.evaluate import render_markdown_report, run_benchmark


def test_benchmark_cases_cover_all_difficulty_tiers():
    tiers = {c.difficulty for c in BENCHMARK_CASES}
    assert tiers == {"easy", "medium", "hard"}
    assert len(BENCHMARK_CASES) == 8


def test_deterministic_benchmark_generates_kpi_reports(tmp_path):
    # Run on a 2-case subset (1 easy, 1 hard) for fast unit test execution
    subset = [BENCHMARK_CASES[0], BENCHMARK_CASES[5]]
    payload = run_benchmark(
        cases=subset,
        provider="none",
        output_dir=tmp_path,
    )

    assert payload["total_cases"] == 2
    assert len(payload["summaries"]) == 1

    summary = payload["summaries"][0]
    assert summary["strategy"] == "deterministic"
    assert summary["passed_cases"] == 1  # C01 passes, C06 (pre=True) requires LLM/semantic fix
    assert summary["unauthorized_file_changes"] == 0
    assert summary["source_preservation_rate_pct"] == 100.0
    assert summary["report_completeness_pct"] == 100.0
    assert summary["failure_diagnosis_coverage_pct"] == 100.0
    assert summary["total_cost_usd"] == 0.0

    assert (tmp_path / "benchmark_results.json").exists()
    assert (tmp_path / "benchmark_report.md").exists()
    md = render_markdown_report(payload)
    assert "KPI Register Scorecard" in md
    assert "C01_basic_serialization" in md


def test_hybrid_strategy_avoids_llm_when_deterministic_succeeds(tmp_path):
    """Verify Hybrid Stage 1 solves easy cases at 0 LLM calls and falls back to LLM only on failure."""
    llm_calls = []

    def fake_llm(sys_p: str, usr_p: str) -> tuple[str, int, int]:
        llm_calls.append(1)
        fixed_c06 = """from pydantic import BaseModel, model_validator


class TelemetryEvent(BaseModel):
    device_id: str
    temperature_c: float

    @model_validator(mode="before")
    @classmethod
    def normalize_legacy_keys(cls, values):
        if isinstance(values, dict) and "temp_f" in values and "temperature_c" not in values:
            values = dict(values)
            values["temperature_c"] = round((float(values.pop("temp_f")) - 32.0) * 5.0 / 9.0, 2)
        return values


def ingest_event(payload: dict) -> dict:
    ev = TelemetryEvent.model_validate(payload)
    return ev.model_dump()
"""
        return f"### FILE: src/models.py\n```python\n{fixed_c06}```", 800, 220

    subset = [BENCHMARK_CASES[0], BENCHMARK_CASES[5]]  # C01 (easy) + C06 (hard)
    payload = run_benchmark(
        cases=subset,
        provider="bedrock",
        models=["anthropic.claude-3-5-sonnet-20241022-v2:0"],
        strategies=["hybrid"],
        output_dir=tmp_path,
        custom_llm_fn=fake_llm,
    )

    summary = payload["summaries"][0]
    assert summary["strategy"] == "hybrid"
    assert summary["passed_cases"] == 2  # Both C01 and C06 pass!
    assert summary["successful_migration_rate_pct"] == 100.0
    assert summary["total_llm_calls"] == 1  # C01 solved deterministically, LLM called ONLY for C06!
    assert summary["llm_calls_avoided_pct"] == 50.0
    assert len(llm_calls) == 1
