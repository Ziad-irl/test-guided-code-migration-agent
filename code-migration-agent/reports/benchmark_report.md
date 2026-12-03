# MLENG Code Migration Benchmark & Ablation Report

- **Generated (UTC):** `2026-12-03T12:18:51.137170+00:00`
- **Benchmark Cases:** `8` (Easy: 2, Medium: 3, Hard: 3)
- **Provider:** `none`

## 1. Strategy Comparison Summary

| Strategy | Model | Pass Rate (Cases) | Test Pass Rate | Easy | Medium | Hard | Median Local (s) | Median LLM (s) | Avg Diff | LLM Calls | Total Cost ($) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `deterministic` | `deterministic-rules` | **62.5%** (5/8) | 72.7% | 2/2 | 3/3 | 0/3 | 1.328 | 0.000 | 11.8 | 0 (100% avoided) | $0.00000 |

## 2. KPI Register Scorecard (vs. Proposal Targets)

| KPI | Target | Measured (Best Strategy) | Status |
| :--- | :---: | :---: | :---: |
| Successful Migration Rate | ≥ 80% | **62.5%** | BELOW TARGET (LLM/Hybrid Recommended) |
| Test Pass Rate (Overall) | ≥ 95% | **72.7%** | BELOW TARGET (LLM/Hybrid Recommended) |
| Median Local Execution Time | ≤ 60s | **1.328s** | MET |
| Unauthorized File Changes | 0 | **0** | MET |
| Source Preservation Rate | 100% | **100.0%** | MET |
| Report Completeness | 100% | **100.0%** | MET |
| Failure Diagnosis Coverage | ≥ 90% | **100.0%** | MET |

## 3. Per-Case Breakdown

| Case ID | Difficulty | Strategy | Model | Result | Tests | Attempts | Diff Size | Local (s) | LLM (s) | Cost ($) |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `C01_basic_serialization` | easy | `deterministic` | `deterministic-rules` | PASS | 1/1 | 2/2 | 10 | 1.297 | 0.000 | $0.00000 |
| `C02_config_orm_mode` | easy | `deterministic` | `deterministic-rules` | PASS | 1/1 | 2/2 | 9 | 1.250 | 0.000 | $0.00000 |
| `C03_field_validators` | medium | `deterministic` | `deterministic-rules` | PASS | 2/2 | 2/2 | 12 | 1.219 | 0.000 | $0.00000 |
| `C04_order_checkout` | medium | `deterministic` | `deterministic-rules` | PASS | 2/2 | 2/2 | 22 | 1.328 | 0.000 | $0.00000 |
| `C05_booking_date_range` | medium | `deterministic` | `deterministic-rules` | PASS | 2/2 | 2/2 | 16 | 1.437 | 0.000 | $0.00000 |
| `C06_root_validator_pre_mode` | hard | `deterministic` | `deterministic-rules` | FAIL | 0/1 | 2/2 | 12 | 1.328 | 0.000 | $0.00000 |
| `C07_field_regex_and_copy` | hard | `deterministic` | `deterministic-rules` | FAIL | 0/1 | 2/2 | 4 | 1.485 | 0.000 | $0.00000 |
| `C08_schema_construct_alias` | hard | `deterministic` | `deterministic-rules` | FAIL | 0/1 | 2/2 | 9 | 1.375 | 0.000 | $0.00000 |
