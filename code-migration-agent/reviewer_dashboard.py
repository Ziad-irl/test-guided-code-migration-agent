# Run with:
#   cd code-migration-agent
#   .\venv\Scripts\Activate.ps1
#   streamlit run reviewer_dashboard.py

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from aws.aws_storage import AWSMigrationStore, AWSStorageError
from config.settings import settings

REPORTS_DIR = Path("reports")
REPORT_FILE = REPORTS_DIR / "migration_report.json"
PATCH_FILE = REPORTS_DIR / "migration.patch"
AWS_LOG_FILE = REPORTS_DIR / "aws_sync_log.json"

st.set_page_config(page_title="Code Migration Approval Gate", layout="wide")
st.title("Test-Guided Code Migration Agent — Reviewer Gate")
st.caption("Human-in-the-loop verification dashboard (No automatic production deployment)")

# Sidebar: Run Demo Scenarios live during presentation
with st.sidebar:
    st.header("Run Migration Pipeline")
    selected_mode = st.selectbox(
        "Execution Mode",
        ["deterministic", "demo", "fail-demo", "hybrid", "bedrock"],
        help="deterministic = core rule engine; demo = simulated LLM; fail-demo = broken patch (S2); hybrid/bedrock = live AWS Bedrock",
    )
    max_attempts = st.number_input("Max Retry Attempts", min_value=1, max_value=5, value=3)
    live_aws = st.checkbox(
        "Live AWS Sync (S3 & DynamoDB)",
        value=False,
        help="Upload encrypted artifacts to S3 and record state in DynamoDB using configured AWS credentials.",
    )
    s3_bucket = st.text_input("S3 Bucket", value=settings.s3_bucket)
    ddb_table = st.text_input("DynamoDB Table", value=settings.dynamodb_table)

    if st.button("Execute Agent Run", type="primary", use_container_width=True):
        cmd = [
            sys.executable,
            "main.py",
            "--mode",
            selected_mode,
            "--max-attempts",
            str(max_attempts),
            "--s3-bucket",
            s3_bucket,
            "--ddb-table",
            ddb_table,
        ]
        if live_aws:
            cmd.append("--live-aws")

        with st.spinner(f"Running pipeline in '{selected_mode}' mode..."):
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode == 0:
                st.success("Run completed!")
            else:
                st.error("Run encountered an error.")
                st.code(proc.stderr or proc.stdout)

if not REPORT_FILE.exists():
    st.info("No migration report found yet. Click 'Execute Agent Run' in the sidebar to start.")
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
    "Protected Tests",
    f"{metrics.get('tests_passed', 0)} / {metrics.get('tests_total', 0)}",
    "PASSED" if metrics["protected_tests_passed"] else "FAILED",
)
col2.metric("Pass Rate", f"{metrics.get('test_pass_rate', 0.0):.1f}%")
col3.metric("Attempts Used", f"{metrics['total_attempts']} / {metrics['max_attempts']}")
col4.metric("Files Changed", metrics["files_changed"])
col5.metric("Change Size", f"+{metrics['lines_added']} / -{metrics['lines_removed']}")
col6.metric("Estimated Cost", f"${metrics['estimated_cost_usd']:.5f}")

source_ok = report.get("source_preserved", True)
unauth_cnt = metrics.get("unauthorized_changes", 0)
sync_status = report.get("aws_sync_status", "DRY_RUN")

if metrics["protected_tests_passed"] and source_ok and unauth_cnt == 0:
    st.success(
        f"Status: {metrics['review_status']} | Source Preserved: 100% | "
        f"Unauthorized Changes: 0 | AWS Sync: {sync_status} — {report['stop_reason']}"
    )
else:
    st.error(
        f"Status: {metrics['review_status']} | Source Preserved: {source_ok} | "
        f"Unauthorized Changes: {unauth_cnt} | AWS Sync: {sync_status} — {report['stop_reason']}"
    )

tab_diff, tab_attempts, tab_plan, tab_aws = st.tabs(
    [
        "1. Code Diff (Patch)",
        "2. Attempt History",
        "3. Migration Plan",
        "4. AWS S3 & DynamoDB Payload",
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
            f"Attempt #{att['attempt_number']} — {badge} ({att['duration']}s)",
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

# Human Approval Gate Section
st.divider()
st.subheader("Human Approval Gate (Step Functions / DynamoDB Review)")
reviewer_name = st.text_input("Reviewer Name", value="Lead Reviewer")
review_notes = st.text_area(
    "Evidence & Review Notes",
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
                region_name=settings.aws_region,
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
    "Approve Patch (Ready for Staging PR)",
    type="primary",
    use_container_width=True,
    disabled=not metrics["protected_tests_passed"],
):
    _record_decision("APPROVED")
    st.success("Patch APPROVED. Decision recorded (held before production deployment).")

if btn_col2.button("Reject Patch", use_container_width=True):
    _record_decision("REJECTED")
    st.warning("Patch REJECTED. Workspace changes discarded from release.")
