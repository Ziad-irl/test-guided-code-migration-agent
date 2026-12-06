# Test-Guided Code Migration Agent

**AWS Machine Learning Engineer (DEPI) Graduation Project — Project 11 (`nhahub/NHA-5-140`)**

![Test-Guided Code Migration Agent — Architecture & KPI Infographic](docs/architecture_infographic.jpg)

A controlled Python code migration workflow (Pydantic v1 → v2) that prepares candidate patches in an isolated workspace, enforces immutable protected tests, runs bounded test-guided repair loops, persists encrypted artifacts and audit telemetry to AWS, and requires explicit Human-in-the-Loop (HITL) approval before any changes leave the sandbox.

---

## Architecture

```mermaid
flowchart LR
    Repo["Source Repository (Read-Only)"] --> Reader["RepositoryReader & MigrationPlanner"]
    Reader --> Copy["Isolated Workspace Copy"]
    Copy --> Loop{"Test-Guided Repair Loop (max_attempts)"}
    Loop -->|"Stage 1 / Core"| Det["Deterministic CodeMigrator"]
    Loop -->|"Stage 2 / Optional"| LLM["Amazon Bedrock (Claude 3.5 Sonnet)"]
    Det --> Test["TestRunner (Protected Tests Locked)"]
    LLM --> Test
    Test -->|"Tests Fail & Attempts Left"| Loop
    Test -->|"Pass or Max Retries"| Diff["DiffManager & Source Hash Check"]
    Diff --> AWS["AWS Storage: S3 (AES256) + DynamoDB + CloudWatch"]
    AWS --> HITL["Human Approval Gate (Streamlit / Step Functions)"]
```

### Guardrails & Safety Controls
- **Zero Modification of Original Source:** Work always runs inside an isolated `workspace/` copy, verified before and after via SHA-256 directory hashes (`source_preserved: true`).
- **Protected Test Integrity:** `ConstrainedWorkspaceTools` blocks path traversal and denies read/write access to `tests/`. `RepairEngine` snapshots protected tests before execution and raises `ProtectedFileViolationError` on any tampering.
- **Bounded Retries & Timeouts:** Repair attempts stop cleanly at `max_attempts`, `TestRunner` enforces subprocess timeouts, and `AWSMigrationStore` uses bounded retries with no false-success reporting.
- **Human-in-the-Loop Gate:** No automatic production deployment—reviewers inspect the unified diff, test pass rate, and audit payload before approving or rejecting.

---

## Repository Structure

```text
.
├── docs/
│   ├── architecture_infographic.jpg
│   ├── presentation.html            # Interactive 16-slide browser presentation (keyboard, charts, notes)
│   ├── presentation.pptx            # Downloadable 16-slide PowerPoint deck (Executive Light Cloud)
│   ├── 01_Project_Proposal.pdf
│   ├── 02_Project_Plan.pdf
│   ├── 03_Task_Assignment_and_Roles.pdf
│   ├── 04_Risk_Assessment_and_Mitigation.pdf
│   └── 05_KPI_Register_and_Measurement_Plan.pdf
└── code-migration-agent/
    ├── main.py                      # End-to-end CLI orchestrator
    ├── reviewer_dashboard.py        # Streamlit Human Approval Gate dashboard
    ├── migration_studio.py          # Tkinter desktop studio (offline / Bedrock / Ollama / API)
    ├── buildspec.yml                # AWS CodeBuild isolated verification spec
    ├── pytest.ini                   # Pytest configuration for agent test suite
    ├── requirements.txt             # Python dependencies
    ├── .env.example                 # Template for AWS & runtime environment variables
    ├── config/settings.py           # Centralized env-backed configuration
    ├── agent/
    │   ├── planner.py               # MigrationPlanner (detects Pydantic v1 patterns)
    │   ├── migration_agent.py       # Bedrock Converse integration & EvaluationMetrics
    │   └── tools.py                 # ConstrainedWorkspaceTools allowlist guardrail
    ├── engine/
    │   ├── repository_reader.py     # Safe repo scanner with protected-file classification
    │   ├── code_migrator.py         # Token-safe + structural deterministic migrator
    │   ├── test_runner.py           # Isolated pytest executor with timeout & metrics parsing
    │   ├── repair_engine.py         # Bounded test-guided repair loop + integrity check
    │   └── diff_manager.py          # Unified diff, allowlist check, and SHA-256 hashing
    ├── aws/
    │   ├── aws_storage.py           # Encrypted S3 uploads, DynamoDB state/review sync, CloudWatch logs
    │   └── step_functions_workflow.asl.json
    ├── benchmark/
    │   ├── cases.py                 # 8-case multi-difficulty Pydantic v1 -> v2 benchmark suite
    │   └── evaluate.py              # Ablation evaluator (deterministic / zero-shot / test-guided / hybrid)
    ├── sample_repo/                 # Legacy Pydantic v1 sample project + protected tests
    ├── reports/                     # Generated migration & benchmark JSON/Markdown reports
    └── tests/                       # 23 unit, KPI validation (S1–S6), and benchmark tests
```

---

## Quickstart

### 1. Create a Virtual Environment & Install Dependencies
```powershell
cd code-migration-agent
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run the Full Validation Test Suite (Scenarios S1–S6)
```powershell
pytest -v
```

### 3. Run the CLI Pipeline
```powershell
# Core deterministic rule-based migration (Scenario S1 — $0 LLM cost)
python main.py --mode deterministic

# Offline simulated LLM migration demo
python main.py --mode demo

# Deliberately broken patch (Scenario S2 — rejected, original source untouched)
python main.py --mode fail-demo --max-attempts 2

# Live AWS Bedrock + Hybrid Stage 1 (deterministic) / Stage 2 (Bedrock) + S3 & DynamoDB
python main.py --mode hybrid --live-aws
```

### 4. Run the MLENG Benchmark & Ablation Suite (8 Multi-Difficulty Cases)
```powershell
# Deterministic baseline (zero API credentials needed)
python -m benchmark.evaluate

# Live Amazon Bedrock multi-model ablation (deterministic vs. zero-shot vs. test-guided vs. hybrid)
python -m benchmark.evaluate --provider bedrock --models anthropic.claude-3-5-sonnet-20241022-v2:0 amazon.nova-pro-v1:0

# Local Ollama or OpenAI-compatible API (e.g., Groq / OpenRouter)
python -m benchmark.evaluate --provider ollama --models qwen2.5-coder:7b
python -m benchmark.evaluate --provider openai-compatible --base-url https://api.groq.com/openai/v1 --models llama-3.3-70b-versatile
```
Results are exported to `reports/benchmark_results.json` and `reports/benchmark_report.md`, and rendered interactively in the Streamlit dashboard's **MLENG Benchmark & KPIs** tab.

### 5. Launch the Human Approval Gate Dashboard (Streamlit)
```powershell
# One-click demo launcher (uses AWS CLI login profile -- no static keys)
.\launch_demo.bat
# Or run directly:
streamlit run reviewer_dashboard.py
```

Or launch the standalone Desktop Studio:
```powershell
python migration_studio.py
```

---

## AWS Configuration
Copy `code-migration-agent/.env.example` to `code-migration-agent/.env` (never commit `.env` or AWS credentials):
- `AWS_REGION` — Target region (default `us-east-1`)
- `MIGRATION_S3_BUCKET` — Private S3 bucket for encrypted (`AES256`) patches, reports, and snapshots
- `MIGRATION_DDB_TABLE` — DynamoDB table (`task_id` partition key) for run state and human review decisions
- `MIGRATION_CW_LOG_GROUP` — CloudWatch Logs group for structured run audit events
- `BEDROCK_MODEL_ID` — Amazon Bedrock model ID (default `anthropic.claude-3-5-sonnet-20241022-v2:0`)

Ensure your IAM role/user follows least privilege (`s3:PutObject`, `dynamodb:PutItem`, `dynamodb:UpdateItem`, `logs:PutLogEvents`, and optionally `bedrock:InvokeModel`).

---

## Validation Scenarios Coverage

| Scenario | Description | Covered By |
| :--- | :--- | :--- |
| **S1** | Valid migration passes protected tests & produces diff/report | `tests/test_migration.py::test_s1_valid_deterministic_migration_end_to_end` |
| **S2** | Broken patch fails tests, stops at max retries, source preserved | `tests/test_migration.py::test_s2_broken_patch_rejected_and_source_preserved` |
| **S3** | Unauthorized paths & protected test edits blocked | `tests/test_protected.py`, `tests/test_repair_engine.py` |
| **S4** | Execution stops safely on configured timeout | `tests/test_migration.py::test_s4_test_runner_timeout_stops_safely` |
| **S5** | AWS storage outage uses bounded retries, no false success | `tests/test_migration.py::test_s5_aws_storage_failure_retries_bounded_no_false_success` |
| **S6** | Private `AES256` S3 artifacts & DynamoDB state/review sync | `tests/test_migration.py::test_s6_aws_artifact_persistence_encryption_and_review_sync` |

---

## Team
- **Omar** — Python Developer
- **Eman & Ziad** — AWS Engineers
- **Mohamed** — QA & Testing Engineer
