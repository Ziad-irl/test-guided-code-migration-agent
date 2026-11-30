#(test only)
#for open streamlit and test 
#1- must be download streamlit 
#2- cd code-migration-agent
#3- .\venv\Scripts\Activate.ps1
#4- streamlit run reviewer_dashboard.py

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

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
    selected_mode = st.selectbox("Execution Mode", ["demo", "fail-demo", "bedrock"])
    max_attempts = st.number_input("Max Retry Attempts", min_value=1, max_value=5, value=3)

    if st.button("Execute Agent Run", type="primary", use_container_width=True):
        with st.spinner(f"Running pipeline in '{selected_mode}' mode..."):
            proc = subprocess.run(
                [
                    sys.executable,
                    "main.py",
                    "--mode",
                    selected_mode,
                    "--max-attempts",
                    str(max_attempts),
                ],
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0:
                st.success("Run completed!")
            else:
                st.error("Run encountered an error.")
                st.code(proc.stderr)

if not REPORT_FILE.exists():
    st.info("No migration report found yet. Click 'Execute Agent Run' in the sidebar to start.")
    st.stop()

report = json.loads(REPORT_FILE.read_text(encoding="utf-8"))
metrics = report["metrics"]
patch_text = PATCH_FILE.read_text(encoding="utf-8") if PATCH_FILE.exists() else ""

# Top KPI Cards (Evaluation Metrics required by Catalog)
st.subheader(f"Task ID: `{report.get('task_id', 'local-run')}`")
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Protected Tests", "PASSED" if metrics["protected_tests_passed"] else "FAILED")
col2.metric("Attempts Used", f"{metrics['total_attempts']} / {metrics['max_attempts']}")
col3.metric("Files Changed", metrics["files_changed"])
col4.metric("Change Size (Lines)", f"+{metrics['lines_added']} / -{metrics['lines_removed']}")
col5.metric("Estimated Cost", f"${metrics['estimated_cost_usd']:.5f}")

if metrics["protected_tests_passed"]:
    st.success(f"Status: {metrics['review_status']} — {report['stop_reason']}")
else:
    st.error(f"Status: {metrics['review_status']} — {report['stop_reason']}")

tab_diff, tab_attempts, tab_aws = st.tabs(
    ["1. Code Diff (Patch)", "2. Attempt History", "3. AWS S3 & DynamoDB Payload"]
)

with tab_diff:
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

with tab_aws:
    if AWS_LOG_FILE.exists():
        st.json(json.loads(AWS_LOG_FILE.read_text(encoding="utf-8")))
    else:
        st.info("No AWS sync log available for this run.")

# Human Approval Gate Section
st.divider()
st.subheader("Human Approval Gate (Step Functions Review)")
reviewer_name = st.text_input("Reviewer Name", value="Lead Reviewer")
review_notes = st.text_area(
    "Evidence & Review Notes",
    placeholder="Verify that protected tests were untouched and diff size is minimal...",
)

btn_col1, btn_col2 = st.columns(2)
if btn_col1.button("Approve Patch (Ready for Staging PR)", type="primary", use_container_width=True):
    report["metrics"]["review_status"] = "APPROVED_BY_HUMAN"
    report["human_review"] = {
        "decision": "APPROVED",
        "reviewer": reviewer_name,
        "notes": review_notes,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    st.success("Patch APPROVED. Decision recorded (held before production deployment).")

if btn_col2.button("Reject Patch", use_container_width=True):
    report["metrics"]["review_status"] = "REJECTED_BY_HUMAN"
    report["human_review"] = {
        "decision": "REJECTED",
        "reviewer": reviewer_name,
        "notes": review_notes,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    st.warning("Patch REJECTED. Workspace changes discarded from release.")