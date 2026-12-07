# Run locally with:
#   cd code-migration-agent
#   .\venv\Scripts\Activate.ps1
#   streamlit run reviewer_dashboard.py
#
# Or from repository root / Streamlit Community Cloud:
#   streamlit run streamlit_app.py

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))


def _hydrate_env_from_secrets() -> None:
    """Bridge Streamlit Community Cloud secrets to environment variables safely."""
    allowed_keys = (
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_REGION",
        "AWS_DEFAULT_REGION",
        "AWS_PROFILE",
        "MIGRATION_S3_BUCKET",
        "MIGRATION_DDB_TABLE",
        "MIGRATION_CW_LOG_GROUP",
        "BEDROCK_MODEL_ID",
    )
    try:
        secrets_obj = st.secrets
        for key in allowed_keys:
            if key in secrets_obj and not os.environ.get(key):
                val = str(secrets_obj[key]).strip()
                if val:
                    os.environ[key] = val
    except Exception:
        # Running locally without .streamlit/secrets.toml is expected.
        pass


_hydrate_env_from_secrets()

from aws.aws_storage import AWSMigrationStore, AWSStorageError  # noqa: E402
from config.settings import Settings  # noqa: E402

settings = Settings()

REPORTS_DIR = APP_DIR / "reports"
REPORT_FILE = REPORTS_DIR / "migration_report.json"
PATCH_FILE = REPORTS_DIR / "migration.patch"
AWS_LOG_FILE = REPORTS_DIR / "aws_sync_log.json"
BENCHMARK_FILE = REPORTS_DIR / "benchmark_results.json"

DOCS_DIR = REPO_ROOT / "docs"
PRESENTATION_HTML = DOCS_DIR / "presentation.html"
PRESENTATION_PPTX = DOCS_DIR / "presentation.pptx"
INFOGRAPHIC_JPG = DOCS_DIR / "architecture_infographic.jpg"


@st.cache_data(show_spinner=False)
def _load_inline_presentation_html(html_path_str: str, mtime_ns: int) -> str:
    """Return presentation.html with local SVG/JPEG assets inlined for st.iframe."""
    _ = mtime_ns
    html_path = Path(html_path_str)
    html = html_path.read_text(encoding="utf-8")
    base_dir = html_path.parent

    def _inline_asset(match: re.Match[str]) -> str:
        attr = match.group(1)
        rel = match.group(2)
        if rel.startswith(("http://", "https://", "data:", "#")):
            return match.group(0)
        asset = (base_dir / rel).resolve()
        if not asset.exists() or not asset.is_file():
            return match.group(0)
        ext = asset.suffix.lower()
        mime_map = {
            ".svg": "image/svg+xml",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
        }
        mime = mime_map.get(ext)
        if not mime:
            return match.group(0)
        encoded = base64.b64encode(asset.read_bytes()).decode("ascii")
        return f'{attr}="data:{mime};base64,{encoded}"'

    return re.sub(r'(src)="([^"]+)"', _inline_asset, html)


st.set_page_config(page_title="Code Migration Approval Gate", layout="wide")
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500;600&family=Instrument+Serif:ital@0;1&display=swap');
      .stApp { background-color: #F5F2EB; color: #141413; font-family: 'DM Sans', sans-serif; }
      section[data-testid="stSidebar"] { background-color: #ECE8DD; border-right: 1px solid #D8D2C5; }
      div[data-testid="stMetric"] {
        background-color: #FAF8F3;
        border: 1px solid #D8D2C5;
        border-top: 2px solid #141413;
        border-radius: 4px;
        padding: 12px 14px;
      }
      div[data-testid="stMetricValue"] { font-family: 'IBM Plex Mono', monospace; color: #141413; }
      .hero-banner {
        background: #141413;
        color: #F5F2EB;
        padding: 20px 26px;
        border-radius: 4px;
        border-left: 5px solid #D94F2A;
        margin-bottom: 16px;
      }
      .hero-banner .kicker {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #D94F2A;
        margin-bottom: 4px;
      }
      .hero-banner h1 {
        margin: 0;
        font-family: 'Instrument Serif', Georgia, serif;
        font-weight: 400;
        font-size: 2.15rem;
        line-height: 1.1;
        color: #F5F2EB;
      }
      .hero-banner p { margin: 6px 0 0 0; color: #BDB6A8; font-size: 0.88rem; }
    </style>
    <div class="hero-banner">
      <div class="kicker">DEPI AWS MLENG CAPSTONE &bull; PROJECT 11 (NHA-5-140)</div>
      <h1>Test-Guided Code Migration Agent &mdash; <em>Human Approval Gate</em></h1>
      <p>Protected Test Guardrail &bull; Live AWS S3 / DynamoDB / CloudWatch / Amazon Bedrock (eu-north-1)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar: Run Demo Scenarios live during presentation
with st.sidebar:
    st.header("Run Migration Pipeline")
    selected_mode = st.selectbox(
        "Execution mode",
        ["deterministic", "hybrid", "bedrock", "demo", "fail-demo"],
        help="deterministic = core rule engine ($0); hybrid = deterministic + Bedrock fallback; bedrock = pure Bedrock; fail-demo = broken patch (S2)",
    )
    selected_model = st.selectbox(
        "Amazon Bedrock model (eu-north-1)",
        [
            "qwen.qwen3-coder-30b-a3b-v1:0",
            "eu.amazon.nova-pro-v1:0",
            "eu.amazon.nova-lite-v1:0",
        ],
        help="Used when execution mode is hybrid or bedrock.",
    )
    max_attempts = st.number_input("Max retry attempts", min_value=1, max_value=5, value=3)
    live_aws = st.checkbox(
        "Live AWS sync (S3 & DynamoDB)",
        value=False,
        help="Upload encrypted artifacts to S3 and record state in DynamoDB using configured AWS credentials or Streamlit Secrets.",
    )
    s3_bucket = st.text_input("S3 bucket", value=settings.s3_bucket)
    ddb_table = st.text_input("DynamoDB table", value=settings.dynamodb_table)
    aws_region = st.text_input("AWS region", value=settings.aws_region)
    aws_profile = st.text_input("AWS profile (local only)", value=settings.aws_profile or "")

    if st.button("Execute agent run", type="primary", width="stretch"):
        cmd = [
            sys.executable,
            str(APP_DIR / "main.py"),
            "--mode",
            selected_mode,
            "--model-id",
            selected_model,
            "--max-attempts",
            str(max_attempts),
            "--s3-bucket",
            s3_bucket,
            "--ddb-table",
            ddb_table,
            "--region",
            aws_region,
        ]
        if aws_profile.strip():
            cmd.extend(["--profile", aws_profile.strip()])
        if live_aws:
            cmd.append("--live-aws")

        with st.spinner(f"Running pipeline in '{selected_mode}' mode..."):
            proc = subprocess.run(
                cmd,
                cwd=str(APP_DIR),
                env=os.environ.copy(),
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0:
                st.success("Run completed.")
            else:
                st.error("Run encountered an error.")
                st.code(proc.stderr or proc.stdout)

if not REPORT_FILE.exists():
    st.info("No migration report found yet. Click 'Execute agent run' in the sidebar to start.")
    st.stop()

report = json.loads(REPORT_FILE.read_text(encoding="utf-8"))
metrics = report["metrics"]
patch_text = PATCH_FILE.read_text(encoding="utf-8") if PATCH_FILE.exists() else ""

# Top KPI Cards (Aligned with KPI Register)
task_id = report.get("task_id", "local-run")
mode_label = report.get("execution_mode", "unknown")
st.subheader(f"Task ID: `{task_id}`  |  Mode: `{mode_label}`")

col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric(
    "Protected tests",
    f"{metrics.get('tests_passed', 0)} / {metrics.get('tests_total', 0)}",
    "PASSED" if metrics["protected_tests_passed"] else "FAILED",
)
col2.metric("Pass rate", f"{metrics.get('test_pass_rate', 0.0):.1f}%")
col3.metric("Attempts used", f"{metrics['total_attempts']} / {metrics['max_attempts']}")
col4.metric("Files changed", metrics["files_changed"])
col5.metric("Change size", f"+{metrics['lines_added']} / -{metrics['lines_removed']}")
col6.metric("Estimated cost", f"${metrics['estimated_cost_usd']:.5f}")

source_ok = report.get("source_preserved", True)
unauth_cnt = metrics.get("unauthorized_changes", 0)
sync_status = report.get("aws_sync_status", "DRY_RUN")

if metrics["protected_tests_passed"] and source_ok and unauth_cnt == 0:
    st.success(
        f"Status: {metrics['review_status']} | Source Preserved: 100% | "
        f"Unauthorized Changes: 0 | AWS Sync: {sync_status} -- {report['stop_reason']}"
    )
else:
    st.error(
        f"Status: {metrics['review_status']} | Source Preserved: {source_ok} | "
        f"Unauthorized Changes: {unauth_cnt} | AWS Sync: {sync_status} -- {report['stop_reason']}"
    )

tab_diff, tab_attempts, tab_plan, tab_aws, tab_bench, tab_slides = st.tabs(
    [
        "1. Code diff (patch)",
        "2. Attempt history",
        "3. Migration plan",
        "4. AWS S3 & DynamoDB",
        "5. MLENG benchmark & KPIs",
        "6. Presentation & downloads",
    ]
)

with tab_diff:
    if metrics.get("changed_files"):
        st.caption("Changed files: " + ", ".join(f"`{f}`" for f in metrics["changed_files"]))
    if patch_text.strip():
        st.code(patch_text, language="diff")
    else:
        st.warning("No valid patch generated (all repair attempts failed or no changes made).")

with tab_attempts:
    for att in report["attempts"]:
        badge = "PASSED" if att["passed"] else "FAILED"
        with st.expander(
            f"Attempt #{att['attempt_number']} -- {badge} ({att['duration']}s)",
            expanded=True,
        ):
            st.write(f"**Action / Summary:** {att['patch_summary']}")
            if att["error_message"]:
                st.error(f"Error: {att['error_message']}")

with tab_plan:
    plan_data = report.get("migration_plan")
    if plan_data:
        st.json(plan_data)
    else:
        st.info("No migration plan recorded for this run.")

with tab_aws:
    if AWS_LOG_FILE.exists():
        st.json(json.loads(AWS_LOG_FILE.read_text(encoding="utf-8")))
    else:
        st.info("No AWS sync log available for this run.")

with tab_bench:
    st.markdown("### MLENG Multi-Case Benchmark & Ablation Study (8 Pydantic v1 -> v2 Cases)")
    if st.button("Run deterministic benchmark (8 cases)", width="content"):
        with st.spinner("Running 8-case benchmark suite..."):
            bench_proc = subprocess.run(
                [sys.executable, "-m", "benchmark.evaluate"],
                cwd=str(APP_DIR),
                env=os.environ.copy(),
                capture_output=True,
                text=True,
            )
            if bench_proc.returncode == 0:
                st.success("Benchmark completed.")
            else:
                st.error("Benchmark failed.")
                st.code(bench_proc.stderr or bench_proc.stdout)

    if BENCHMARK_FILE.exists():
        bench = json.loads(BENCHMARK_FILE.read_text(encoding="utf-8"))
        summaries = bench.get("summaries", [])
        results = bench.get("results", [])

        if summaries:
            sum_df = pd.DataFrame(
                [
                    {
                        "Strategy": f"{s['strategy']} ({s['model_id']})",
                        "Migration Pass Rate (%)": s["successful_migration_rate_pct"],
                        "Test Pass Rate (%)": s["overall_test_pass_rate_pct"],
                        "Median Local (s)": s["median_local_runtime_sec"],
                        "Median LLM (s)": s["median_llm_latency_sec"],
                        "Avg Diff Size": s["avg_diff_size"],
                        "LLM Calls": s["total_llm_calls"],
                        "LLM Calls Avoided (%)": s["llm_calls_avoided_pct"],
                        "Total Cost ($)": s["total_cost_usd"],
                    }
                    for s in summaries
                ]
            )
            st.dataframe(sum_df, width="stretch", hide_index=True)

            chart_col1, chart_col2 = st.columns(2)
            with chart_col1:
                st.caption("Successful migration rate (%) by strategy")
                st.bar_chart(sum_df.set_index("Strategy")[["Migration Pass Rate (%)", "Test Pass Rate (%)"]])
            with chart_col2:
                best_s = summaries[-1]
                diff_rows = [
                    {
                        "Difficulty": tier.capitalize(),
                        "Pass Rate (%)": info["pass_rate_pct"],
                    }
                    for tier, info in best_s.get("by_difficulty", {}).items()
                ]
                if diff_rows:
                    st.caption(f"Pass rate (%) by difficulty -- `{best_s['strategy']}`")
                    st.bar_chart(pd.DataFrame(diff_rows).set_index("Difficulty"))

        if results:
            st.markdown("#### Per-Case Evaluation Breakdown")
            res_df = pd.DataFrame(
                [
                    {
                        "Case ID": r["case_id"],
                        "Difficulty": r["difficulty"],
                        "Strategy": r["strategy"],
                        "Model": r["model_id"],
                        "Passed": "PASS" if r["passed"] else "FAIL",
                        "Tests": f"{r['tests_passed']}/{r['tests_total']}",
                        "Attempts": f"{r['attempts_used']}/{r['max_attempts']}",
                        "Diff Lines": r["total_change_size"],
                        "Local (s)": r["local_runtime_sec"],
                        "LLM (s)": r["llm_latency_sec"],
                        "Source Preserved": r["source_preserved"],
                        "Cost ($)": r["estimated_cost_usd"],
                    }
                    for r in results
                ]
            )
            st.dataframe(res_df, width="stretch", hide_index=True)
    else:
        st.info(
            "No benchmark results found yet. Click 'Run deterministic benchmark (8 cases)' above "
            "or run `python -m benchmark.evaluate --provider bedrock` from the terminal."
        )

with tab_slides:
    st.markdown("### 16-Slide Capstone Presentation & Architecture Poster")
    dl_col1, dl_col2, dl_col3 = st.columns(3)
    if PRESENTATION_PPTX.exists():
        dl_col1.download_button(
            "Download PowerPoint (.pptx)",
            data=PRESENTATION_PPTX.read_bytes(),
            file_name="Test_Guided_Code_Migration_Agent_Presentation.pptx",
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            width="stretch",
        )
    if PRESENTATION_HTML.exists():
        inline_html = _load_inline_presentation_html(
            str(PRESENTATION_HTML),
            PRESENTATION_HTML.stat().st_mtime_ns,
        )
        dl_col2.download_button(
            "Download standalone HTML deck",
            data=inline_html.encode("utf-8"),
            file_name="Test_Guided_Code_Migration_Agent_Presentation.html",
            mime="text/html",
            width="stretch",
        )
    if INFOGRAPHIC_JPG.exists():
        dl_col3.download_button(
            "Download architecture infographic (.jpg)",
            data=INFOGRAPHIC_JPG.read_bytes(),
            file_name="architecture_infographic.jpg",
            mime="image/jpeg",
            width="stretch",
        )

    if PRESENTATION_HTML.exists():
        st.caption("Use the Next/Prev buttons inside the deck (or click inside the slide frame and press Left/Right arrows, S for Speaker Notes, G for Slide Index).")
        st.iframe(
            inline_html,
            height=760,
            alt="Interactive 16-slide Swiss Editorial presentation for the Test-Guided Code Migration Agent",
        )
    else:
        st.info("Presentation file docs/presentation.html not found.")

# Human Approval Gate Section
st.divider()
st.subheader("Human Approval Gate (Step Functions / DynamoDB Review)")
reviewer_name = st.text_input("Reviewer name", value="Lead Reviewer")
review_notes = st.text_area(
    "Evidence & review notes",
    placeholder="Verify that protected tests were untouched, original source is preserved, and diff size is minimal...",
)


def _record_decision(decision: str) -> None:
    review_status = "APPROVED_BY_HUMAN" if decision == "APPROVED" else "REJECTED_BY_HUMAN"
    review_record = {
        "decision": decision,
        "reviewer": reviewer_name,
        "notes": review_notes,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    report["metrics"]["review_status"] = review_status
    report["human_review"] = review_record
    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if live_aws:
        try:
            store = AWSMigrationStore(
                s3_bucket=s3_bucket,
                dynamodb_table=ddb_table,
                region_name=aws_region,
                profile_name=aws_profile.strip() or None,
                dry_run=False,
            )
            store.update_review_decision(
                task_id=task_id,
                decision=decision,
                reviewer=reviewer_name,
                notes=review_notes,
            )
            st.info(f"Decision synced to DynamoDB table `{ddb_table}`.")
        except AWSStorageError as exc:
            st.error(f"Saved locally, but DynamoDB update failed: {exc}")


btn_col1, btn_col2 = st.columns(2)
if btn_col1.button(
    "Approve patch (ready for staging PR)",
    type="primary",
    width="stretch",
    disabled=not metrics["protected_tests_passed"],
):
    _record_decision("APPROVED")
    st.success("Patch APPROVED. Decision recorded (held before production deployment).")

if btn_col2.button("Reject patch", width="stretch"):
    _record_decision("REJECTED")
    st.warning("Patch REJECTED. Workspace changes discarded from release.")
