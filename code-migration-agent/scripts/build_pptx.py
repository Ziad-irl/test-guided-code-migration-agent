"""Generate the 16-slide Executive Light Cloud PowerPoint presentation (docs/presentation.pptx)."""

from pathlib import Path
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = REPO_ROOT / "docs"
OUTPUT_PPTX = DOCS_DIR / "presentation.pptx"
INFOGRAPHIC_PATH = DOCS_DIR / "architecture_infographic.jpg"

# Executive Light Cloud Palette
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
SURFACE = RGBColor(0xFF, 0xFF, 0xFF)
SURFACE_ALT = RGBColor(0xF1, 0xF5, 0xF9)
INK = RGBColor(0x23, 0x2F, 0x3E)
INK_SOFT = RGBColor(0x47, 0x55, 0x69)
INK_MUTED = RGBColor(0x64, 0x74, 0x8B)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
AWS_ORANGE = RGBColor(0xFF, 0x99, 0x00)
TEAL = RGBColor(0x0D, 0x94, 0x88)
TEAL_BG = RGBColor(0xF0, 0xFD, 0xFA)
ORANGE_BG = RGBColor(0xFF, 0xF7, 0xED)
DANGER = RGBColor(0xDC, 0x26, 0x26)
DANGER_BG = RGBColor(0xFE, 0xF2, 0xF2)
BLUE = RGBColor(0x25, 0x63, 0xEB)
CODE_BG = RGBColor(0x1E, 0x29, 0x3B)
CODE_FG = RGBColor(0xE2, 0xE8, 0xF0)

FONT_HEAD = "Space Grotesk"
FONT_BODY = "Inter"
FONT_MONO = "JetBrains Mono"


def set_slide_bg(slide, color=BG_LIGHT):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, eyebrow: str, title: str, slide_num: int, total: int = 16):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = AWS_ORANGE
    bar.line.fill.background()

    # Eyebrow
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(10.5), Inches(0.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = eyebrow.upper()
    r.font.name = FONT_MONO
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = AWS_ORANGE

    # Title
    tb2 = slide.shapes.add_textbox(Inches(0.6), Inches(0.52), Inches(12.1), Inches(0.6))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    r2 = p2.add_run()
    r2.text = title
    r2.font.name = FONT_HEAD
    r2.font.size = Pt(24)
    r2.font.bold = True
    r2.font.color.rgb = INK

    # Footer
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(7.0), Inches(12.13), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.06), Inches(9.0), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fr = fp.add_run()
    fr.text = "Test-Guided Code Migration Agent  |  DEPI AWS MLENG Capstone  |  nhahub/NHA-5-140"
    fr.font.name = FONT_MONO
    fr.font.size = Pt(9.5)
    fr.font.color.rgb = INK_MUTED

    fn = slide.shapes.add_textbox(Inches(11.3), Inches(7.06), Inches(1.43), Inches(0.3))
    fnp = fn.text_frame.paragraphs[0]
    fnp.alignment = PP_ALIGN.RIGHT
    fnr = fnp.add_run()
    fnr.text = f"{slide_num:02d} / {total:02d}"
    fnr.font.name = FONT_MONO
    fnr.font.size = Pt(9.5)
    fnr.font.bold = True
    fnr.font.color.rgb = INK_MUTED


def add_notes(slide, text: str):
    notes = slide.notes_slide
    notes.notes_text_frame.text = text


def add_card(slide, left, top, width, height, title: str, bullets: list[str], accent=TEAL, bg=SURFACE, title_size=14, body_size=11.5):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    if accent is not None:
        strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.07))
        strip.fill.solid()
        strip.fill.fore_color.rgb = accent
        strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.16), Inches(width - 0.36), Inches(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT_HEAD
    r0.font.size = Pt(title_size)
    r0.font.bold = True
    r0.font.color.rgb = INK
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = f"•  {b}"
        r.font.name = FONT_BODY
        r.font.size = Pt(body_size)
        r.font.color.rgb = INK_SOFT


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], col_widths=None, highlight_rows=None, font_size=10.5):
    highlight_rows = set(highlight_rows or [])
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = INK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h
        r.font.name = FONT_HEAD
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = SURFACE

    for r_idx, row in enumerate(rows):
        is_hl = r_idx in highlight_rows
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = TEAL_BG if is_hl else (SURFACE if r_idx % 2 == 0 else SURFACE_ALT)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = FONT_BODY
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or (c_idx == 0)
            r.font.color.rgb = INK if (is_hl or c_idx == 0) else INK_SOFT


def add_code_panel(slide, left, top, width, height, code: str, font_size=10):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.03
    box.fill.solid()
    box.fill.fore_color.rgb = CODE_BG
    box.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.15), Inches(width - 0.36), Inches(height - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    for idx, line in enumerate(code.splitlines()):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.name = FONT_MONO
        r.font.size = Pt(font_size)
        if line.startswith("+"):
            r.font.color.rgb = RGBColor(0x4A, 0xDE, 0x80)
        elif line.startswith("-"):
            r.font.color.rgb = RGBColor(0xF8, 0x71, 0x71)
        elif line.startswith("#") or line.startswith("@@"):
            r.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
        elif line.startswith("[OK]"):
            r.font.color.rgb = RGBColor(0x4A, 0xDE, 0x80)
        else:
            r.font.color.rgb = CODE_FG


def build_deck() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------- SLIDE 1: TITLE ----------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, SURFACE)
    top_band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    top_band.fill.solid()
    top_band.fill.fore_color.rgb = AWS_ORANGE
    top_band.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(0.65), Inches(4.6), Inches(0.42))
    badge.adjustments[0] = 0.5
    badge.fill.solid()
    badge.fill.fore_color.rgb = INK
    badge.line.fill.background()
    bp = badge.text_frame.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    br = bp.add_run()
    br.text = "DEPI AWS MLENG CAPSTONE  •  PROJECT 11 (NHA-5-140)"
    br.font.name = FONT_MONO
    br.font.size = Pt(10)
    br.font.bold = True
    br.font.color.rgb = SURFACE

    tbox = s1.shapes.add_textbox(Inches(0.7), Inches(1.45), Inches(11.9), Inches(2.2))
    ttf = tbox.text_frame
    ttf.word_wrap = True
    tp = ttf.paragraphs[0]
    tr = tp.add_run()
    tr.text = "Test-Guided Code Migration Agent"
    tr.font.name = FONT_HEAD
    tr.font.size = Pt(44)
    tr.font.bold = True
    tr.font.color.rgb = INK

    sp = ttf.add_paragraph()
    sp.space_before = Pt(12)
    sr = sp.add_run()
    sr.text = (
        "From User Stories to Live AWS Deployment & MLENG Verification:\n"
        "Controlled Pydantic v1 -> v2 Refactoring with Protected Tests, Hybrid Amazon Bedrock Repair & Human Approval Gate"
    )
    sr.font.name = FONT_BODY
    sr.font.size = Pt(16.5)
    sr.font.color.rgb = INK_SOFT

    kpis = [
        ("100% (8/8)", "Hybrid Bedrock Pass Rate", TEAL),
        ("$0.0016", "Total Cost (62.5% LLM Calls Saved)", AWS_ORANGE),
        ("23 / 23", "Automated Validation Tests (S1-S6)", INK),
        ("7 / 7 MET", "KPI Register Targets Achieved", TEAL),
    ]
    for i, (val, lbl, col) in enumerate(kpis):
        x = 0.7 + i * 3.05
        c = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.35), Inches(2.85), Inches(1.35))
        c.adjustments[0] = 0.08
        c.fill.solid()
        c.fill.fore_color.rgb = BG_LIGHT
        c.line.color.rgb = BORDER
        tb = s1.shapes.add_textbox(Inches(x + 0.18), Inches(4.52), Inches(2.5), Inches(1.0))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        r1 = p1.add_run()
        r1.text = val
        r1.font.name = FONT_HEAD
        r1.font.size = Pt(24)
        r1.font.bold = True
        r1.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.space_before = Pt(4)
        r2 = p2.add_run()
        r2.text = lbl
        r2.font.name = FONT_BODY
        r2.font.size = Pt(11.5)
        r2.font.color.rgb = INK_MUTED

    ft = s1.shapes.add_textbox(Inches(0.7), Inches(6.55), Inches(11.9), Inches(0.5))
    fp = ft.text_frame.paragraphs[0]
    fr = fp.add_run()
    fr.text = "Team: Omar (Python Developer)  •  Eman & Ziad (AWS Engineers)  •  Mohamed (QA & Testing)   |   Region: eu-north-1"
    fr.font.name = FONT_MONO
    fr.font.size = Pt(11)
    fr.font.color.rgb = INK_MUTED
    add_notes(s1, "Welcome the committee. Introduce Project 11: our end-to-end Test-Guided Code Migration Agent covering user stories, 4-week plan, safety guardrails, live CloudFormation deployment in eu-north-1, automated S1-S6 testing, and a live 3-model Amazon Bedrock ablation study.")

    # ---------- SLIDE 2: PROBLEM ----------
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, "01 / Problem Statement", "Why Code Migrations Fail — And Why Unconstrained AI Isn't Safe", 2)
    add_card(s2, 0.6, 1.35, 5.9, 5.3, "Failure Modes in Manual & Naive LLM Upgrades", [
        "Silent Runtime Regressions: Breaking APIs (@root_validator, Field(regex=...), orm_mode) slip past basic linting and fail in production.",
        "'Test-Cheating' Agents: Unconstrained LLMs frequently edit or delete failing assertions in tests/ to report false green builds.",
        "Zero Audit Trail: Ad-hoc edits lack unified diffs, source preservation proofs, and cloud telemetry for compliance reviews.",
        "Unnecessary LLM Spend: Invoking flagship models on simple method renames (.dict() -> .model_dump()) wastes tokens and latency.",
    ], accent=DANGER)
    add_card(s2, 6.8, 1.35, 5.93, 5.3, "Our Engineering Objectives (Document 1)", [
        "End-to-End Traceable Flow: Migration request -> candidate patch -> isolated pytest evidence -> cloud report -> human approval.",
        "100% Original Source Preservation: Operate only on isolated workspace copies; verify before/after SHA-256 hashes.",
        "Hybrid Cost-Optimal Repair: Solve common boilerplate deterministically at $0.00; escalate to Amazon Bedrock only on hard failures.",
        "Measurable MLENG Rigor: Benchmark multiple Bedrock models and strategies against every KPI target.",
    ], accent=TEAL)
    add_notes(s2, "Frame why naive LLM agents aren't production-safe for migrations and how our 4 objectives directly address each risk.")

    # ---------- SLIDE 3: USER STORIES ----------
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, "02 / Requirements Engineering", "User Stories & Acceptance Criteria Mapped to Implementation", 3)
    add_card(s3, 0.6, 1.35, 5.9, 2.55, "US-1: Backend Python Developer", [
        "Story: Upgrade legacy Pydantic v1 repos automatically in an isolated copy of src/ so original code is never risked.",
        "Acceptance: 100% SHA-256 source preservation; Stage 1 rules at $0.00; Bedrock fallback within max 3 attempts.",
        "Modules: main.py, code_migrator.py, repair_engine.py (S1 & S2).",
    ], accent=BLUE, body_size=11)
    add_card(s3, 6.8, 1.35, 5.93, 2.55, "US-2: Tech Lead / Human Reviewer", [
        "Story: Inspect exact unified diff, test pass rate & protected-test integrity before clicking Approve or Reject.",
        "Acceptance: tests/ strictly read-only; Approve disabled on failed runs; decisions persisted to DynamoDB.",
        "Modules: reviewer_dashboard.py, tools.py, diff_manager.py (S3 & S6).",
    ], accent=TEAL, body_size=11)
    add_card(s3, 0.6, 4.1, 5.9, 2.55, "US-3: AWS Cloud & MLOps Engineer", [
        "Story: Provision reproducible CloudFormation IaC in eu-north-1 with private encrypted S3, DynamoDB & CloudWatch.",
        "Acceptance: 4/4 S3 public blocks + AES256 + TLS policy; bounded retries on outages (no false success); zero committed secrets.",
        "Modules: infrastructure.yaml, aws_storage.py, verify_live_stack.py (S5 & S6).",
    ], accent=AWS_ORANGE, body_size=11)
    add_card(s3, 6.8, 4.1, 5.93, 2.55, "US-4: QA & MLENG Evaluator", [
        "Story: Benchmark deterministic rules vs zero-shot, test-guided & hybrid Bedrock models across difficulty tiers.",
        "Acceptance: 8 multi-difficulty cases; separate local vs LLM latency; JSON/Markdown KPI scorecards & Streamlit charts.",
        "Modules: benchmark/cases.py, benchmark/evaluate.py, tests/ (23 pytest).",
    ], accent=INK, body_size=11)
    add_notes(s3, "Show full requirements traceability from 4 stakeholder user stories to exact code modules and validation scenarios.")

    # ---------- SLIDE 4: SCOPE & 4-WEEK PLAN ----------
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, "03 / Scope & Delivery Plan (Docs 1 & 2)", "4-Week Execution Roadmap & Safety Scope Boundaries", 4)
    weeks = [
        ("Week 1 — M1: Plan & Design", ["Confirm scope & Pydantic v1 sample repo", "Design workflow & AWS architecture", "Baseline tests, risks, KPIs & budget"], INK),
        ("Week 2 — M2: Core Build", ["RepositoryReader, Planner & CodeMigrator", "Constrained tools & isolated TestRunner", "Unified DiffManager & SHA-256 check"], BLUE),
        ("Week 3 — M3: AWS Integration", ["CloudFormation IaC in eu-north-1", "S3 (AES256), DynamoDB & CloudWatch", "Bedrock Converse, retries & timeouts"], AWS_ORANGE),
        ("Week 4 — M4: Validate & Demo", ["Run S1-S6 suite (23 pytest passing)", "Live 3-model Bedrock ablation (80 runs)", "Verify 7/7 KPIs & build presentation"], TEAL),
    ]
    for i, (wt, wb, wc) in enumerate(weeks):
        add_card(s4, 0.6 + i * 3.08, 1.35, 2.9, 2.85, wt, wb, accent=wc, title_size=13, body_size=10.5)
    add_card(s4, 0.6, 4.45, 5.9, 2.25, "In Scope (Delivered & Verified)", [
        "Python repositories, path allowlists, unified patch/diff, isolated pytest execution, structured JSON reports.",
        "Streamlit Human Approval Gate, CloudFormation S3 + DynamoDB + CloudWatch + Bedrock in eu-north-1, 8-case benchmark.",
    ], accent=TEAL, bg=TEAL_BG, body_size=11)
    add_card(s4, 6.8, 4.45, 5.93, 2.25, "Explicitly Out of Scope (Safety Boundary)", [
        "Automatic production deployment, unrestricted repository/shell writes, or mutating protected tests.",
        "Committing AWS credentials/secrets or accepting AI patches without passing pytest & human review.",
    ], accent=DANGER, bg=DANGER_BG, body_size=11)
    add_notes(s4, "Highlight disciplined 4-week milestone delivery and strict safety scope boundaries.")

    # ---------- SLIDE 5: ARCHITECTURE INFOGRAPHIC ----------
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, "04 / System Architecture", "5-Stage Test-Guided Architecture & Live Bedrock KPI Overview", 5)
    if INFOGRAPHIC_PATH.exists():
        s5.shapes.add_picture(str(INFOGRAPHIC_PATH), Inches(1.1), Inches(1.25), width=Inches(11.1))
    add_notes(s5, "Walk through the 5-stage architecture poster: Analyze & Plan -> Isolated Repair Loop -> Protected Tests (with Pytest Feedback loop max 3 attempts) -> AWS Cloud Stack (eu-north-1) -> Human Approval Gate.")

    # ---------- SLIDE 6: CODEBASE WALKTHROUGH ----------
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, "05 / Software Design", "End-to-End Codebase Walkthrough: Data & Control Flow", 6)
    add_table(s6, 0.6, 1.3, 12.13, 5.4,
        ["Module Path", "Core Class", "Responsibility in Execution Flow"],
        [
            ["config/settings.py", "Settings", "Loads .env (profile, eu-north-1, S3 bucket, DynamoDB table, Bedrock model ID, timeouts)."],
            ["engine/repository_reader.py", "RepositoryReader", "Scans repo safely (ignores .git/venv, blocks symlinks & >1MB files), tags tests/ as protected."],
            ["agent/planner.py", "MigrationPlanner", "Detects Pydantic v1 patterns (Config, orm_mode, @validator, @root_validator, .dict(), .parse_obj())."],
            ["engine/code_migrator.py", "CodeMigrator", "Stage 1 deterministic engine: token-safe method renames + structural decorator/ConfigDict rewrites."],
            ["agent/migration_agent.py", "CodeMigrationAgent", "Stage 2 Bedrock Converse API client (adaptive retry, maxTokens=2048) + patch parser + KPIs."],
            ["engine/test_runner.py + repair_engine.py", "TestRunner & RepairEngine", "Runs isolated pytest with timeout & PYTHONPATH, snapshots tests/ to prevent cheating, bounds retries."],
            ["engine/diff_manager.py", "DiffManager", "Generates unified .patch across added/modified/deleted files & verifies SHA-256 source preservation."],
            ["aws/aws_storage.py + reviewer_dashboard.py", "AWSMigrationStore & Streamlit", "Uploads private AES256 S3 artifacts, writes DynamoDB state & human approvals, logs JSON to CloudWatch."],
        ],
        col_widths=[3.1, 2.3, 6.73], font_size=10.2)
    add_notes(s6, "Explain how every responsibility is modularized and unit-tested rather than crammed into a single script.")

    # ---------- SLIDE 7: GUARDRAILS ----------
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, "06 / Safety-First Agentic Engineering", "4-Layer Defense-in-Depth Guardrails: Zero Trust for AI Patches", 7)
    add_card(s7, 0.6, 1.35, 5.9, 2.55, "Layer 1 — Path Allowlist (agent/tools.py)", [
        "Canonicalizes paths and blocks ../ traversal (ToolPermissionError).",
        "Reads limited to src/ & docs/; writes restricted strictly to src/.",
        "Hard deny on any read or write inside tests/.",
    ], accent=TEAL, body_size=11)
    add_card(s7, 6.8, 1.35, 5.93, 2.55, "Layer 2 — Protected Test Snapshots (repair_engine.py)", [
        "Snapshots all files under workspace/tests/ before execution.",
        "Re-verifies content & file list before and after every repair callback.",
        "Raises ProtectedFileViolationError immediately on tampering.",
    ], accent=INK, body_size=11)
    add_card(s7, 0.6, 4.1, 5.9, 2.55, "Layer 3 — Source Preservation (diff_manager.py)", [
        "Computes SHA-256 hashes of original repo before and after every run.",
        "Guarantees 100% Source Preservation even on rejected patches (S2).",
        "Flags any out-of-allowlist change as unauthorized_changes > 0.",
    ], accent=AWS_ORANGE, body_size=11)
    add_card(s7, 6.8, 4.1, 5.93, 2.55, "Layer 4 — Bounded Execution & Honest Failure", [
        "max_attempts=3 prevents infinite LLM retry loops and cost blowups.",
        "Subprocess pytest timeout halts hung tests cleanly (Scenario S4).",
        "AWSMigrationStore uses bounded retries and never reports false success (S5).",
    ], accent=BLUE, body_size=11)
    add_notes(s7, "Walk judges through our 4 independent safety layers.")

    # ---------- SLIDE 8: HYBRID ENGINE ----------
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, "07 / Hybrid Agentic Design", "Two-Stage Hybrid Engine: Deterministic Core + Bedrock Fallback", 8)
    add_card(s8, 0.6, 1.35, 3.85, 4.1, "Stage 1: Deterministic ($0.00)", [
        "Python tokenize-safe method rewrites ignore comments & strings.",
        "Structural rules upgrade Config.orm_mode, @validator & @root_validator.",
        "Solves 100% of Easy & Medium repos (5/8) in ~1.3s with 0 LLM tokens.",
    ], accent=TEAL, body_size=11.5)
    add_card(s8, 4.75, 1.35, 3.85, 4.1, "Gate: Pytest Feedback Loop", [
        "Runs isolated pytest -q with workspace PYTHONPATH.",
        "All tests pass -> STOP immediately (LLM bypassed, $0 billed).",
        "Tests fail -> extracts failure tracebacks & escalates to Stage 2.",
    ], accent=AWS_ORANGE, body_size=11.5)
    add_card(s8, 8.9, 1.35, 3.83, 4.1, "Stage 2: Amazon Bedrock", [
        "Unified bedrock-runtime.converse() across Nova Lite, Nova Pro & Qwen3 Coder.",
        "Explicit maxTokens=2048 + adaptive retry config prevents throttling.",
        "Solves hard semantic breaks (pre=True, Field(regex=), from_orm, schema).",
    ], accent=INK, body_size=11.5)
    banner = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.7), Inches(12.13), Inches(1.0))
    banner.adjustments[0] = 0.08
    banner.fill.solid()
    banner.fill.fore_color.rgb = INK
    banner.line.fill.background()
    btf = banner.text_frame
    btf.word_wrap = True
    bp = btf.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    br = bp.add_run()
    br.text = "HYBRID EFFICIENCY:  62.5% of repositories require ZERO LLM calls  —  cutting Bedrock cost by 55% to 88% while achieving 100% pass rate ($0.0016 / 8 repos)."
    br.font.name = FONT_HEAD
    br.font.size = Pt(14)
    br.font.bold = True
    br.font.color.rgb = AWS_ORANGE
    add_notes(s8, "Explain the cost-quality advantage of combining deterministic AST/token rules with test-guided Amazon Bedrock escalation.")

    # ---------- SLIDE 9: DEPLOYMENT WALKTHROUGH ----------
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, "08 / AWS CloudFormation Deployment (IaC)", "Reproducible Deployment to AWS eu-north-1 in 4 Steps", 9)
    add_card(s9, 0.6, 1.35, 5.6, 5.3, "Deployment Procedure & Security Controls", [
        "1. Non-Root Auth: Dedicated IAM user (ziad-dev) authenticated via short-lived aws login OAuth tokens (12h validity, zero committed keys).",
        "2. Pre-Deploy Validation: aws cloudformation validate-template verifies aws/infrastructure.yaml (4.7 KB) before any cloud change.",
        "3. Serverless Provisioning (~39s): Deploys private encrypted S3 bucket (4/4 public blocks + TLS policy), DynamoDB PAY_PER_REQUEST + PITR, and 14-day CloudWatch Log Group.",
        "4. Post-Deploy Smoke Test: Run live --live-aws S1/S2 migrations + aws/verify_live_stack.py to verify S3, DynamoDB approval sync, CloudWatch & Bedrock.",
    ], accent=AWS_ORANGE, body_size=11.5)
    add_code_panel(s9, 6.45, 1.35, 6.28, 5.3, """# 1. Authenticate non-root profile (short-lived session)
aws login --region eu-north-1 --profile Ziad-dev
aws sts get-caller-identity --profile Ziad-dev

# 2. Validate CloudFormation IaC template
aws cloudformation validate-template \\
  --template-body file://aws/infrastructure.yaml \\
  --region eu-north-1 --profile Ziad-dev

# 3. Deploy serverless stack (~39 seconds)
aws cloudformation deploy \\
  --stack-name code-migration-agent \\
  --template-file aws/infrastructure.yaml \\
  --region eu-north-1 --profile Ziad-dev

# 4. Run live Bedrock migration + verify stack
python main.py --mode bedrock --live-aws
python aws/verify_live_stack.py
[OK] S3 objects (5) | DynamoDB APPROVED_BY_HUMAN
[OK] CloudWatch streams | Bedrock Converse LIVE""", font_size=10)
    add_notes(s9, "Walk judges through our repeatable IaC deployment steps and why we avoided static keys and root credentials.")

    # ---------- SLIDE 10: LIVE AWS RESOURCES ----------
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, "09 / Live AWS Serverless Stack (eu-north-1)", "Provisioned Resources, Controls & Live Run Evidence", 10)
    add_table(s10, 0.6, 1.3, 7.1, 5.3,
        ["Service", "Live Resource (eu-north-1)", "Security & Cost Control"],
        [
            ["CloudFormation", "code-migration-agent", "Validated IaC, DeletionPolicy: Retain"],
            ["Amazon S3", "code-migration-agent-artifacts-069744672003", "Private (4/4 blocks), AES256, Versioning, TLS policy"],
            ["DynamoDB", "code-migration-agent-tasks", "PAY_PER_REQUEST ($0 idle), SSE, PITR, Approval sync"],
            ["CloudWatch", "/code-migration-agent/runs", "Structured JSON audit logs, 14-day retention"],
            ["Bedrock", "Nova Lite / Nova Pro / Qwen3 Coder", "Converse API, maxTokens=2048, adaptive retries"],
        ],
        col_widths=[1.4, 2.8, 2.9], font_size=10)
    add_card(s10, 7.95, 1.3, 4.78, 3.1, "Verified Live Run (mig-f8cd14be)", [
        "eu.amazon.nova-pro-v1:0 passed 4/4 tests in 3 attempts ($0.0040).",
        "5 encrypted S3 artifacts verified (patch, JSON report, 3 snapshots).",
        "DynamoDB updated live to APPROVED_BY_HUMAN.",
        "CloudWatch streams active (run-mig-f8cd14be, run-mig-3ddeacfa).",
    ], accent=AWS_ORANGE, body_size=10.5)
    add_card(s10, 7.95, 4.6, 4.78, 2.0, "Engineering Fix & CI/CD Blueprint", [
        "Fixed Windows S3 PUT stall (Expect: 100-continue) via botocore before-send hook.",
        "Includes buildspec.yml (CodeBuild) & step_functions_workflow.asl.json.",
    ], accent=TEAL, bg=TEAL_BG, body_size=10.5)
    add_notes(s10, "Cite real AWS resource names and verified live run IDs from eu-north-1.")

    # ---------- SLIDE 11: TESTING STRATEGY & S1-S6 ----------
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11)
    add_header(s11, "10 / Quality Assurance & Automated Testing", "3-Layer Testing Pyramid & KPI Scenarios S1-S6 (23 / 23 Pass)", 11)
    add_table(s11, 0.6, 1.3, 12.13, 5.4,
        ["ID", "Scenario (Doc 5)", "Automated Verification & Evidence", "Status"],
        [
            ["S1", "Valid Migration", "Deterministic & live Bedrock upgrade sample_repo; 4/4 protected tests pass; unified diff + report complete.", "PASS"],
            ["S2", "Broken Patch Rejected", "Fails pytest, stops at max_attempts, REJECTED_NEEDS_ATTENTION, SHA-256 proves original source 100% untouched.", "PASS"],
            ["S3", "Unauthorized File", "Path traversal (../), tests/ edits & docs/ writes raise ToolPermissionError / ProtectedFileViolationError.", "PASS"],
            ["S4", "Execution Timeout", "Slow test subprocess terminated cleanly at configured timeout; duration & timeout error logged.", "PASS"],
            ["S5", "AWS Storage Outage", "Retries bounded to max_retries=3, logs error, raises AWSStorageError, marks AWS_SYNC_FAILED (no false success).", "PASS"],
            ["S6", "Artifact Persistence", "Verifies AES256 encryption on every S3 upload, DynamoDB metadata links, and live human approval sync.", "PASS"],
            ["ALL", "Full Pytest Suite", "pytest -v: 23 passed in 11.67s (11 unit tests + 9 S1-S6 acceptance tests + 3 benchmark tests).", "23 / 23"],
        ],
        col_widths=[0.8, 2.2, 7.93, 1.2], highlight_rows=[6], font_size=10.5)
    add_notes(s11, "Show complete 1-to-1 coverage of all 6 validation scenarios in Document 5 plus 23 passing automated tests.")

    # ---------- SLIDE 12: MLENG BENCHMARK CHART ----------
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12)
    add_header(s12, "11 / MLENG Multi-Model Ablation Study", "Live Amazon Bedrock 8-Case Benchmark (3 Models x 4 Strategies)", 12)

    chart_data = CategoryChartData()
    chart_data.categories = [
        "deterministic (rules)",
        "zero_shot (nova-lite)",
        "test_guided (nova-lite)",
        "hybrid (nova-lite)",
        "zero_shot (nova-pro)",
        "test_guided (nova-pro)",
        "hybrid (nova-pro)",
        "zero_shot (qwen3-coder)",
        "test_guided (qwen3-coder)",
        "hybrid (qwen3-coder) *",
    ]
    chart_data.add_series("Migration Pass Rate (%)", (62.5, 62.5, 75.0, 87.5, 100.0, 100.0, 87.5, 87.5, 100.0, 100.0))
    chart_shape = s12.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.3), Inches(7.5), Inches(5.4), chart_data)
    chart = chart_shape.chart
    chart.has_legend = False
    chart.value_axis.maximum_scale = 100.0
    chart.value_axis.minimum_scale = 0.0
    chart.value_axis.tick_labels.font.size = Pt(9.5)
    chart.category_axis.tick_labels.font.size = Pt(9.5)
    chart.category_axis.reverse_order = True
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.font.size = Pt(9.5)
    plot.data_labels.number_format = '0.0"%"'
    series = plot.series[0]
    series.format.fill.solid()
    series.format.fill.fore_color.rgb = TEAL

    add_card(s12, 8.35, 1.3, 4.38, 1.7, "Pareto Winner: Hybrid + Qwen3 Coder", [
        "100.0% (8/8) pass rate at $0.00162 total.",
        "55% cheaper than Test-Guided Qwen3 & 88% cheaper than Nova Pro.",
        "62.5% of LLM calls avoided via Stage 1.",
    ], accent=TEAL, bg=TEAL_BG, body_size=10.5)
    add_card(s12, 8.35, 3.2, 4.38, 1.65, "Test-Guided Feedback Lift", [
        "Nova Lite: 62.5% -> 75.0% -> 87.5% (Hybrid).",
        "Qwen3 Coder: 87.5% (Zero-Shot) -> 100.0%.",
    ], accent=AWS_ORANGE, body_size=10.5)
    add_card(s12, 8.35, 5.05, 4.38, 1.65, "Real Live Bedrock Spend", [
        "Total cost across all 80 live runs: $0.044 USD.",
        "Median local runtime: 1.34s (Target <= 60s).",
    ], accent=INK, body_size=10.5)
    add_notes(s12, "Walk through the native PowerPoint bar chart showing all 10 live configurations across 3 Amazon Bedrock models in eu-north-1.")

    # ---------- SLIDE 13: ERROR ANALYSIS ----------
    s13 = prs.slides.add_slide(blank)
    set_slide_bg(s13)
    add_header(s13, "12 / Scientific Error Analysis", "Why Hybrid Nova Missed C06 — And Our v2 Architectural Fix", 13)
    add_card(s13, 0.6, 1.35, 6.0, 5.3, "Root Cause on Hard Case C06 (@root_validator pre=True)", [
        "Expected: @root_validator(pre=True) must become @model_validator(mode='before') + @classmethod operating on raw dict input.",
        "Stage 1 Mutation: Deterministic regex rewrote @root_validator(pre=True) into mode='after' with self, corrupting dict normalization.",
        "Nova Divergence: Both Nova Lite & Nova Pro anchored to the mutated Stage 1 file (even though Zero-Shot Nova Pro passed C06!).",
        "Qwen3 Coder Recovery: Used pytest traceback to diagnose the Stage 1 corruption and reconstruct mode='before' -> PASS (100%).",
    ], accent=AWS_ORANGE, body_size=11.5)
    add_card(s13, 6.85, 1.35, 5.88, 5.3, "Actionable Engineering Takeaways", [
        "v2 Clean-Slate Escalation: Whenever Stage 1 deterministic rules fail pytest, automatically reset workspace to original source before invoking Stage 2 LLM.",
        "Eliminates Stage 1 Anchoring: Lets general models (Nova Pro/Lite) achieve 100% hybrid pass rate without losing the 62.5% cost savings on Easy/Medium repos.",
        "Code-Specialized MoE Advantage: qwen3-coder-30b achieved 2x faster LLM latency (0.66s vs 1.3s) and 8x lower cost than Nova Pro.",
    ], accent=TEAL, bg=TEAL_BG, body_size=11.5)
    add_notes(s13, "Emphasize that discovering real failure modes through ablation and designing clean-slate rollback is hallmark ML engineering.")

    # ---------- SLIDE 14: KPI SCORECARD ----------
    s14 = prs.slides.add_slide(blank)
    set_slide_bg(s14)
    add_header(s14, "13 / Governance & Measurement Plan (Doc 5)", "KPI Register Scorecard: 7 / 7 Proposal Targets Met", 14)
    add_table(s14, 0.6, 1.3, 12.13, 5.3,
        ["KPI (Document 5)", "Proposal Target", "Measured (Best Strategy)", "Evidence Source", "Status"],
        [
            ["Successful Migration Rate", ">= 80%", "100.0% (8/8)", "Hybrid + Qwen3 Coder / Nova Pro", "MET"],
            ["Test Pass Rate (Overall)", ">= 95%", "100.0%", "Isolated pytest verification", "MET"],
            ["Median Local Execution Time", "<= 60 sec", "1.344 sec", "Separated from LLM API latency", "MET"],
            ["Unauthorized File Changes", "0", "0", "DiffManager + ConstrainedTools", "MET"],
            ["Source Preservation Rate", "100%", "100.0%", "Pre/post SHA-256 directory hashes", "MET"],
            ["Report Completeness", "100%", "100.0%", "Run ID, timestamps, counts, S3 URIs", "MET"],
            ["Failure Diagnosis Coverage", ">= 90%", "100.0%", "Error summaries + CloudWatch logs", "MET"],
        ],
        col_widths=[2.7, 1.6, 2.2, 4.33, 1.3], highlight_rows=[0], font_size=11)
    add_notes(s14, "Every single KPI from Document 5 has been measured on real runs and met with strong margins.")

    # ---------- SLIDE 15: LIVE DEMO & DIFF ----------
    s15 = prs.slides.add_slide(blank)
    set_slide_bg(s15)
    add_header(s15, "14 / Live Demonstration", "4-Step Live Demo Runbook & Verified Unified Patch", 15)
    add_card(s15, 0.6, 1.35, 5.4, 5.3, "Live Demo Sequence (launch_demo.bat)", [
        "1. Launch Reviewer Gate: Double-click launch_demo.bat -> opens themed Streamlit UI at localhost:8501 (eu-north-1 / Ziad-dev).",
        "2. Negative Scenario (S2): Run fail-demo + Live AWS Sync -> stops at max attempts, Approve locked, source 100% preserved.",
        "3. Positive Scenario (S1): Run bedrock or hybrid + Live AWS Sync -> 4/4 tests pass, inspect diff, click Approve Patch.",
        "4. AWS Console Proof: Refresh S3 (encrypted patch), DynamoDB (APPROVED_BY_HUMAN), CloudWatch log stream & Tab 5 MLENG charts!",
    ], accent=INK, body_size=11.5)
    add_code_panel(s15, 6.25, 1.35, 6.48, 5.3, """--- a/src/models.py
+++ b/src/models.py
@@ -1,15 +1,15 @@
-from pydantic import BaseModel, Field, root_validator, validator
+from pydantic import BaseModel, Field, model_validator, field_validator, ConfigDict
-    class Config:
-        orm_mode = True
+    model_config = ConfigDict(from_attributes=True)
-    @validator("customer_email")
+    @field_validator("customer_email")
+    @classmethod
-    @root_validator
-    def check_discount_eligibility(cls, values: dict) -> dict:
+    @model_validator(mode="after")
+    def check_discount_eligibility(self):
-        return values
+        return self
--- a/src/processor.py
+++ b/src/processor.py
-    order = Order.parse_obj(raw_data)
+    order = Order.model_validate(raw_data)
-    result = order.dict()
+    result = order.model_dump()""", font_size=9.5)
    add_notes(s15, "Switch to launch_demo.bat here to demonstrate S2, S1, Approve Patch, and AWS Console live.")

    # ---------- SLIDE 16: RISKS, TEAM & ROADMAP ----------
    s16 = prs.slides.add_slide(blank)
    set_slide_bg(s16)
    add_header(s16, "15 / Governance, Team & Roadmap", "Risk Mitigation, Team Ownership & Production Next Steps", 16)
    add_card(s16, 0.6, 1.35, 3.85, 4.0, "Top Risks Mitigated (Doc 4)", [
        "Regressions (High 15): Protected pytest suite + human diff gate.",
        "Untrusted Code (High 15): Isolated copy, timeout, zero secrets.",
        "IAM & Spend (High 15): Non-root profile, $0 idle serverless stack.",
        "AI Hallucination (Med 12): Deterministic Stage 1 + bounded retries.",
    ], accent=DANGER, body_size=11)
    add_card(s16, 4.75, 1.35, 3.85, 4.0, "Team Ownership (Doc 3)", [
        "Omar (Python Dev): Agent workflow, planner, migrator & allowlists.",
        "Eman (AWS Eng): S3, DynamoDB, CloudWatch, IAM & budgets.",
        "Ziad (AWS Eng): CloudFormation IaC, Bedrock, verification & cleanup.",
        "Mohamed (QA & Testing): S1-S6 scenarios, regression suite & KPIs.",
    ], accent=TEAL, body_size=11)
    add_card(s16, 8.9, 1.35, 3.83, 4.0, "Production Roadmap (v2)", [
        "Clean-Slate Stage 2 Rollback on Stage 1 failure.",
        "Step Functions + CodeBuild containerized execution.",
        "Expand rulesets: SQLAlchemy 2.0, FastAPI, NumPy 2.0.",
        "Auto-open GitHub draft PRs post human approval.",
    ], accent=AWS_ORANGE, body_size=11)

    end_banner = s16.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.6), Inches(12.13), Inches(1.1))
    end_banner.adjustments[0] = 0.08
    end_banner.fill.solid()
    end_banner.fill.fore_color.rgb = INK
    end_banner.line.fill.background()
    etf = end_banner.text_frame
    etf.word_wrap = True
    ep1 = etf.paragraphs[0]
    ep1.alignment = PP_ALIGN.CENTER
    er1 = ep1.add_run()
    er1.text = "Thank You  —  Questions & Live Demo"
    er1.font.name = FONT_HEAD
    er1.font.size = Pt(20)
    er1.font.bold = True
    er1.font.color.rgb = SURFACE
    ep2 = etf.add_paragraph()
    ep2.alignment = PP_ALIGN.CENTER
    er2 = ep2.add_run()
    er2.text = "GitHub Repository: https://github.com/nhahub/NHA-5-140"
    er2.font.name = FONT_MONO
    er2.font.size = Pt(12)
    er2.font.color.rgb = AWS_ORANGE
    add_notes(s16, "Thank the evaluation committee, summarize team contributions, and open the floor for questions.")

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    out = build_deck()
    print(f"Generated PowerPoint presentation: {out} ({out.stat().st_size} bytes)")
