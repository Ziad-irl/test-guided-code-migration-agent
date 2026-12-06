# One-click PowerShell demo launcher (uses AWS CLI login profile -- no static keys)
Set-Location $PSScriptRoot
if (-not $env:AWS_REGION) { $env:AWS_REGION = "eu-north-1" }
if (-not $env:AWS_PROFILE) { $env:AWS_PROFILE = "Ziad-dev" }

Write-Host "Starting Code Migration Approval Gate (Region: $env:AWS_REGION, Profile: $env:AWS_PROFILE)..." -ForegroundColor Cyan
& "$PSScriptRoot\venv\Scripts\python.exe" -m streamlit run reviewer_dashboard.py --server.port 8501
