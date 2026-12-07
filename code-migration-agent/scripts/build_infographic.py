"""Generate a 2560x1440 (16:9) conference-keynote DEPI Roadmap Infographic.

Outputs:
  - docs/architecture_infographic.jpg (2560x1440, high quality)

All content is strictly extracted from the project documents (Docs 1-5) and verified
codebase / live eu-north-1 AWS evaluation results. Zero invented tools or claims.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_JPG = REPO_ROOT / "docs" / "architecture_infographic.jpg"

W, H = 2560, 1440

# Conference-keynote palette (Deep Blue, Purple, Cyan, Orange, Green on crisp light canvas)
BG_TOP = (252, 253, 255)
BG_BOT = (238, 243, 252)
WHITE = (255, 255, 255)
INK = (15, 23, 42)          # Slate 900
INK_SOFT = (51, 65, 85)     # Slate 700
MUTED = (100, 116, 139)     # Slate 500
BORDER = (218, 226, 240)

DEEP_BLUE = (23, 55, 126)   # Primary Deep Blue
BLUE_MID = (37, 99, 235)
BLUE_TINT = (237, 243, 255)

PURPLE = (109, 40, 217)     # Secondary Purple
PURPLE_TINT = (243, 238, 255)

CYAN = (8, 145, 178)        # Accent Cyan
CYAN_TINT = (232, 249, 253)

ORANGE = (234, 88, 12)      # Highlight Orange
ORANGE_TINT = (255, 243, 235)

GREEN = (5, 150, 105)       # Success Green
GREEN_TINT = (232, 250, 243)

FONTS_DIR = Path("C:/Windows/Fonts")


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / name), size=size)


F_BRAND = _font("segoeuib.ttf", 30)
F_TRACK = _font("segoeuisl.ttf", 20)
F_TITLE = _font("segoeuib.ttf", 44)
F_SUBTITLE = _font("segoeui.ttf", 22)
F_SEC_LBL = _font("consolab.ttf", 18)
F_CARD_TITLE = _font("segoeuib.ttf", 25)
F_BODY = _font("segoeui.ttf", 20)
F_BODY_B = _font("segoeuib.ttf", 20)
F_SMALL = _font("segoeui.ttf", 17)
F_SMALL_B = _font("segoeuib.ttf", 17)
F_MONO = _font("consolab.ttf", 17)
F_MONO_SM = _font("consolab.ttf", 15)
F_BADGE = _font("segoeuib.ttf", 18)


def _draw_gradient_bg(w: int, h: int) -> Image.Image:
    base = Image.new("RGBA", (w, h), BG_TOP + (255,))
    draw = ImageDraw.Draw(base)
    for y in range(h):
        t = y / (h - 1)
        r = int(BG_TOP[0] * (1 - t) + BG_BOT[0] * t)
        g = int(BG_TOP[1] * (1 - t) + BG_BOT[1] * t)
        b = int(BG_TOP[2] * (1 - t) + BG_BOT[2] * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b, 255))

    # Subtle ambient radial accent glows (light glassmorphism atmosphere)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-180, -140, 820, 620], fill=(37, 99, 235, 16))
    gd.ellipse([1820, -160, 2760, 640], fill=(109, 40, 217, 15))
    gd.ellipse([960, 480, 1840, 1220], fill=(8, 145, 178, 14))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    base = Image.alpha_composite(base, glow)

    # Very fine drafting dot grid
    dot_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dot_layer)
    for x in range(48, w, 48):
        for y in range(148, h, 48):
            dd.rectangle([x, y, x + 1, y + 1], fill=(148, 163, 184, 55))
    return Image.alpha_composite(base, dot_layer)


def _draw_shadow_card(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    radius: int = 20,
    fill: tuple[int, int, int] = WHITE,
    border: tuple[int, int, int] = BORDER,
    accent_top: tuple[int, int, int] | None = None,
    shadow_alpha: int = 26,
) -> None:
    x0, y0, x1, y1 = box
    pad = 24
    sh = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle(
        [pad, pad + 6, pad + (x1 - x0), pad + (y1 - y0) + 6],
        radius=radius,
        fill=(15, 23, 42, shadow_alpha),
    )
    sh = sh.filter(ImageFilter.GaussianBlur(radius=10))
    canvas.alpha_composite(sh, (x0 - pad, y0 - pad))

    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(box, radius=radius, fill=fill + (248,), outline=border + (255,), width=2)

    if accent_top is not None:
        # Clean rounded top accent bar inside card
        d.rounded_rectangle([x0 + 2, y0 + 2, x1 - 2, y0 + 10], radius=4, fill=accent_top + (255,))


def _draw_arrow(
    d: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color: tuple[int, int, int],
    width: int = 4,
    head: int = 12,
) -> None:
    d.line([(x0, y0), (x1, y1)], fill=color + (255,), width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    p1 = (x1 - head * math.cos(ang - 0.45), y1 - head * math.sin(ang - 0.45))
    p2 = (x1 - head * math.cos(ang + 0.45), y1 - head * math.sin(ang + 0.45))
    d.polygon([(x1, y1), p1, p2], fill=color + (255,))


def _draw_icon(d: ImageDraw.ImageDraw, kind: str, cx: int, cy: int, color: tuple[int, int, int], bg: tuple[int, int, int]) -> None:
    r = 26
    d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=12, fill=bg + (255,), outline=color + (90,), width=2)
    c = color + (255,)
    if kind == "alert":
        d.polygon([(cx, cy - 13), (cx + 14, cy + 12), (cx - 14, cy + 12)], outline=c, width=3)
        d.line([(cx, cy - 4), (cx, cy + 3)], fill=c, width=3)
        d.ellipse([cx - 2, cy + 6, cx + 2, cy + 10], fill=c)
    elif kind == "shield":
        pts = [(cx, cy - 14), (cx + 13, cy - 8), (cx + 11, cy + 4), (cx, cy + 14), (cx - 11, cy + 4), (cx - 13, cy - 8)]
        d.polygon(pts, outline=c, width=3)
        d.line([(cx - 5, cy), (cx - 1, cy + 5), (cx + 7, cy - 5)], fill=c, width=3)
    elif kind == "workflow":
        d.rectangle([cx - 13, cy - 11, cx - 3, cy - 1], outline=c, width=3)
        d.rectangle([cx + 3, cy - 11, cx + 13, cy - 1], outline=c, width=3)
        d.rectangle([cx - 5, cy + 3, cx + 5, cy + 13], outline=c, width=3)
        d.line([(cx - 3, cy - 6), (cx + 3, cy - 6)], fill=c, width=2)
        d.line([(cx, cy - 1), (cx, cy + 3)], fill=c, width=2)
    elif kind == "brain":
        d.ellipse([cx - 13, cy - 11, cx + 1, cy + 11], outline=c, width=3)
        d.ellipse([cx - 1, cy - 11, cx + 13, cy + 11], outline=c, width=3)
        d.line([(cx, cy - 10), (cx, cy + 10)], fill=c, width=2)
        d.ellipse([cx - 8, cy - 4, cx - 4, cy], fill=c)
        d.ellipse([cx + 4, cy + 1, cx + 8, cy + 5], fill=c)
    elif kind == "cloud":
        d.arc([cx - 14, cy - 4, cx - 2, cy + 10], 90, 270, fill=c, width=3)
        d.arc([cx - 8, cy - 12, cx + 8, cy + 4], 180, 360, fill=c, width=3)
        d.arc([cx + 2, cy - 4, cx + 14, cy + 10], 270, 90, fill=c, width=3)
        d.line([(cx - 8, cy + 10), (cx + 8, cy + 10)], fill=c, width=3)
    elif kind == "stack":
        for dy in (-9, 0, 9):
            d.polygon([(cx, cy + dy - 5), (cx + 13, cy + dy), (cx, cy + dy + 5), (cx - 13, cy + dy)], outline=c, width=2)
    elif kind == "clock":
        d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], outline=c, width=3)
        d.line([(cx, cy - 7), (cx, cy), (cx + 6, cy + 3)], fill=c, width=3)
    elif kind == "check":
        d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], outline=c, width=3)
        d.line([(cx - 6, cy), (cx - 1, cy + 6), (cx + 8, cy - 6)], fill=c, width=3)


def _draw_bullets(
    d: ImageDraw.ImageDraw,
    x: int,
    y: int,
    items: list[tuple[str, str]],
    accent: tuple[int, int, int],
    line_gap: int = 44,
) -> None:
    cy = y
    for bold_part, rest in items:
        d.ellipse([x, cy + 9, x + 9, cy + 18], fill=accent + (255,))
        d.text((x + 20, cy), bold_part, font=F_BODY_B, fill=INK + (255,))
        bw = d.textlength(bold_part, font=F_BODY_B)
        if rest:
            d.text((x + 20 + bw, cy), rest, font=F_BODY, fill=INK_SOFT + (255,))
        cy += line_gap


def _cubic_bezier(p0, p1, p2, p3, steps: int = 36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
        y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def build_infographic() -> Path:
    img = _draw_gradient_bg(W, H)
    d = ImageDraw.Draw(img)

    # ============================================================
    # HEADER BAND (~8.5% height = 122px) — Mandatory DEPI Branding
    # ============================================================
    # Crisp white header bar with bottom hairline
    d.rectangle([0, 0, W, 126], fill=(255, 255, 255, 248))
    d.rectangle([0, 0, W, 6], fill=DEEP_BLUE + (255,))
    d.rectangle([0, 124, W, 126], fill=BORDER + (255,))

    # Top-left DEPI Wordmark Emblem (clean minimal executive branding)
    d.rounded_rectangle([46, 22, 166, 102], radius=14, fill=DEEP_BLUE + (255,))
    d.rounded_rectangle([46, 22, 56, 102], radius=4, fill=CYAN + (255,))
    d.text((70, 34), "DEPI", font=F_BRAND, fill=WHITE + (255,))
    d.text((71, 72), "EGYPT", font=F_MONO_SM, fill=(147, 197, 253, 255))

    d.text((184, 24), "Digital Egypt Pioneers Initiative", font=F_BODY_B, fill=DEEP_BLUE + (255,))
    d.text((184, 54), "Track:", font=F_SMALL, fill=MUTED + (255,))
    d.text((238, 54), "AWS Machine Learning Engineer", font=F_TRACK, fill=ORANGE + (255,))
    d.text((184, 83), "Capstone Project 11  |  nhahub/NHA-5-140", font=F_MONO_SM, fill=MUTED + (255,))

    # Vertical divider separating DEPI brand from Project Title
    d.line([(610, 26), (610, 102)], fill=BORDER + (255,), width=2)

    # Main Slide Title + 1-sentence executive summary
    d.text((642, 18), "Test-Guided Code Migration Agent", font=F_TITLE, fill=INK + (255,))
    d.text(
        (642, 74),
        "Controlled Pydantic v1 -> v2 Refactoring with Locked Tests, Hybrid Amazon Bedrock Repair & AWS Approval Gate",
        font=F_SUBTITLE,
        fill=INK_SOFT + (255,),
    )

    # Right-aligned live KPI pill badge
    pill_box = (2120, 28, 2514, 98)
    d.rounded_rectangle(pill_box, radius=16, fill=GREEN_TINT + (255,), outline=GREEN + (140,), width=2)
    d.text((2144, 38), "100% PASS (8/8)  |  7/7 KPIS", font=F_MONO, fill=GREEN + (255,))
    d.text((2144, 66), "LIVE AWS EU-NORTH-1  •  $0.0016", font=F_MONO_SM, fill=INK_SOFT + (255,))

    # ============================================================
    # ROW 1 (y: 152 -> 496): 4-STAGE LEFT-TO-RIGHT ROADMAP CARDS
    # ============================================================
    row1_y0, row1_y1 = 152, 496
    card_w = 576
    gap_x = 54
    start_x = 46

    row1_cards = [
        (
            "01 / BUSINESS PROBLEM",
            "Why Migrations Fail",
            "alert",
            ORANGE,
            ORANGE_TINT,
            [
                ("Silent Regressions: ", "v1 APIs break at runtime"),
                ("AI Test-Cheating: ", "Agents edit tests/ to pass"),
                ("High LLM Spend: ", "Trivial edits waste tokens"),
                ("No Audit Trail: ", "Missing diffs & SHA-256"),
            ],
        ),
        (
            "02 / PROPOSED SOLUTION",
            "Test-Guided Safety Flow",
            "shield",
            DEEP_BLUE,
            BLUE_TINT,
            [
                ("Isolated Copy: ", "100% original preservation"),
                ("Locked Tests: ", "Read-only pytest guardrail"),
                ("Hybrid Engine: ", "$0 rules -> Bedrock fallback"),
                ("Human Gate: ", "Approve patch before PR"),
            ],
        ),
        (
            "03 / CORE FEATURES",
            "4-Layer Defense-in-Depth",
            "workflow",
            CYAN,
            CYAN_TINT,
            [
                ("Path Allowlist: ", "Writes limited to src/ only"),
                ("Test Snapshots: ", "Abort on any tests/ tamper"),
                ("Unified Diffs: ", "Exact .patch + SHA-256"),
                ("Bounded Runs: ", "Max 3 retries & timeouts"),
            ],
        ),
        (
            "04 / AI & HYBRID ENGINE",
            "Amazon Bedrock Ablation",
            "brain",
            PURPLE,
            PURPLE_TINT,
            [
                ("Stage 1 Rules: ", "62.5% solved at $0.00"),
                ("Stage 2 Bedrock: ", "Converse API + tracebacks"),
                ("3 Live Models: ", "Qwen3, Nova Pro & Lite"),
                ("Pareto Winner: ", "Qwen3 Hybrid 100% ($0.0016)"),
            ],
        ),
    ]

    for idx, (kicker, title, icon, accent, tint, bullets) in enumerate(row1_cards):
        x0 = start_x + idx * (card_w + gap_x)
        x1 = x0 + card_w
        _draw_shadow_card(img, (x0, row1_y0, x1, row1_y1), radius=20, accent_top=accent)
        _draw_icon(d, icon, x0 + 48, row1_y0 + 54, accent, tint)
        d.text((x0 + 88, row1_y0 + 26), kicker, font=F_MONO_SM, fill=accent + (255,))
        d.text((x0 + 88, row1_y0 + 50), title, font=F_CARD_TITLE, fill=INK + (255,))
        d.line([(x0 + 24, row1_y0 + 96), (x1 - 24, row1_y0 + 96)], fill=BORDER + (255,), width=2)
        _draw_bullets(d, x0 + 26, row1_y0 + 116, bullets, accent, line_gap=52)

        if idx < len(row1_cards) - 1:
            _draw_arrow(d, x1 + 8, (row1_y0 + row1_y1) // 2, x1 + gap_x - 8, (row1_y0 + row1_y1) // 2, DEEP_BLUE, width=4, head=13)

    # ============================================================
    # ROW 2 (y: 524 -> 1018): LAYERED SYSTEM ARCHITECTURE DIAGRAM
    # ============================================================
    arch_box = (46, 524, 2514, 1018)
    _draw_shadow_card(img, arch_box, radius=22, accent_top=DEEP_BLUE)

    d.text((76, 548), "05 / END-TO-END TECHNICAL ARCHITECTURE  (VERIFIED LIVE IN AWS EU-NORTH-1)", font=F_SEC_LBL, fill=DEEP_BLUE + (255,))
    d.text((1965, 548), "ZERO AUTO-DEPLOY  •  HUMAN-IN-THE-LOOP", font=F_MONO_SM, fill=ORANGE + (255,))
    d.line([(76, 582), (2484, 582)], fill=BORDER + (255,), width=2)

    # 6 Layered Architecture Nodes Left -> Right (exact real components)
    nodes = [
        ("01  USER / UI", "CLI & Streamlit", ["main.py / dashboard", "Mode & model picker", "Live AWS toggle"], DEEP_BLUE, BLUE_TINT),
        ("02  ANALYZE", "Reader & Planner", ["RepositoryReader", "MigrationPlanner", "SHA-256 snapshot"], CYAN, CYAN_TINT),
        ("03  HYBRID AI", "Repair Engine", ["Stage 1: AST/Tokens", "Stage 2: Bedrock API", "ConstrainedTools (src/)"], PURPLE, PURPLE_TINT),
        ("04  GUARDRAIL", "Locked Pytest", ["Isolated subprocess", "tests/ immutable lock", "Timeout + traceback"], GREEN, GREEN_TINT),
        ("05  AWS CLOUD", "eu-north-1 Stack", ["CloudFormation IaC", "S3 AES256 + DynamoDB", "CloudWatch (14d logs)"], ORANGE, ORANGE_TINT),
        ("06  GOVERNANCE", "Human Gate", ["DiffManager (.patch)", "Approve disabled on fail", "APPROVED_BY_HUMAN"], DEEP_BLUE, BLUE_TINT),
    ]

    node_w = 348
    node_gap = 64
    nx_start = 76
    ny0, ny1 = 682, 920

    # Curved Dashed Feedback Loop Arc (Node 4 Locked Pytest -> Node 3 Hybrid AI)
    n3_cx = nx_start + 2 * (node_w + node_gap) + node_w // 2
    n4_cx = nx_start + 3 * (node_w + node_gap) + node_w // 2
    arc_pts = _cubic_bezier((n4_cx, ny0 - 4), (n4_cx, 608), (n3_cx, 608), (n3_cx, ny0 - 12), steps=44)
    for i in range(0, len(arc_pts) - 1, 2):
        d.line([arc_pts[i], arc_pts[i + 1]], fill=ORANGE + (255,), width=4)
    # Arrowhead pointing down into Node 3
    d.polygon([(n3_cx, ny0 - 2), (n3_cx - 10, ny0 - 18), (n3_cx + 10, ny0 - 18)], fill=ORANGE + (255,))
    # Feedback pill label centered on top of arc
    fb_txt = "PYTEST FAILURE FEEDBACK LOOP  (MAX 3 ATTEMPTS)"
    fb_tw = int(d.textlength(fb_txt, font=F_MONO_SM))
    fb_cx = (n3_cx + n4_cx) // 2
    fb_x0, fb_x1 = fb_cx - fb_tw // 2 - 22, fb_cx + fb_tw // 2 + 22
    d.rounded_rectangle([fb_x0, 594, fb_x1, 632], radius=14, fill=ORANGE_TINT + (255,), outline=ORANGE + (180,), width=2)
    d.text((fb_cx - fb_tw // 2, 605), fb_txt, font=F_MONO_SM, fill=ORANGE + (255,))

    # Fast-path bypass arc (Node 3 -> Node 5 when Stage 1 passes at $0)
    n5_cx = nx_start + 4 * (node_w + node_gap) + node_w // 2
    d.rounded_rectangle([nx_start, 944, 2484, 994], radius=12, fill=(244, 247, 253, 255), outline=BORDER + (255,), width=2)
    d.text(
        (nx_start + 22, 958),
        "FAST PATH:  Stage 1 deterministic rules solve 62.5% of repos in ~1.3s ($0.00 LLM)  |  ESCALATION:  Failures invoke Bedrock Converse (Qwen3 / Nova Pro / Nova Lite)  |  SECURITY:  Non-root IAM (ziad-dev), TLS S3, PITR DynamoDB",
        font=F_MONO_SM,
        fill=INK_SOFT + (255,),
    )

    for idx, (tag, title, lines, accent, tint) in enumerate(nodes):
        x0 = nx_start + idx * (node_w + node_gap)
        x1 = x0 + node_w
        d.rounded_rectangle([x0, ny0, x1, ny1], radius=18, fill=WHITE + (255,))
        d.rounded_rectangle([x0 + 2, ny0 + 2, x1 - 2, ny0 + 52], radius=16, fill=tint + (255,))
        d.rectangle([x0 + 2, ny0 + 36, x1 - 2, ny0 + 52], fill=tint + (255,))
        d.rounded_rectangle([x0, ny0, x1, ny1], radius=18, outline=accent + (220,), width=3)
        d.text((x0 + 18, ny0 + 16), tag, font=F_MONO_SM, fill=accent + (255,))
        d.text((x0 + 18, ny0 + 66), title, font=F_CARD_TITLE, fill=INK + (255,))
        ly = ny0 + 110
        for ln in lines:
            d.ellipse([x0 + 18, ly + 8, x0 + 25, ly + 15], fill=accent + (255,))
            d.text((x0 + 34, ly), ln, font=F_SMALL, fill=INK_SOFT + (255,))
            ly += 38

        if idx < len(nodes) - 1:
            _draw_arrow(d, x1 + 6, (ny0 + ny1) // 2, x1 + node_gap - 6, (ny0 + ny1) // 2, DEEP_BLUE, width=4, head=12)

    # ============================================================
    # ROW 3 (y: 1046 -> 1398): TECH STACK | TIMELINE | OUTCOMES
    # ============================================================
    r3_y0, r3_y1 = 1046, 1398

    # Panel 1: Tech Stack Badges (x: 46 -> 902)
    p1 = (46, r3_y0, 902, r3_y1)
    _draw_shadow_card(img, p1, radius=20, accent_top=CYAN)
    _draw_icon(d, "stack", 94, r3_y0 + 52, CYAN, CYAN_TINT)
    d.text((134, r3_y0 + 24), "06 / TECHNOLOGY STACK", font=F_MONO_SM, fill=CYAN + (255,))
    d.text((134, r3_y0 + 48), "Explicit Verified Stack", font=F_CARD_TITLE, fill=INK + (255,))
    d.line([(70, r3_y0 + 92), (878, r3_y0 + 92)], fill=BORDER + (255,), width=2)

    badges = [
        ("Python 3.12", DEEP_BLUE, BLUE_TINT),
        ("Pydantic v2", DEEP_BLUE, BLUE_TINT),
        ("pytest", GREEN, GREEN_TINT),
        ("Amazon Bedrock", PURPLE, PURPLE_TINT),
        ("Qwen3 Coder 30B", PURPLE, PURPLE_TINT),
        ("Nova Pro / Lite", PURPLE, PURPLE_TINT),
        ("CloudFormation", ORANGE, ORANGE_TINT),
        ("Amazon S3 (AES256)", ORANGE, ORANGE_TINT),
        ("DynamoDB (PITR)", ORANGE, ORANGE_TINT),
        ("CloudWatch Logs", ORANGE, ORANGE_TINT),
        ("boto3 / botocore", CYAN, CYAN_TINT),
        ("Streamlit", CYAN, CYAN_TINT),
        ("GitHub", INK, (236, 240, 246)),
    ]
    bx, by = 72, r3_y0 + 112
    max_bx = 876
    for text, fg, bg in badges:
        tw = int(d.textlength(text, font=F_BADGE))
        bw = tw + 34
        if bx + bw > max_bx:
            bx = 72
            by += 54
        d.rounded_rectangle([bx, by, bx + bw, by + 42], radius=12, fill=bg + (255,), outline=fg + (110,), width=2)
        d.text((bx + 17, by + 9), text, font=F_BADGE, fill=fg + (255,))
        bx += bw + 12

    # Panel 2: 4-Week Development Timeline (x: 936 -> 1692)
    p2 = (936, r3_y0, 1692, r3_y1)
    _draw_shadow_card(img, p2, radius=20, accent_top=PURPLE)
    _draw_icon(d, "clock", 984, r3_y0 + 52, PURPLE, PURPLE_TINT)
    d.text((1024, r3_y0 + 24), "07 / DEVELOPMENT TIMELINE", font=F_MONO_SM, fill=PURPLE + (255,))
    d.text((1024, r3_y0 + 48), "4-Week Milestones (M1 -> M4)", font=F_CARD_TITLE, fill=INK + (255,))
    d.line([(960, r3_y0 + 92), (1668, r3_y0 + 92)], fill=BORDER + (255,), width=2)

    phases = [
        ("W1", "Plan & Design", "Scope, v1 repo, KPIs", DEEP_BLUE),
        ("W2", "Core Build", "Migrator, tools, diff", CYAN),
        ("W3", "AWS Deploy", "IaC, S3, DDB, Bedrock", ORANGE),
        ("W4", "Validate", "S1-S6, 80 runs", GREEN),
    ]
    # Horizontal timeline track symmetrically centered inside card (936..1692 -> center 1314)
    ty_line = r3_y0 + 150
    t_centers = [1044, 1224, 1404, 1584]
    d.line([(t_centers[0], ty_line), (t_centers[-1], ty_line)], fill=BORDER + (255,), width=5)
    for idx, (wk, name, desc, col) in enumerate(phases):
        cx = t_centers[idx]
        if idx < len(phases) - 1:
            d.line([(cx + 26, ty_line), (t_centers[idx + 1] - 26, ty_line)], fill=col + (255,), width=5)
        d.ellipse([cx - 28, ty_line - 28, cx + 28, ty_line + 28], fill=col + (255,), outline=WHITE + (255,), width=4)
        ww = d.textlength(wk, font=F_BADGE)
        d.text((cx - ww / 2, ty_line - 12), wk, font=F_BADGE, fill=WHITE + (255,))

        nw = d.textlength(name, font=F_BODY_B)
        d.text((cx - nw / 2, ty_line + 42), name, font=F_BODY_B, fill=INK + (255,))
        dw = d.textlength(desc, font=F_SMALL)
        d.text((cx - dw / 2, ty_line + 72), desc, font=F_SMALL, fill=INK_SOFT + (255,))

    # Future v2 strip inside timeline card (centered cleanly within bounds)
    d.rounded_rectangle([962, r3_y0 + 276, 1666, r3_y1 - 20], radius=12, fill=PURPLE_TINT + (255,), outline=PURPLE + (90,), width=2)
    fut_txt = "FUTURE v2:  Clean-slate C06 rollback  |  CodeBuild & Step Functions  |  SQLAlchemy"
    fut_w = d.textlength(fut_txt, font=F_MONO_SM)
    d.text((1314 - fut_w / 2, r3_y0 + 292), fut_txt, font=F_MONO_SM, fill=PURPLE + (255,))

    # Panel 3: Project Outcomes & Verified Deliverables (x: 1726 -> 2514)
    p3 = (1726, r3_y0, 2514, r3_y1)
    _draw_shadow_card(img, p3, radius=20, accent_top=GREEN)
    _draw_icon(d, "check", 1774, r3_y0 + 52, GREEN, GREEN_TINT)
    d.text((1814, r3_y0 + 24), "08 / PROJECT OUTCOMES", font=F_MONO_SM, fill=GREEN + (255,))
    d.text((1814, r3_y0 + 48), "Verified Deliverables & KPIs", font=F_CARD_TITLE, fill=INK + (255,))
    d.line([(1750, r3_y0 + 92), (2490, r3_y0 + 92)], fill=BORDER + (255,), width=2)

    outcomes = [
        ("Working Migration System", "25/25 pytest passing (S1-S6 + AppTest)"),
        ("7 / 7 KPI Targets Achieved", "100% pass, 1.34s local, 0 unauthorized edits"),
        ("Live AWS Serverless Stack", "eu-north-1 IaC ($0 idle; 80 runs = $0.044)"),
        ("Human Approval Dashboard", "Streamlit UI + 16-slide deck & GitHub code"),
    ]
    oy = r3_y0 + 114
    for title_o, sub_o in outcomes:
        # Crisp green check badge
        d.rounded_rectangle([1754, oy + 2, 1786, oy + 34], radius=8, fill=GREEN + (255,))
        d.line([(1762, oy + 18), (1768, oy + 24), (1779, oy + 11)], fill=WHITE + (255,), width=3)
        d.text((1802, oy - 2), title_o, font=F_BODY_B, fill=INK + (255,))
        d.text((1802, oy + 24), sub_o, font=F_SMALL, fill=INK_SOFT + (255,))
        oy += 58

    OUT_JPG.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT_JPG, "JPEG", quality=96, subsampling=0)
    return OUT_JPG


if __name__ == "__main__":
    out = build_infographic()
    print(f"Generated 2560x1440 DEPI Roadmap Infographic: {out} ({out.stat().st_size} bytes)")
