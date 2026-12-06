@echo off
REM One-click live demo launcher for Test-Guided Code Migration Agent (Streamlit)
REM Uses default AWS credential chain / aws login profile (no static keys)
cd /d "%~dp0"
if not defined AWS_REGION set "AWS_REGION=eu-north-1"
if not defined AWS_PROFILE set "AWS_PROFILE=Ziad-dev"

echo Starting Code Migration Approval Gate (Region: %AWS_REGION%, Profile: %AWS_PROFILE%)...
"%~dp0venv\Scripts\python.exe" -m streamlit run reviewer_dashboard.py --server.port 8501
pause
