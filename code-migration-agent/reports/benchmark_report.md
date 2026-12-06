# MLENG Code Migration Benchmark & Ablation Report

- **Generated (UTC):** `2026-12-06T20:56:12.342055+00:00`
- **Benchmark Cases:** `8` (Easy: 2, Medium: 3, Hard: 3)
- **Provider:** `bedrock`

## 1. Strategy Comparison Summary

| Strategy | Model | Pass Rate (Cases) | Test Pass Rate | Easy | Medium | Hard | Median Local (s) | Median LLM (s) | Avg Diff | LLM Calls | Total Cost ($) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `deterministic` | `deterministic-rules` | **62.5%** (5/8) | 72.7% | 2/2 | 3/3 | 0/3 | 1.328 | 0.000 | 11.8 | 0 (100% avoided) | $0.00000 |
| `zero_shot` | `eu.amazon.nova-lite-v1:0` | **62.5%** (5/8) | 70.0% | 2/2 | 1/3 | 2/3 | 1.476 | 1.078 | 14.0 | 8 (0% avoided) | $0.00099 |
| `test_guided` | `eu.amazon.nova-lite-v1:0` | **75.0%** (6/8) | 80.0% | 2/2 | 1/3 | 3/3 | 1.367 | 1.149 | 17.5 | 13 (0% avoided) | $0.00182 |
| `hybrid` | `eu.amazon.nova-lite-v1:0` | **87.5%** (7/8) | 91.7% | 2/2 | 3/3 | 2/3 | 1.344 | 0.000 | 14.6 | 4 (62% avoided) | $0.00045 |
| `zero_shot` | `eu.amazon.nova-pro-v1:0` | **100.0%** (8/8) | 100.0% | 2/2 | 3/3 | 3/3 | 1.328 | 1.211 | 13.6 | 8 (0% avoided) | $0.01328 |
| `test_guided` | `eu.amazon.nova-pro-v1:0` | **100.0%** (8/8) | 100.0% | 2/2 | 3/3 | 3/3 | 1.304 | 1.422 | 13.4 | 8 (0% avoided) | $0.01328 |
| `hybrid` | `eu.amazon.nova-pro-v1:0` | **87.5%** (7/8) | 91.7% | 2/2 | 3/3 | 2/3 | 1.328 | 0.000 | 13.9 | 4 (62% avoided) | $0.00597 |
| `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | **87.5%** (7/8) | 91.7% | 2/2 | 3/3 | 2/3 | 1.321 | 0.664 | 13.5 | 8 (0% avoided) | $0.00319 |
| `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | **100.0%** (8/8) | 100.0% | 2/2 | 3/3 | 3/3 | 1.329 | 0.656 | 13.0 | 9 (0% avoided) | $0.00360 |
| `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | **100.0%** (8/8) | 100.0% | 2/2 | 3/3 | 3/3 | 1.344 | 0.000 | 14.2 | 4 (62% avoided) | $0.00162 |

## 2. KPI Register Scorecard (vs. Proposal Targets)

| KPI | Target | Measured (Best Strategy) | Status |
| :--- | :---: | :---: | :---: |
| Successful Migration Rate | ≥ 80% | **100.0%** | MET |
| Test Pass Rate (Overall) | ≥ 95% | **100.0%** | MET |
| Median Local Execution Time | ≤ 60s | **1.344s** | MET |
| Unauthorized File Changes | 0 | **0** | MET |
| Source Preservation Rate | 100% | **100.0%** | MET |
| Report Completeness | 100% | **100.0%** | MET |
| Failure Diagnosis Coverage | ≥ 90% | **100.0%** | MET |

## 3. Per-Case Breakdown

| Case ID | Difficulty | Strategy | Model | Result | Tests | Attempts | Diff Size | Local (s) | LLM (s) | Cost ($) |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `C01_basic_serialization` | easy | `deterministic` | `deterministic-rules` | PASS | 1/1 | 2/2 | 10 | 1.437 | 0.000 | $0.00000 |
| `C02_config_orm_mode` | easy | `deterministic` | `deterministic-rules` | PASS | 1/1 | 2/2 | 9 | 1.297 | 0.000 | $0.00000 |
| `C03_field_validators` | medium | `deterministic` | `deterministic-rules` | PASS | 2/2 | 2/2 | 12 | 1.219 | 0.000 | $0.00000 |
| `C04_order_checkout` | medium | `deterministic` | `deterministic-rules` | PASS | 2/2 | 2/2 | 22 | 1.312 | 0.000 | $0.00000 |
| `C05_booking_date_range` | medium | `deterministic` | `deterministic-rules` | PASS | 2/2 | 2/2 | 16 | 1.281 | 0.000 | $0.00000 |
| `C06_root_validator_pre_mode` | hard | `deterministic` | `deterministic-rules` | FAIL | 0/1 | 2/2 | 12 | 1.344 | 0.000 | $0.00000 |
| `C07_field_regex_and_copy` | hard | `deterministic` | `deterministic-rules` | FAIL | 0/1 | 2/2 | 4 | 1.500 | 0.000 | $0.00000 |
| `C08_schema_construct_alias` | hard | `deterministic` | `deterministic-rules` | FAIL | 0/1 | 2/2 | 9 | 1.375 | 0.000 | $0.00000 |
| `C01_basic_serialization` | easy | `zero_shot` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/2 | 10 | 1.500 | 3.000 | $0.00011 |
| `C02_config_orm_mode` | easy | `zero_shot` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/2 | 8 | 1.296 | 0.641 | $0.00010 |
| `C03_field_validators` | medium | `zero_shot` | `eu.amazon.nova-lite-v1:0` | PASS | 2/2 | 2/2 | 12 | 1.297 | 0.984 | $0.00013 |
| `C04_order_checkout` | medium | `zero_shot` | `eu.amazon.nova-lite-v1:0` | FAIL | 0/1 | 2/2 | 18 | 1.595 | 1.140 | $0.00017 |
| `C05_booking_date_range` | medium | `zero_shot` | `eu.amazon.nova-lite-v1:0` | FAIL | 1/2 | 2/2 | 15 | 1.922 | 1.703 | $0.00012 |
| `C06_root_validator_pre_mode` | hard | `zero_shot` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/2 | 8 | 2.312 | 1.609 | $0.00013 |
| `C07_field_regex_and_copy` | hard | `zero_shot` | `eu.amazon.nova-lite-v1:0` | FAIL | 0/1 | 2/2 | 25 | 1.452 | 1.016 | $0.00011 |
| `C08_schema_construct_alias` | hard | `zero_shot` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/2 | 16 | 1.328 | 0.985 | $0.00012 |
| `C01_basic_serialization` | easy | `test_guided` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/4 | 10 | 1.359 | 0.844 | $0.00011 |
| `C02_config_orm_mode` | easy | `test_guided` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/4 | 8 | 1.234 | 0.641 | $0.00010 |
| `C03_field_validators` | medium | `test_guided` | `eu.amazon.nova-lite-v1:0` | FAIL | 0/1 | 4/4 | 25 | 2.889 | 3.157 | $0.00042 |
| `C04_order_checkout` | medium | `test_guided` | `eu.amazon.nova-lite-v1:0` | FAIL | 0/1 | 4/4 | 26 | 2.938 | 4.187 | $0.00055 |
| `C05_booking_date_range` | medium | `test_guided` | `eu.amazon.nova-lite-v1:0` | PASS | 2/2 | 3/4 | 17 | 2.030 | 1.673 | $0.00026 |
| `C06_root_validator_pre_mode` | hard | `test_guided` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/4 | 9 | 1.313 | 0.812 | $0.00013 |
| `C07_field_regex_and_copy` | hard | `test_guided` | `eu.amazon.nova-lite-v1:0` | PASS | 2/2 | 2/4 | 29 | 1.375 | 1.453 | $0.00013 |
| `C08_schema_construct_alias` | hard | `test_guided` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/4 | 16 | 1.314 | 0.765 | $0.00012 |
| `C01_basic_serialization` | easy | `hybrid` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/4 | 10 | 1.266 | 0.000 | $0.00000 |
| `C02_config_orm_mode` | easy | `hybrid` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 2/4 | 9 | 1.313 | 0.000 | $0.00000 |
| `C03_field_validators` | medium | `hybrid` | `eu.amazon.nova-lite-v1:0` | PASS | 2/2 | 2/4 | 12 | 1.281 | 0.000 | $0.00000 |
| `C04_order_checkout` | medium | `hybrid` | `eu.amazon.nova-lite-v1:0` | PASS | 2/2 | 2/4 | 22 | 1.297 | 0.000 | $0.00000 |
| `C05_booking_date_range` | medium | `hybrid` | `eu.amazon.nova-lite-v1:0` | PASS | 2/2 | 2/4 | 16 | 1.375 | 0.000 | $0.00000 |
| `C06_root_validator_pre_mode` | hard | `hybrid` | `eu.amazon.nova-lite-v1:0` | FAIL | 0/1 | 4/4 | 17 | 2.593 | 1.782 | $0.00023 |
| `C07_field_regex_and_copy` | hard | `hybrid` | `eu.amazon.nova-lite-v1:0` | PASS | 2/2 | 3/4 | 15 | 2.047 | 0.750 | $0.00010 |
| `C08_schema_construct_alias` | hard | `hybrid` | `eu.amazon.nova-lite-v1:0` | PASS | 1/1 | 3/4 | 16 | 1.829 | 0.796 | $0.00012 |
| `C01_basic_serialization` | easy | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/2 | 10 | 1.281 | 1.047 | $0.00150 |
| `C02_config_orm_mode` | easy | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/2 | 11 | 1.343 | 0.985 | $0.00126 |
| `C03_field_validators` | medium | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/2 | 12 | 1.375 | 1.234 | $0.00173 |
| `C04_order_checkout` | medium | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/2 | 25 | 1.359 | 2.313 | $0.00262 |
| `C05_booking_date_range` | medium | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/2 | 16 | 1.313 | 1.344 | $0.00158 |
| `C06_root_validator_pre_mode` | hard | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/2 | 9 | 1.297 | 1.234 | $0.00169 |
| `C07_field_regex_and_copy` | hard | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/2 | 10 | 1.344 | 1.047 | $0.00126 |
| `C08_schema_construct_alias` | hard | `zero_shot` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/2 | 16 | 1.234 | 1.188 | $0.00164 |
| `C01_basic_serialization` | easy | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/4 | 10 | 1.343 | 1.063 | $0.00151 |
| `C02_config_orm_mode` | easy | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/4 | 9 | 1.266 | 0.781 | $0.00126 |
| `C03_field_validators` | medium | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/4 | 12 | 1.266 | 1.687 | $0.00173 |
| `C04_order_checkout` | medium | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/4 | 25 | 1.359 | 2.188 | $0.00262 |
| `C05_booking_date_range` | medium | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/4 | 16 | 1.297 | 1.485 | $0.00158 |
| `C06_root_validator_pre_mode` | hard | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/4 | 9 | 1.313 | 1.484 | $0.00169 |
| `C07_field_regex_and_copy` | hard | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/4 | 10 | 1.312 | 1.250 | $0.00126 |
| `C08_schema_construct_alias` | hard | `test_guided` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/4 | 16 | 1.296 | 1.360 | $0.00164 |
| `C01_basic_serialization` | easy | `hybrid` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/4 | 10 | 1.250 | 0.000 | $0.00000 |
| `C02_config_orm_mode` | easy | `hybrid` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 2/4 | 9 | 1.266 | 0.000 | $0.00000 |
| `C03_field_validators` | medium | `hybrid` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/4 | 12 | 1.297 | 0.000 | $0.00000 |
| `C04_order_checkout` | medium | `hybrid` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/4 | 22 | 1.312 | 0.000 | $0.00000 |
| `C05_booking_date_range` | medium | `hybrid` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 2/4 | 16 | 1.344 | 0.000 | $0.00000 |
| `C06_root_validator_pre_mode` | hard | `hybrid` | `eu.amazon.nova-pro-v1:0` | FAIL | 0/1 | 4/4 | 16 | 2.673 | 3.312 | $0.00316 |
| `C07_field_regex_and_copy` | hard | `hybrid` | `eu.amazon.nova-pro-v1:0` | PASS | 2/2 | 3/4 | 10 | 2.078 | 0.875 | $0.00126 |
| `C08_schema_construct_alias` | hard | `hybrid` | `eu.amazon.nova-pro-v1:0` | PASS | 1/1 | 3/4 | 16 | 1.859 | 1.313 | $0.00156 |
| `C01_basic_serialization` | easy | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/2 | 10 | 1.313 | 0.531 | $0.00034 |
| `C02_config_orm_mode` | easy | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/2 | 9 | 1.406 | 0.703 | $0.00037 |
| `C03_field_validators` | medium | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/2 | 12 | 1.281 | 0.609 | $0.00039 |
| `C04_order_checkout` | medium | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/2 | 19 | 1.360 | 0.750 | $0.00051 |
| `C05_booking_date_range` | medium | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/2 | 16 | 1.282 | 0.625 | $0.00036 |
| `C06_root_validator_pre_mode` | hard | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/2 | 9 | 1.250 | 0.797 | $0.00045 |
| `C07_field_regex_and_copy` | hard | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/2 | 10 | 1.343 | 0.594 | $0.00029 |
| `C08_schema_construct_alias` | hard | `zero_shot` | `qwen.qwen3-coder-30b-a3b-v1:0` | FAIL | 0/1 | 2/2 | 23 | 1.328 | 0.844 | $0.00047 |
| `C01_basic_serialization` | easy | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/4 | 10 | 1.328 | 0.547 | $0.00034 |
| `C02_config_orm_mode` | easy | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 3/4 | 9 | 1.859 | 1.485 | $0.00076 |
| `C03_field_validators` | medium | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/4 | 12 | 1.266 | 0.609 | $0.00039 |
| `C04_order_checkout` | medium | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/4 | 19 | 1.360 | 0.703 | $0.00051 |
| `C05_booking_date_range` | medium | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/4 | 16 | 1.328 | 0.594 | $0.00036 |
| `C06_root_validator_pre_mode` | hard | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/4 | 9 | 1.547 | 0.828 | $0.00045 |
| `C07_field_regex_and_copy` | hard | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/4 | 10 | 1.329 | 0.546 | $0.00029 |
| `C08_schema_construct_alias` | hard | `test_guided` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/4 | 19 | 1.313 | 0.984 | $0.00049 |
| `C01_basic_serialization` | easy | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/4 | 10 | 1.250 | 0.000 | $0.00000 |
| `C02_config_orm_mode` | easy | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 2/4 | 9 | 1.266 | 0.000 | $0.00000 |
| `C03_field_validators` | medium | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/4 | 12 | 1.282 | 0.000 | $0.00000 |
| `C04_order_checkout` | medium | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/4 | 22 | 1.328 | 0.000 | $0.00000 |
| `C05_booking_date_range` | medium | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 2/4 | 16 | 1.359 | 0.000 | $0.00000 |
| `C06_root_validator_pre_mode` | hard | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 3/4 | 19 | 1.891 | 1.312 | $0.00060 |
| `C07_field_regex_and_copy` | hard | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 2/2 | 4/4 | 10 | 2.938 | 1.250 | $0.00067 |
| `C08_schema_construct_alias` | hard | `hybrid` | `qwen.qwen3-coder-30b-a3b-v1:0` | PASS | 1/1 | 3/4 | 16 | 1.860 | 0.578 | $0.00034 |
