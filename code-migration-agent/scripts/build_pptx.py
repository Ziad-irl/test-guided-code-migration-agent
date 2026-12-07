"""Generate the 16-slide Swiss Editorial Warm Paper PowerPoint presentation (docs/presentation.pptx).

Also renders crisp 3x-supersampled PNG versions of the 4 bespoke geometric editorial visuals
into docs/visuals/*.png so PowerPoint embeds them reliably across Windows/macOS/LibreOffice.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = REPO_ROOT / "docs"
VISUALS_DIR = DOCS_DIR / "visuals"
OUTPUT_PPTX = DOCS_DIR / "presentation.pptx"
INFOGRAPHIC_PATH = DOCS_DIR / "architecture_infographic.jpg"

# Swiss Editorial Warm Paper Palette
PAPER = RGBColor(0xF5, 0xF2, 0xEB)
PAPER_DEEP = RGBColor(0xEC, 0xE8, 0xDD)
PAPER_LIGHT = RGBColor(0xFA, 0xF8, 0xF3)
INK = RGBColor(0x14, 0x14, 0x13)
INK_SOFT = RGBColor(0x3F, 0x3D, 0x38)
STONE = RGBColor(0x6B, 0x65, 0x5C)
STONE_DARK = RGBColor(0xA6, 0x9F, 0x93)
RULE = RGBColor(0xD6, 0xCF, 0xC2)
RULE_DARK = RGBColor(0x2C, 0x2B, 0x28)
VERMILION = RGBColor(0xD9, 0x4F, 0x2A)
VERMILION_TINT = RGBColor(0xF6, 0xE5, 0xDD)
PINE = RGBColor(0x1B, 0x5E, 0x4B)
PINE_TINT = RGBColor(0xE1, 0xEC, 0xE6)
PINE_BRIGHT = RGBColor(0x4E, 0xB8, 0x97)
DARK_PANEL = RGBColor(0x1E, 0x1D, 0x1B)

# Portable editorial typography (installed by default on Windows/macOS)
FONT_SERIF = "Georgia"
FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"

# RGB tuples for Pillow rendering (pre-blended opaque tints for crisp RGB export)
HEX_PAPER = (0xF5, 0xF2, 0xEB)
HEX_GRID = (0xD8, 0xD2, 0xC5)
HEX_INK = (0x14, 0x14, 0x13)
HEX_INK_SOFT = (0x57, 0x55, 0x50)
HEX_VERM = (0xD9, 0x4F, 0x2A)
HEX_VERM_SOFT = (0xF0, 0xD5, 0xC8)
HEX_PINE = (0x1B, 0x5E, 0x4B)
HEX_PINE_MID = (0x2A, 0x7A, 0x63)
HEX_PINE_SOFT = (0xE1, 0xEC, 0xE6)
HEX_PINE_MUTED = (0x58, 0x89, 0x7A)
HEX_SLATE = (0x47, 0x55, 0x69)


def _cubic_bezier(p0, p1, p2, p3, steps: int = 28):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
        y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def _dashed_line(draw: ImageDraw.ImageDraw, p0, p1, fill, width: int, dash: int = 16, gap: int = 12):
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist <= 0:
        return
    ux, uy = (x1 - x0) / dist, (y1 - y0) / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        draw.line([(x0 + ux * pos, y0 + uy * pos), (x0 + ux * end, y0 + uy * end)], fill=fill, width=width)
        pos += dash + gap


def _rot_rect(cx: float, cy: float, w: float, h: float, deg: float):
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    hw, hh = w / 2.0, h / 2.0
    pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def _render_hero_png(out_path: Path) -> Path:
    s = 3
    w, h = 640 * s, 720 * s
    img = Image.new("RGB", (w, h), HEX_PAPER)
    d = ImageDraw.Draw(img)

    for x in (64, 192, 320, 448, 576):
        d.line([(x * s, 0), (x * s, h)], fill=HEX_GRID, width=s)
    for y in (120, 240, 360, 480, 600):
        d.line([(0, y * s), (w, y * s)], fill=HEX_GRID, width=s)

    # Registration crosshairs
    for cx, cy in ((64, 60), (576, 660)):
        d.line([((cx - 10) * s, cy * s), ((cx + 10) * s, cy * s)], fill=HEX_INK, width=int(1.5 * s))
        d.line([(cx * s, (cy - 10) * s), (cx * s, (cy + 10) * s)], fill=HEX_INK, width=int(1.5 * s))

    # Top fragmented legacy geometry
    ox, oy = 88, 92
    d.polygon(_rot_rect((ox + 56) * s, (oy + 49) * s, 76 * s, 58 * s, -11), fill=HEX_VERM)
    d.polygon(_rot_rect((ox + 160) * s, (oy + 66) * s, 64 * s, 64 * s, 14), outline=HEX_INK, width=int(2.5 * s))
    d.polygon([((ox + x) * s, (oy + y) * s) for x, y in [(240, 18), (312, 48), (268, 108), (214, 82)]], fill=HEX_INK)
    d.polygon(_rot_rect((ox + 384) * s, (oy + 50) * s, 84 * s, 44 * s, -17), fill=HEX_VERM_SOFT, outline=HEX_VERM, width=2 * s)
    _dashed_line(d, ((ox + 60) * s, (oy + 108) * s), ((ox + 176) * s, (oy + 148) * s), HEX_VERM, int(1.6 * s))
    _dashed_line(d, ((ox + 264) * s, (oy + 110) * s), ((ox + 232) * s, (oy + 152) * s), HEX_INK, int(1.6 * s))
    _dashed_line(d, ((ox + 382) * s, (oy + 90) * s), ((ox + 288) * s, (oy + 148) * s), HEX_VERM, int(1.6 * s))

    # Center optical precision caliper / protected test gate
    cx, cy = 320 * s, 355 * s
    r_out, r_mid, r_in = 136 * s, 118 * s, 76 * s
    d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=HEX_PAPER, outline=HEX_INK, width=2 * s)
    d.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid], fill=HEX_PINE_SOFT, outline=HEX_PINE, width=2 * s)
    d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=HEX_PINE)

    d.line([(cx - 175 * s, cy), (cx - r_out, cy)], fill=HEX_INK, width=int(2.5 * s))
    d.line([(cx + r_out, cy), (cx + 175 * s, cy)], fill=HEX_INK, width=int(2.5 * s))
    d.line([(cx, cy - 156 * s), (cx, cy - r_mid)], fill=HEX_VERM, width=int(2.5 * s))
    d.line([(cx, cy + r_mid), (cx, cy + 156 * s)], fill=HEX_PINE, width=int(2.5 * s))

    # Verification checkmark
    d.line(
        [(cx - 28 * s, cy + 2 * s), (cx - 8 * s, cy + 22 * s), (cx + 32 * s, cy - 20 * s)],
        fill=HEX_PAPER,
        width=6 * s,
        joint="curve",
    )
    for dx, dy, col in [(-118, 0, HEX_INK), (118, 0, HEX_INK), (0, -118, HEX_VERM), (0, 118, HEX_PINE)]:
        rr = 6 * s
        d.ellipse([cx + dx * s - rr, cy + dy * s - rr, cx + dx * s + rr, cy + dy * s + rr], fill=col)

    # Bottom aligned v2 architectural modules
    bx, by = 96, 526
    d.rectangle([bx * s, by * s, (bx + 136) * s, (by + 58) * s], fill=HEX_INK)
    d.rectangle([(bx + 156) * s, by * s, (bx + 292) * s, (by + 58) * s], fill=HEX_PINE)
    d.rectangle([(bx + 312) * s, by * s, (bx + 448) * s, (by + 58) * s], fill=HEX_PAPER, outline=HEX_INK, width=int(2.5 * s))
    d.rectangle([bx * s, (by + 76) * s, (bx + 214) * s, (by + 120) * s], fill=HEX_PAPER, outline=HEX_PINE, width=2 * s)
    d.rectangle([(bx + 234) * s, (by + 76) * s, (bx + 448) * s, (by + 120) * s], fill=HEX_VERM)

    for dx, col in [(20, HEX_PAPER), (176, HEX_PAPER), (332, HEX_INK)]:
        rr = 5 * s
        px, py = (bx + dx) * s, (by + 29) * s
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col)
        d.line([(px + 22 * s, py), (px + 92 * s, py)], fill=col, width=2 * s)

    img = img.resize((960, 1080), Image.Resampling.LANCZOS)
    img.convert("RGB").save(out_path, "PNG")
    return out_path


def _render_guardrail_png(out_path: Path) -> Path:
    s = 3
    w, h = 560 * s, 540 * s
    img = Image.new("RGB", (w, h), HEX_PAPER)
    d = ImageDraw.Draw(img)

    for x in (56, 140, 224, 336, 420, 504):
        d.line([(x * s, 0), (x * s, h)], fill=HEX_GRID, width=s)
    for y in (90, 180, 270, 360, 450):
        d.line([(0, y * s), (w, y * s)], fill=HEX_GRID, width=s)

    # Left sealed vault (Pine)
    d.rectangle([44 * s, 56 * s, 248 * s, 484 * s], fill=HEX_PINE_SOFT, outline=HEX_PINE, width=int(2.5 * s))
    d.rectangle([74 * s, 138 * s, 218 * s, 334 * s], fill=HEX_PAPER, outline=HEX_PINE, width=2 * s)
    for y, x2 in [(176, 198), (204, 176), (232, 190), (260, 164)]:
        d.line([(94 * s, y * s), (x2 * s, y * s)], fill=HEX_PINE, width=2 * s)
    d.line([(94 * s, 294 * s), (106 * s, 306 * s), (128 * s, 282 * s)], fill=HEX_PINE, width=3 * s)
    d.line([(142 * s, 296 * s), (196 * s, 296 * s)], fill=HEX_PINE, width=2 * s)

    # Padlock
    px, py = 146 * s, 398 * s
    d.arc([px - 18 * s, py - 42 * s, px + 18 * s, py - 6 * s], 180, 360, fill=HEX_PINE, width=4 * s)
    d.line([(px - 18 * s, py - 24 * s), (px - 18 * s, py - 8 * s)], fill=HEX_PINE, width=4 * s)
    d.line([(px + 18 * s, py - 24 * s), (px + 18 * s, py - 8 * s)], fill=HEX_PINE, width=4 * s)
    d.rectangle([px - 28 * s, py - 8 * s, px + 28 * s, py + 36 * s], fill=HEX_PINE)
    d.ellipse([px - 6 * s, py + 5 * s, px + 6 * s, py + 17 * s], fill=HEX_PAPER)
    d.rectangle([px - 2.5 * s, py + 14 * s, px + 2.5 * s, py + 26 * s], fill=HEX_PAPER)

    # Center barrier wall
    d.rectangle([268 * s, 34 * s, 292 * s, 506 * s], fill=HEX_INK)
    for y in range(68, 440, 50):
        d.line([(268 * s, y * s), (292 * s, (y + 24) * s)], fill=HEX_VERM, width=2 * s)

    # Right isolated sandbox workbench
    _dashed_line(d, (312 * s, 56 * s), (516 * s, 56 * s), HEX_INK, 2 * s)
    _dashed_line(d, (516 * s, 56 * s), (516 * s, 484 * s), HEX_INK, 2 * s)
    _dashed_line(d, (516 * s, 484 * s), (312 * s, 484 * s), HEX_INK, 2 * s)
    _dashed_line(d, (312 * s, 484 * s), (312 * s, 56 * s), HEX_INK, 2 * s)

    d.rectangle([342 * s, 138 * s, 486 * s, 220 * s], fill=HEX_INK)
    d.line([(362 * s, 168 * s), (454 * s, 168 * s)], fill=HEX_PAPER, width=int(2.5 * s))
    d.line([(362 * s, 190 * s), (428 * s, 190 * s)], fill=HEX_VERM, width=3 * s)

    d.rectangle([342 * s, 246 * s, 486 * s, 328 * s], fill=HEX_PAPER, outline=HEX_INK, width=int(2.5 * s))
    d.line([(362 * s, 276 * s), (460 * s, 276 * s)], fill=HEX_INK, width=int(2.5 * s))
    d.line([(362 * s, 298 * s), (438 * s, 298 * s)], fill=HEX_PINE, width=3 * s)

    # Blocked X and arrow
    d.line([(356 * s, 392 * s), (302 * s, 392 * s)], fill=HEX_VERM, width=int(3.5 * s))
    d.line([(298 * s, 378 * s), (314 * s, 406 * s)], fill=HEX_VERM, width=int(3.5 * s))
    d.line([(314 * s, 378 * s), (298 * s, 406 * s)], fill=HEX_VERM, width=int(3.5 * s))

    # Mechanical drafting arm
    d.line([(468 * s, 432 * s), (418 * s, 378 * s)], fill=HEX_INK, width=5 * s)
    d.line([(418 * s, 378 * s), (430 * s, 332 * s)], fill=HEX_INK, width=int(3.5 * s))
    d.ellipse([454 * s, 418 * s, 482 * s, 446 * s], fill=HEX_VERM)
    d.ellipse([411 * s, 371 * s, 425 * s, 385 * s], fill=HEX_INK)

    img = img.resize((840, 810), Image.Resampling.LANCZOS)
    img.convert("RGB").save(out_path, "PNG")
    return out_path


def _render_hybrid_png(out_path: Path) -> Path:
    s = 3
    w, h = 600 * s, 460 * s
    img = Image.new("RGB", (w, h), HEX_PAPER)
    d = ImageDraw.Draw(img)

    for x in (60, 180, 300, 420, 540):
        d.line([(x * s, 0), (x * s, h)], fill=HEX_GRID, width=s)
    for y in (92, 230, 368):
        d.line([(0, y * s), (w, y * s)], fill=HEX_GRID, width=s)

    # Fast deterministic track
    d.line([(40 * s, 312 * s), (548 * s, 312 * s)], fill=HEX_PINE, width=6 * s)
    for x, col in [(64, HEX_PINE), (118, HEX_PINE_MUTED), (332, HEX_PINE), (386, HEX_PINE_MUTED)]:
        d.rectangle([x * s, 294 * s, (x + 36) * s, 330 * s], fill=col)

    # Upper escalation conduit (smooth cubic Bezier curves matching SVG)
    left_arc = _cubic_bezier((206, 294), (206, 168), (232, 132), (314, 132), steps=28)
    right_arc = _cubic_bezier((428, 132), (474, 132), (492, 162), (492, 294), steps=28)
    pts_up = left_arc + right_arc
    d.line([(x * s, y * s) for x, y in pts_up], fill=HEX_VERM, width=4 * s, joint="curve")

    # Diverter switch
    d.ellipse([(206 - 18) * s, (312 - 18) * s, (206 + 18) * s, (312 + 18) * s], fill=HEX_PAPER, outline=HEX_INK, width=4 * s)
    d.ellipse([(206 - 6) * s, (312 - 6) * s, (206 + 6) * s, (312 + 6) * s], fill=HEX_VERM)

    # Neural prism
    px, py = 346 * s, 132 * s
    d.polygon([(px, py - 64 * s), (px + 62 * s, py), (px, py + 64 * s), (px - 62 * s, py)], fill=HEX_VERM_SOFT, outline=HEX_VERM, width=3 * s)
    d.polygon([(px, py - 38 * s), (px + 38 * s, py), (px, py + 38 * s), (px - 38 * s, py)], fill=HEX_INK)
    d.line([(px - 62 * s, py), (px + 62 * s, py)], fill=HEX_VERM, width=int(1.6 * s))
    d.line([(px, py - 64 * s), (px, py + 64 * s)], fill=HEX_VERM, width=int(1.6 * s))
    d.ellipse([px - 10 * s, py - 10 * s, px + 10 * s, py + 10 * s], fill=HEX_PAPER)

    # Feedback return arc (smooth dashed cubic Bezier)
    ret_arc = _cubic_bezier((440, 162), (440, 226), (396, 244), (346, 244), steps=14) + _cubic_bezier(
        (346, 244), (296, 244), (260, 226), (260, 174), steps=14
    )
    for i in range(0, len(ret_arc) - 1, 2):
        d.line([(ret_arc[i][0] * s, ret_arc[i][1] * s), (ret_arc[i + 1][0] * s, ret_arc[i + 1][1] * s)], fill=HEX_INK, width=int(2.4 * s))
    d.polygon([(260 * s, 160 * s), (253 * s, 176 * s), (267 * s, 176 * s)], fill=HEX_INK)

    # Verified pass aperture
    ax, ay = 512 * s, 312 * s
    d.ellipse([ax - 54 * s, ay - 54 * s, ax + 54 * s, ay + 54 * s], outline=HEX_INK, width=2 * s)
    d.ellipse([ax - 44 * s, ay - 44 * s, ax + 44 * s, ay + 44 * s], fill=HEX_PINE)
    d.line([(ax - 16 * s, ay + 2 * s), (ax - 4 * s, ay + 14 * s), (ax + 18 * s, ay - 12 * s)], fill=HEX_PAPER, width=5 * s)

    img = img.resize((900, 690), Image.Resampling.LANCZOS)
    img.convert("RGB").save(out_path, "PNG")
    return out_path


def _render_aws_cloud_png(out_path: Path) -> Path:
    s = 3
    w, h = 560 * s, 520 * s
    img = Image.new("RGB", (w, h), HEX_PAPER)
    d = ImageDraw.Draw(img)

    for y in (130, 260, 390):
        d.line([(0, y * s), (w, y * s)], fill=HEX_GRID, width=s)
    for x in (140, 280, 420):
        d.line([(x * s, 0), (x * s, h)], fill=HEX_GRID, width=s)

    # Constellation conduits
    _dashed_line(d, (168 * s, 156 * s), (388 * s, 156 * s), HEX_INK, 2 * s)
    d.line([(168 * s, 156 * s), (168 * s, 366 * s)], fill=HEX_PINE, width=int(2.5 * s))
    d.line([(388 * s, 156 * s), (388 * s, 366 * s)], fill=HEX_VERM, width=int(2.5 * s))
    d.line([(168 * s, 366 * s), (388 * s, 366 * s)], fill=HEX_INK, width=2 * s)
    d.line([(168 * s, 156 * s), (388 * s, 366 * s)], fill=HEX_GRID, width=int(1.6 * s))

    # Module 1: S3 silo (Pine)
    mx, my = 168 * s, 156 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_PAPER, outline=HEX_PINE, width=2 * s)
    d.rectangle([mx - 40 * s, my - 26 * s, mx + 40 * s, my + 26 * s], fill=HEX_PINE)
    d.ellipse([mx - 40 * s, my + 12 * s, mx + 40 * s, my + 40 * s], fill=HEX_PINE)
    d.ellipse([mx - 40 * s, my - 40 * s, mx + 40 * s, my - 12 * s], fill=HEX_PINE_MID, outline=HEX_PAPER, width=2 * s)
    d.line([(mx - 22 * s, my + 8 * s), (mx + 22 * s, my + 8 * s)], fill=HEX_PAPER, width=2 * s)

    # Module 2: Bedrock prism (Vermilion)
    mx, my = 388 * s, 156 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_PAPER, outline=HEX_VERM, width=2 * s)
    d.polygon([(mx, my - 46 * s), (mx + 46 * s, my), (mx, my + 46 * s), (mx - 46 * s, my)], fill=HEX_VERM)
    d.polygon([(mx, my - 24 * s), (mx + 24 * s, my), (mx, my + 24 * s), (mx - 24 * s, my)], fill=HEX_PAPER)
    d.ellipse([mx - 7 * s, my - 7 * s, mx + 7 * s, my + 7 * s], fill=HEX_INK)

    # Module 3: DynamoDB stacked ledger (Charcoal)
    mx, my = 168 * s, 366 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_PAPER, outline=HEX_INK, width=2 * s)
    for dy, col in [(-36, HEX_INK), (-9, HEX_INK_SOFT), (18, HEX_PINE)]:
        d.rectangle([mx - 44 * s, my + dy * s, mx + 44 * s, my + (dy + 18) * s], fill=col)
        d.ellipse([mx - 31 * s, my + (dy + 6) * s, mx - 25 * s, my + (dy + 12) * s], fill=HEX_PAPER)

    # Module 4: CloudWatch oscilloscope (Dark)
    mx, my = 388 * s, 366 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_INK)
    d.line([(mx - 54 * s, my), (mx + 54 * s, my)], fill=HEX_SLATE, width=s)
    wave = [(-52, 18), (-32, 18), (-20, -24), (-6, 28), (10, -32), (24, 10), (38, -8), (52, -8)]
    d.line([(mx + x * s, my + y * s) for x, y in wave], fill=HEX_VERM, width=int(3.5 * s))
    d.ellipse([mx + 47 * s, my - 13 * s, mx + 57 * s, my - 3 * s], fill=HEX_PAPER)

    # Center CloudFormation Nexus
    nx, ny = 278 * s, 261 * s
    d.ellipse([nx - 24 * s, ny - 24 * s, nx + 24 * s, ny + 24 * s], fill=HEX_INK)
    d.ellipse([nx - 10 * s, ny - 10 * s, nx + 10 * s, ny + 10 * s], fill=HEX_VERM)

    img = img.resize((840, 780), Image.Resampling.LANCZOS)
    img.convert("RGB").save(out_path, "PNG")
    return out_path


def render_all_visuals() -> dict[str, Path]:
    VISUALS_DIR.mkdir(parents=True, exist_ok=True)
    return {
        "hero": _render_hero_png(VISUALS_DIR / "hero_editorial.png"),
        "guardrail": _render_guardrail_png(VISUALS_DIR / "guardrail_editorial.png"),
        "hybrid": _render_hybrid_png(VISUALS_DIR / "hybrid_editorial.png"),
        "aws_cloud": _render_aws_cloud_png(VISUALS_DIR / "aws_cloud_editorial.png"),
    }


# ---------- Slide Drawing Primitives (Swiss Editorial Warm Paper) ----------

def set_slide_bg(slide, color=PAPER):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, border_pt=0.75):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    if fill_color is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def add_hairline(slide, left, top, width, color=RULE, height=0.015):
    return add_rect(slide, left, top, width, height, color)


def add_text(
    slide,
    left,
    top,
    width,
    height,
    text: str,
    font_name=FONT_SANS,
    size=12,
    color=INK,
    bold=False,
    italic=False,
    align=PP_ALIGN.LEFT,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def add_editorial_header(slide, kicker: str, title_prefix: str, title_emphasis: str, slide_num: int, total: int = 16, dark: bool = False):
    set_slide_bg(slide, INK if dark else PAPER)
    ink_main = PAPER if dark else INK
    rule_col = RULE_DARK if dark else RULE
    foot_col = STONE_DARK if dark else STONE

    # Subtle 3pt top vermilion marker bar on left margin
    add_rect(slide, 0.65, 0.34, 0.36, 0.045, VERMILION)
    add_text(slide, 1.12, 0.25, 9.5, 0.28, kicker.upper(), font_name=FONT_MONO, size=9.5, color=VERMILION, bold=True)

    # Editorial serif headline with italicized vermilion phrase
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.56), Inches(12.0), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    if title_prefix:
        r1 = p.add_run()
        r1.text = title_prefix
        r1.font.name = FONT_SERIF
        r1.font.size = Pt(28)
        r1.font.color.rgb = ink_main
    if title_emphasis:
        r2 = p.add_run()
        r2.text = title_emphasis
        r2.font.name = FONT_SERIF
        r2.font.size = Pt(28)
        r2.font.italic = True
        r2.font.color.rgb = VERMILION

    add_hairline(slide, 0.65, 1.32, 12.03, color=rule_col)

    # Editorial footer
    add_hairline(slide, 0.65, 7.02, 12.03, color=rule_col)
    add_text(
        slide,
        0.65,
        7.08,
        9.5,
        0.28,
        "TEST-GUIDED CODE MIGRATION AGENT  /  DEPI AWS MLENG CAPSTONE  /  NHA-5-140",
        font_name=FONT_MONO,
        size=8.5,
        color=foot_col,
    )
    add_text(
        slide,
        11.2,
        7.08,
        1.48,
        0.28,
        f"{slide_num:02d} / {total:02d}",
        font_name=FONT_MONO,
        size=9,
        color=VERMILION if dark else foot_col,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )


def add_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def add_editorial_block(
    slide,
    left,
    top,
    width,
    height,
    tag: str,
    title: str,
    bullets: list[str],
    accent=VERMILION,
    dark=False,
    tint_bg=None,
    title_size=14,
    body_size=10.8,
):
    if tint_bg is not None:
        add_rect(slide, left, top, width, height, tint_bg)
    # Left Swiss vertical accent rule (no rounded boxes)
    add_rect(slide, left, top, 0.055, height, accent)

    ink_main = PAPER if dark else INK
    ink_body = STONE_DARK if dark else INK_SOFT

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.04), Inches(width - 0.24), Inches(height - 0.08))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    if tag:
        pt = tf.paragraphs[0]
        pt.space_after = Pt(2)
        rt = pt.add_run()
        rt.text = tag.upper()
        rt.font.name = FONT_MONO
        rt.font.size = Pt(8.5)
        rt.font.bold = True
        rt.font.color.rgb = accent
        p0 = tf.add_paragraph()
    else:
        p0 = tf.paragraphs[0]

    p0.space_after = Pt(6)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT_SERIF
    r0.font.size = Pt(title_size)
    r0.font.bold = False
    r0.font.color.rgb = ink_main

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        r_dash = p.add_run()
        r_dash.text = "--  "
        r_dash.font.name = FONT_MONO
        r_dash.font.size = Pt(body_size - 1)
        r_dash.font.color.rgb = accent
        r = p.add_run()
        r.text = b
        r.font.name = FONT_SANS
        r.font.size = Pt(body_size)
        r.font.color.rgb = ink_body


def add_ledger_table(
    slide,
    left,
    top,
    width,
    height,
    headers: list[str],
    rows: list[list[str]],
    col_widths=None,
    highlight_rows=None,
    dark=False,
    font_size=10.0,
):
    highlight_rows = set(highlight_rows or [])
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    hdr_bg = VERMILION if dark else INK
    hdr_fg = PAPER
    even_bg = DARK_PANEL if dark else PAPER_LIGHT
    odd_bg = INK if dark else PAPER
    hl_bg = PINE if dark else PINE_TINT

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = hdr_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h.upper()
        r.font.name = FONT_MONO
        r.font.size = Pt(font_size - 0.8)
        r.font.bold = True
        r.font.color.rgb = hdr_fg

    for r_idx, row in enumerate(rows):
        is_hl = r_idx in highlight_rows
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = hl_bg if is_hl else (even_bg if r_idx % 2 == 0 else odd_bg)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = FONT_MONO if (c_idx == 0 or val in ("PASS", "MET", "25 / 25")) else FONT_SANS
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or (c_idx == 0) or (val in ("PASS", "MET", "25 / 25"))
            if val in ("PASS", "MET", "25 / 25"):
                r.font.color.rgb = PAPER if dark else PINE
            elif dark:
                r.font.color.rgb = PAPER if (is_hl or c_idx == 0) else STONE_DARK
            else:
                r.font.color.rgb = INK if (is_hl or c_idx == 0) else INK_SOFT


def add_code_plate(slide, left, top, width, height, code: str, title: str = "", font_size=9.5, dark_slide=False):
    panel_bg = DARK_PANEL if dark_slide else INK
    border_col = RULE_DARK if dark_slide else None
    add_rect(slide, left, top, width, height, panel_bg, border_color=border_col, border_pt=1.0)
    add_rect(slide, left, top, width, 0.045, VERMILION)

    top_offset = 0.14
    if title:
        add_text(slide, left + 0.18, top + 0.12, width - 0.36, 0.25, title.upper(), font_name=FONT_MONO, size=8.5, color=STONE_DARK, bold=True)
        add_hairline(slide, left + 0.18, top + 0.38, width - 0.36, color=RULE_DARK)
        top_offset = 0.46

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + top_offset), Inches(width - 0.36), Inches(height - top_offset - 0.12))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    for idx, line in enumerate(code.splitlines()):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.name = FONT_MONO
        r.font.size = Pt(font_size)
        if line.startswith("+") and not line.startswith("+++"):
            r.font.color.rgb = PINE_BRIGHT
        elif line.startswith("-") and not line.startswith("---"):
            r.font.color.rgb = VERMILION
        elif line.startswith("#") or line.startswith("@@"):
            r.font.color.rgb = STONE_DARK
        elif line.startswith("[OK]"):
            r.font.color.rgb = PINE_BRIGHT
        else:
            r.font.color.rgb = PAPER


def build_deck() -> Path:
    visuals = render_all_visuals()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------- SLIDE 1: EDITORIAL COVER ----------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, PAPER)
    add_rect(s1, 0, 0, 13.333, 0.07, VERMILION)

    # Right-side bespoke geometric editorial poster
    s1.shapes.add_picture(str(visuals["hero"]), Inches(8.15), Inches(0.45), width=Inches(4.65))

    # Left column editorial typography
    add_text(s1, 0.65, 0.55, 7.2, 0.3, "DEPI AWS MLENG CAPSTONE  /  PROJECT 11 (NHA-5-140)", font_name=FONT_MONO, size=9.5, color=VERMILION, bold=True)
    add_hairline(s1, 0.65, 0.9, 7.1, color=RULE)

    tb1 = s1.shapes.add_textbox(Inches(0.65), Inches(1.15), Inches(7.2), Inches(2.2))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    r1a = p1.add_run()
    r1a.text = "Test-Guided\n"
    r1a.font.name = FONT_SERIF
    r1a.font.size = Pt(48)
    r1a.font.color.rgb = INK
    r1b = p1.add_run()
    r1b.text = "Code Migration"
    r1b.font.name = FONT_SERIF
    r1b.font.size = Pt(48)
    r1b.font.italic = True
    r1b.font.color.rgb = VERMILION
    r1c = p1.add_run()
    r1c.text = " Agent"
    r1c.font.name = FONT_SERIF
    r1c.font.size = Pt(48)
    r1c.font.color.rgb = INK

    add_text(
        s1,
        0.65,
        3.35,
        7.1,
        1.1,
        "From user stories to live AWS CloudFormation deployment and multi-model Bedrock verification: controlled Pydantic v1 -> v2 refactoring with read-only protected tests and human approval.",
        font_name=FONT_SANS,
        size=13.5,
        color=INK_SOFT,
    )

    add_hairline(s1, 0.65, 4.65, 7.1, color=INK, height=0.02)
    cover_stats = [
        ("100%", "Hybrid Pass (8/8)", PINE),
        ("$0.0016", "8-Repo Bedrock Cost", VERMILION),
        ("25 / 25", "Automated Tests", INK),
        ("7 / 7", "KPI Targets Met", PINE),
    ]
    for i, (num, lbl, col) in enumerate(cover_stats):
        x = 0.65 + i * 1.82
        add_text(s1, x, 4.82, 1.72, 0.55, num, font_name=FONT_SERIF, size=26, color=col)
        add_text(s1, x, 5.38, 1.72, 0.4, lbl.upper(), font_name=FONT_MONO, size=8, color=STONE)

    add_hairline(s1, 0.65, 6.45, 7.1, color=RULE)
    add_text(
        s1,
        0.65,
        6.58,
        7.3,
        0.5,
        "Omar (Python Dev)  |  Eman & Ziad (AWS Eng)  |  Mohamed (QA & Testing)\nLive Stack: eu-north-1  |  github.com/nhahub/NHA-5-140",
        font_name=FONT_MONO,
        size=9,
        color=STONE,
    )
    add_notes(s1, "Welcome the committee. Introduce Project 11: our end-to-end Test-Guided Code Migration Agent covering user stories, 4-week plan, safety guardrails, live CloudFormation deployment in eu-north-1, automated S1-S6 testing, and a live 3-model Amazon Bedrock ablation study.")

    # ---------- SLIDE 2: PROBLEM STATEMENT (FULL-BLEED DARK CONTRAST) ----------
    s2 = prs.slides.add_slide(blank)
    add_editorial_header(s2, "01 / Problem Statement", "Why Migrations Fail -- And Why ", "Unconstrained AI Isn't Safe", 2, dark=True)

    add_editorial_block(
        s2, 0.65, 1.65, 5.8, 4.95,
        "Risk Surface", "Failure Modes in Manual & Naive LLM Upgrades",
        [
            "Silent Runtime Regressions: Breaking APIs (@root_validator, Field(regex=...), orm_mode) slip past syntax linting and crash in production.",
            "Test-Cheating Agents: Unconstrained coding agents routinely weaken or delete failing assertions inside tests/ to fabricate green builds.",
            "Zero Auditability: Ad-hoc local edits lack unified diffs, cryptographic source preservation proofs, and cloud telemetry.",
            "Wasteful LLM Spend: Routing trivial method renames (.dict() -> .model_dump()) to flagship models inflates token bills and latency.",
        ],
        accent=VERMILION, dark=True, title_size=18, body_size=11.5,
    )
    add_editorial_block(
        s2, 6.85, 1.65, 5.83, 4.95,
        "Engineering Mandate (Document 1)", "Four Non-Negotiable System Objectives",
        [
            "End-to-End Traceable Pipeline: Request -> isolated patch -> protected pytest evidence -> encrypted AWS report -> human approval.",
            "100% Original Source Preservation: Operate exclusively on isolated workspace copies; verify pre/post SHA-256 directory hashes.",
            "Hybrid Cost-Optimal Repair: Resolve standard patterns deterministically at $0.00; escalate to Amazon Bedrock only on hard failures.",
            "Scientific MLENG Rigor: Benchmark 3 live Bedrock models across 4 strategies and verify all 7 KPI Register targets.",
        ],
        accent=PINE_BRIGHT, dark=True, title_size=18, body_size=11.5,
    )
    add_notes(s2, "Frame why naive LLM agents aren't production-safe for migrations and how our 4 objectives directly address each risk.")

    # ---------- SLIDE 3: USER STORIES ----------
    s3 = prs.slides.add_slide(blank)
    add_editorial_header(s3, "02 / Requirements Engineering", "User Stories & Acceptance Criteria ", "Mapped to Code", 3)

    stories = [
        ("US-01 / Backend Python Developer", "Safe Automated Upgrades", [
            "Upgrade legacy Pydantic v1 repos in an isolated copy of src/ without touching original files.",
            "Acceptance: 100% SHA-256 preservation; Stage 1 rules at $0.00; Bedrock fallback <= 3 attempts.",
            "Verified in: main.py, code_migrator.py, repair_engine.py (Scenarios S1 & S2).",
        ], INK),
        ("US-02 / Tech Lead & Human Reviewer", "Evidence-Backed Approval Gate", [
            "Inspect unified diff, pytest pass rate, and protected-test integrity before clicking Approve or Reject.",
            "Acceptance: tests/ read-only; Approve disabled on failures; decisions persisted to DynamoDB.",
            "Verified in: reviewer_dashboard.py, tools.py, diff_manager.py (Scenarios S3 & S6).",
        ], PINE),
        ("US-03 / AWS Cloud & MLOps Engineer", "Reproducible Serverless IaC", [
            "Provision CloudFormation stack in eu-north-1 with private encrypted S3, DynamoDB & CloudWatch.",
            "Acceptance: 4/4 S3 public blocks + AES256 + TLS; bounded outage retries; zero committed secrets.",
            "Verified in: infrastructure.yaml, aws_storage.py, verify_live_stack.py (Scenarios S5 & S6).",
        ], VERMILION),
        ("US-04 / QA & MLENG Evaluator", "Multi-Model Empirical Benchmarking", [
            "Compare deterministic rules vs zero-shot, test-guided, and hybrid Bedrock models across difficulty tiers.",
            "Acceptance: 8-case suite; local vs LLM latency split; JSON/Markdown KPI reports & charts.",
            "Verified in: benchmark/cases.py, benchmark/evaluate.py, tests/ (25/25 pytest passing).",
        ], STONE),
    ]
    positions = [(0.65, 1.55), (6.85, 1.55), (0.65, 4.25), (6.85, 4.25)]
    for (x, y), (tag, title, bullets, acc) in zip(positions, stories):
        add_editorial_block(s3, x, y, 5.83, 2.45, tag, title, bullets, accent=acc, tint_bg=PAPER_LIGHT, title_size=15, body_size=10.6)
    add_notes(s3, "Walk through end-to-end requirements traceability from 4 stakeholder user stories to concrete Python modules and validation scenarios.")

    # ---------- SLIDE 4: SCOPE & 4-WEEK PLAN ----------
    s4 = prs.slides.add_slide(blank)
    add_editorial_header(s4, "03 / Delivery Plan & Scope (Docs 1 & 2)", "4-Week Execution Roadmap & ", "Safety Boundaries", 4)

    weeks = [
        ("WEEK 01 / M1", "Plan & Design", ["Finalize Pydantic v1 sample repo & scope", "Draft 5-stage workflow & AWS topology", "Define S1-S6 scenarios, risks & KPI targets"], INK),
        ("WEEK 02 / M2", "Core Build", ["RepositoryReader, Planner & CodeMigrator", "Constrained tools & isolated TestRunner", "Unified DiffManager & SHA-256 verification"], PINE),
        ("WEEK 03 / M3", "AWS Integration", ["CloudFormation IaC in eu-north-1", "S3 (AES256), DynamoDB & CloudWatch Logs", "Bedrock Converse API, retries & timeouts"], VERMILION),
        ("WEEK 04 / M4", "Validate & Demo", ["Execute full S1-S6 + AppTest (25 pass)", "Run 80 live Bedrock ablation experiments", "Verify 7/7 KPIs & build interactive demo"], PINE),
    ]
    for i, (wk, title, items, acc) in enumerate(weeks):
        add_editorial_block(s4, 0.65 + i * 3.07, 1.55, 2.85, 2.75, wk, title, items, accent=acc, tint_bg=PAPER_LIGHT, title_size=14, body_size=10.2)

    add_hairline(s4, 0.65, 4.48, 12.03, color=RULE)
    add_editorial_block(
        s4, 0.65, 4.65, 5.83, 2.1,
        "In Scope -- Delivered & Verified", "Production-Grade Capstone Capabilities",
        [
            "Python repositories, strict path allowlists, unified .patch diff, isolated pytest execution, structured JSON telemetry.",
            "Streamlit Human Approval Gate, CloudFormation S3 + DynamoDB + CloudWatch + Bedrock in eu-north-1, 8-case MLENG benchmark.",
        ],
        accent=PINE, tint_bg=PINE_TINT, title_size=14, body_size=10.5,
    )
    add_editorial_block(
        s4, 6.85, 4.65, 5.83, 2.1,
        "Explicitly Out of Scope -- Safety Boundary", "Hard Guardrails Against Autonomous Risk",
        [
            "Automatic production deployment, unrestricted repository/shell writes, or modifying protected tests/.",
            "Committing AWS secrets/credentials or accepting AI patches without passing pytest & human review.",
        ],
        accent=VERMILION, tint_bg=VERMILION_TINT, title_size=14, body_size=10.5,
    )
    add_notes(s4, "Highlight disciplined 4-week milestone delivery and strict safety scope boundaries.")

    # ---------- SLIDE 5: DEPI ROADMAP INFOGRAPHIC & ARCHITECTURE ----------
    s5 = prs.slides.add_slide(blank)
    add_editorial_header(s5, "04 / System Architecture & DEPI Roadmap", "DEPI Roadmap Infographic & ", "End-to-End Architecture", 5)
    if INFOGRAPHIC_PATH.exists():
        s5.shapes.add_picture(str(INFOGRAPHIC_PATH), Inches(1.42), Inches(1.44), width=Inches(10.48))
    add_notes(s5, "Walk through the 16:9 DEPI AWS Machine Learning Engineer Roadmap Infographic covering Problem, Solution, 4-Layer Guardrails, Bedrock Ablation, Layered Architecture, Tech Stack, 4-Week Timeline, and Verified Outcomes.")

    # ---------- SLIDE 6: CODEBASE WALKTHROUGH ----------
    s6 = prs.slides.add_slide(blank)
    add_editorial_header(s6, "05 / Software Design", "End-to-End Codebase Walkthrough: ", "Data & Control Flow", 6)
    add_ledger_table(
        s6, 0.65, 1.5, 12.03, 5.3,
        ["Module Path", "Core Class", "Responsibility in Execution Flow"],
        [
            ["config/settings.py", "Settings", "Loads .env (profile, eu-north-1, S3 bucket, DynamoDB table, Bedrock model ID, timeouts)."],
            ["engine/repository_reader.py", "RepositoryReader", "Scans repo safely (ignores .git/venv, blocks symlinks & >1MB files), tags tests/ protected."],
            ["agent/planner.py", "MigrationPlanner", "Detects Pydantic v1 patterns (Config, orm_mode, @validator, @root_validator, .dict(), .parse_obj())."],
            ["engine/code_migrator.py", "CodeMigrator", "Stage 1 deterministic engine: token-safe method renames + structural decorator/ConfigDict rewrites."],
            ["agent/migration_agent.py", "CodeMigrationAgent", "Stage 2 Bedrock Converse API client (adaptive retry, maxTokens=2048) + patch parser + KPIs."],
            ["engine/test_runner + repair_engine", "TestRunner & RepairEngine", "Runs isolated pytest with timeout & PYTHONPATH, snapshots tests/ to stop cheating, bounds retries."],
            ["engine/diff_manager.py", "DiffManager", "Generates unified .patch across added/modified/deleted files & verifies SHA-256 preservation."],
            ["aws/aws_storage + dashboard", "AWSMigrationStore & UI", "Uploads private AES256 S3 artifacts, syncs DynamoDB approvals, logs JSON to CloudWatch."],
        ],
        col_widths=[3.15, 2.35, 6.53], font_size=9.8,
    )
    add_notes(s6, "Explain how every responsibility is modularized and unit-tested rather than crammed into a single script.")

    # ---------- SLIDE 7: 4-LAYER GUARDRAILS + EDITORIAL VISUAL ----------
    s7 = prs.slides.add_slide(blank)
    add_editorial_header(s7, "06 / Safety-First Agentic Engineering", "4-Layer Defense-in-Depth: ", "Zero Trust for AI Patches", 7)

    s7.shapes.add_picture(str(visuals["guardrail"]), Inches(0.65), Inches(1.6), width=Inches(4.35))
    add_text(s7, 0.65, 6.02, 4.35, 0.6, "FIG 02 / Sealed read-only test vault (pine) physically isolated from editable src/ sandbox (charcoal/vermilion).", font_name=FONT_MONO, size=8.5, color=STONE)

    layers = [
        ("Layer 01 / agent/tools.py", "Path Allowlist & Traversal Block", ["Canonicalizes paths; blocks ../ traversal (ToolPermissionError). Writes restricted solely to src/; hard deny on tests/."], PINE),
        ("Layer 02 / engine/repair_engine.py", "Protected Test Snapshots", ["Snapshots all workspace/tests/ files before execution and re-verifies hashes after every repair callback (ProtectedFileViolationError)."], INK),
        ("Layer 03 / engine/diff_manager.py", "Cryptographic Source Preservation", ["Computes pre/post SHA-256 hashes of original repo -- guaranteeing 100% Source Preservation even on rejected patches (S2)."], VERMILION),
        ("Layer 04 / runner & aws_storage", "Bounded Retries & Honest Failure", ["max_attempts=3 halts retry loops; subprocess timeout stops hung tests (S4); AWS outages raise AWSStorageError (S5)."], STONE),
    ]
    for idx, (tag, title, bullets, acc) in enumerate(layers):
        add_editorial_block(s7, 5.25, 1.55 + idx * 1.32, 7.43, 1.18, tag, title, bullets, accent=acc, tint_bg=PAPER_LIGHT, title_size=13, body_size=10.2)
    add_notes(s7, "Walk judges through our 4 independent defense-in-depth safety layers illustrated on the left.")

    # ---------- SLIDE 8: HYBRID ENGINE + EDITORIAL VISUAL ----------
    s8 = prs.slides.add_slide(blank)
    add_editorial_header(s8, "07 / Hybrid Agentic Architecture", "Two-Stage Hybrid Engine: ", "Deterministic Core + Bedrock Fallback", 8)

    s8.shapes.add_picture(str(visuals["hybrid"]), Inches(0.65), Inches(1.55), width=Inches(5.45))
    add_text(s8, 0.65, 5.82, 5.45, 0.55, "FIG 03 / Fast $0.00 deterministic rail handles 62.5% of repositories directly; failing cases divert upward to Amazon Bedrock + pytest feedback loop.", font_name=FONT_MONO, size=8.5, color=STONE)

    add_editorial_block(
        s8, 6.35, 1.55, 6.33, 1.55,
        "Stage 01 / $0.00 Local", "Deterministic AST & Token Engine",
        [
            "Python tokenize-safe method renames ignore comments & string literals.",
            "Solves 100% of Easy & Medium repos (5/8) in ~1.3s with zero LLM tokens.",
        ],
        accent=PINE, tint_bg=PINE_TINT, title_size=14, body_size=10.5,
    )
    add_editorial_block(
        s8, 6.35, 3.25, 6.33, 1.55,
        "Gate / Isolated Verification", "Pytest Feedback Diverter",
        [
            "Runs isolated pytest -q; passing runs exit immediately with $0 Bedrock spend.",
            "Failures extract exact pytest tracebacks and escalate to Stage 2.",
        ],
        accent=INK, tint_bg=PAPER_LIGHT, title_size=14, body_size=10.5,
    )
    add_editorial_block(
        s8, 6.35, 4.95, 6.33, 1.75,
        "Stage 02 / Amazon Bedrock Converse", "Test-Guided LLM Repair (Max 3 Attempts)",
        [
            "Unified bedrock-runtime.converse() across Nova Lite, Nova Pro & Qwen3 Coder.",
            "Cuts Bedrock spend by 55% to 88% while achieving 100% pass rate ($0.0016 / 8 repos).",
        ],
        accent=VERMILION, tint_bg=VERMILION_TINT, title_size=14, body_size=10.5,
    )
    add_notes(s8, "Explain the cost-quality advantage of combining deterministic rules with test-guided Amazon Bedrock escalation.")

    # ---------- SLIDE 9: AWS CLOUDFORMATION DEPLOYMENT (FULL-BLEED DARK CONTRAST) ----------
    s9 = prs.slides.add_slide(blank)
    add_editorial_header(s9, "08 / AWS Infrastructure as Code", "Reproducible CloudFormation Deployment ", "to eu-north-1", 9, dark=True)

    add_editorial_block(
        s9, 0.65, 1.6, 5.45, 5.1,
        "4-Step Deployment Runbook", "Zero-Secret Serverless Provisioning",
        [
            "1. Non-Root Auth: Dedicated IAM user (ziad-dev) via short-lived aws login OAuth tokens (12h validity, zero static keys committed).",
            "2. Pre-Deploy Validation: aws cloudformation validate-template checks aws/infrastructure.yaml (4.7 KB) before any cloud mutation.",
            "3. Serverless Stack (~39s): Provisions private encrypted S3 bucket (4/4 public blocks + TLS policy), DynamoDB PAY_PER_REQUEST + PITR, and 14-day CloudWatch Logs.",
            "4. Live Smoke Verification: Runs live --live-aws S1/S2 migrations + aws/verify_live_stack.py to prove S3, DynamoDB approval sync, CloudWatch & Bedrock.",
        ],
        accent=VERMILION, dark=True, title_size=16, body_size=11.0,
    )
    add_code_plate(
        s9, 6.35, 1.6, 6.33, 5.1,
        """# 1. Authenticate non-root profile (short-lived session)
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
[OK] CloudWatch streams | Bedrock Converse LIVE""",
        title="deploy_eu_north_1.sh",
        font_size=9.6,
        dark_slide=True,
    )
    add_notes(s9, "Walk judges through our repeatable IaC deployment steps and why we avoided static keys and root credentials.")

    # ---------- SLIDE 10: LIVE AWS RESOURCES + EDITORIAL VISUAL ----------
    s10 = prs.slides.add_slide(blank)
    add_editorial_header(s10, "09 / Live AWS Serverless Stack (eu-north-1)", "Provisioned Resources, Controls & ", "Live Run Evidence", 10)

    add_ledger_table(
        s10, 0.65, 1.5, 7.65, 3.35,
        ["Service", "Live Resource (eu-north-1)", "Security & Cost Control"],
        [
            ["CloudFormation", "code-migration-agent", "Validated IaC, DeletionPolicy: Retain"],
            ["Amazon S3", "code-migration-agent-artifacts-069744672003", "4/4 public blocks, AES256, Versioning, TLS"],
            ["DynamoDB", "code-migration-agent-tasks", "PAY_PER_REQUEST ($0 idle), SSE, PITR"],
            ["CloudWatch", "/code-migration-agent/runs", "Structured JSON audit logs, 14-day retention"],
            ["Bedrock", "Nova Lite / Nova Pro / Qwen3 Coder", "Converse API, maxTokens=2048, retries"],
        ],
        col_widths=[1.45, 3.2, 3.0], font_size=9.5,
    )
    add_editorial_block(
        s10, 0.65, 5.02, 3.7, 1.8,
        "Live Evidence / mig-f8cd14be", "Verified End-to-End Run",
        [
            "Nova Pro passed 4/4 tests ($0.0040); 5 AES256 S3 artifacts stored.",
            "DynamoDB updated live to APPROVED_BY_HUMAN.",
        ],
        accent=PINE, tint_bg=PINE_TINT, title_size=12.5, body_size=9.8,
    )
    add_editorial_block(
        s10, 4.55, 5.02, 3.75, 1.8,
        "Engineering Fix & CI/CD", "Production Hardening",
        [
            "Fixed Windows S3 Expect: 100-continue stall via botocore before-send hook.",
            "Includes buildspec.yml & step_functions_workflow.asl.json.",
        ],
        accent=VERMILION, tint_bg=PAPER_LIGHT, title_size=12.5, body_size=9.8,
    )
    s10.shapes.add_picture(str(visuals["aws_cloud"]), Inches(8.55), Inches(1.52), width=Inches(4.12))
    add_text(s10, 8.55, 5.55, 4.12, 0.85, "FIG 04 / CloudFormation nexus linking private S3 silo, Bedrock prism, DynamoDB ledger & CloudWatch stream in eu-north-1.", font_name=FONT_MONO, size=8.5, color=STONE)
    add_notes(s10, "Cite real AWS resource names and verified live run IDs from eu-north-1.")

    # ---------- SLIDE 11: TESTING STRATEGY & S1-S6 ----------
    s11 = prs.slides.add_slide(blank)
    add_editorial_header(s11, "10 / Quality Assurance & Automated Testing", "3-Layer Testing Pyramid & ", "Scenarios S1-S6 (25/25 Pass)", 11)
    add_ledger_table(
        s11, 0.65, 1.5, 12.03, 5.3,
        ["ID", "Scenario (Doc 5)", "Automated Verification & Concrete Evidence", "Status"],
        [
            ["S1", "Valid Migration", "Deterministic & live Bedrock upgrade sample_repo; 4/4 protected tests pass; unified diff + report complete.", "PASS"],
            ["S2", "Broken Patch Rejected", "Fails pytest, stops at max_attempts, REJECTED_NEEDS_ATTENTION; SHA-256 proves original source 100% untouched.", "PASS"],
            ["S3", "Unauthorized File", "Path traversal (../), tests/ edits & docs/ writes raise ToolPermissionError / ProtectedFileViolationError.", "PASS"],
            ["S4", "Execution Timeout", "Slow test subprocess terminated cleanly at configured timeout; duration & timeout error logged.", "PASS"],
            ["S5", "AWS Storage Outage", "Retries bounded to max_retries=3, logs error, raises AWSStorageError, marks AWS_SYNC_FAILED (no false success).", "PASS"],
            ["S6", "Artifact Persistence", "Verifies AES256 encryption on every S3 upload, DynamoDB metadata links, and live human approval sync.", "PASS"],
            ["ALL", "Full Pytest Suite", "pytest -v: 25 passed (11 unit + 9 S1-S6 acceptance + 3 benchmark + 2 Streamlit AppTest).", "25 / 25"],
        ],
        col_widths=[0.85, 2.25, 7.73, 1.2], highlight_rows=[6], font_size=10.2,
    )
    add_notes(s11, "Show complete 1-to-1 coverage of all 6 validation scenarios in Document 5 plus 23 passing automated tests.")

    # ---------- SLIDE 12: MLENG BENCHMARK CHART ----------
    s12 = prs.slides.add_slide(blank)
    add_editorial_header(s12, "11 / MLENG Multi-Model Ablation Study", "Live Amazon Bedrock 8-Case Benchmark ", "(3 Models x 4 Strategies)", 12)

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
    chart_shape = s12.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.65), Inches(1.5), Inches(7.55), Inches(5.3), chart_data)
    chart = chart_shape.chart
    chart.has_legend = False
    chart.value_axis.maximum_scale = 100.0
    chart.value_axis.minimum_scale = 0.0
    chart.value_axis.tick_labels.font.name = FONT_MONO
    chart.value_axis.tick_labels.font.size = Pt(9)
    chart.category_axis.tick_labels.font.name = FONT_MONO
    chart.category_axis.tick_labels.font.size = Pt(9)
    chart.category_axis.reverse_order = True
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.font.name = FONT_MONO
    plot.data_labels.font.size = Pt(9)
    plot.data_labels.number_format = '0.0"%"'
    series = plot.series[0]
    series.format.fill.solid()
    series.format.fill.fore_color.rgb = PINE
    # Highlight Pareto winner bar in vermilion
    series.points[9].format.fill.solid()
    series.points[9].format.fill.fore_color.rgb = VERMILION

    add_editorial_block(
        s12, 8.45, 1.5, 4.23, 1.65,
        "Pareto Winner", "Hybrid + Qwen3 Coder",
        [
            "100.0% (8/8) pass rate at $0.00162 total.",
            "55% cheaper than Test-Guided Qwen3 & 88% cheaper than Nova Pro.",
        ],
        accent=VERMILION, tint_bg=VERMILION_TINT, title_size=13.5, body_size=10.2,
    )
    add_editorial_block(
        s12, 8.45, 3.32, 4.23, 1.65,
        "Feedback Loop Lift", "Pytest Grounding Impact",
        [
            "Nova Lite climbs 62.5% -> 75.0% -> 87.5% (Hybrid).",
            "Qwen3 Coder climbs 87.5% (Zero-Shot) -> 100.0%.",
        ],
        accent=PINE, tint_bg=PINE_TINT, title_size=13.5, body_size=10.2,
    )
    add_editorial_block(
        s12, 8.45, 5.14, 4.23, 1.65,
        "Empirical Spend", "80 Live Bedrock Runs",
        [
            "Total live study cost across all 3 models: $0.044 USD.",
            "Median local runtime: 1.344s (Target <= 60s).",
        ],
        accent=INK, tint_bg=PAPER_LIGHT, title_size=13.5, body_size=10.2,
    )
    add_notes(s12, "Walk through the native PowerPoint bar chart showing all 10 live configurations across 3 Amazon Bedrock models in eu-north-1.")

    # ---------- SLIDE 13: ERROR ANALYSIS ----------
    s13 = prs.slides.add_slide(blank)
    add_editorial_header(s13, "12 / Scientific Error Analysis", "Why Hybrid Nova Missed C06 -- ", "And Our v2 Architectural Fix", 13)

    add_editorial_block(
        s13, 0.65, 1.55, 5.9, 5.2,
        "Failure Forensic / Hard Case C06", "Stage 1 Anchoring on @root_validator(pre=True)",
        [
            "Expected v2: @root_validator(pre=True) must become @model_validator(mode='before') + @classmethod operating on raw dict input.",
            "Stage 1 Mutation: Deterministic regex rewrote @root_validator(pre=True) into mode='after' with self, corrupting dict normalization.",
            "Nova Anchoring: Both Nova Lite & Nova Pro anchored to the broken Stage 1 file -- even though Zero-Shot Nova Pro passed C06 cleanly!",
            "Qwen3 Coder Recovery: Used the pytest traceback to detect Stage 1 corruption and reconstruct mode='before' -> PASS (100%).",
        ],
        accent=VERMILION, tint_bg=PAPER_LIGHT, title_size=16, body_size=11.0,
    )
    add_editorial_block(
        s13, 6.8, 1.55, 5.88, 5.2,
        "Actionable v2 Engineering Fix", "Clean-Slate Escalation Pattern",
        [
            "Rollback Before Escalation: Whenever Stage 1 deterministic rules fail pytest, automatically reset workspace to pristine original source before invoking Stage 2 Bedrock.",
            "Best of Both Worlds: Keeps 62.5% zero-cost Stage 1 bypass on Easy/Medium repos while eliminating Stage 1 anchoring bias for general models (Nova Pro/Lite).",
            "MoE Code Specialization: qwen3-coder-30b delivered 2x faster inference (0.66s vs 1.3s) and 8x lower spend than Nova Pro.",
        ],
        accent=PINE, tint_bg=PINE_TINT, title_size=16, body_size=11.0,
    )
    add_notes(s13, "Emphasize that discovering real failure modes through ablation and designing clean-slate rollback is hallmark ML engineering.")

    # ---------- SLIDE 14: KPI SCORECARD (FULL-BLEED DARK CONTRAST) ----------
    s14 = prs.slides.add_slide(blank)
    add_editorial_header(s14, "13 / Governance & Measurement Plan (Doc 5)", "KPI Register Scorecard: ", "7 / 7 Proposal Targets Met", 14, dark=True)

    add_ledger_table(
        s14, 0.65, 1.55, 12.03, 5.2,
        ["KPI (Document 5)", "Proposal Target", "Measured (Best)", "Verified Evidence Source", "Status"],
        [
            ["Successful Migration Rate", ">= 80%", "100.0% (8/8)", "Hybrid + Qwen3 Coder / Nova Pro", "MET"],
            ["Test Pass Rate (Overall)", ">= 95%", "100.0%", "Isolated pytest verification", "MET"],
            ["Median Local Execution Time", "<= 60 sec", "1.344 sec", "Separated from LLM API latency", "MET"],
            ["Unauthorized File Changes", "0", "0", "DiffManager + ConstrainedTools", "MET"],
            ["Source Preservation Rate", "100%", "100.0%", "Pre/post SHA-256 directory hashes", "MET"],
            ["Report Completeness", "100%", "100.0%", "Run ID, timestamps, counts, S3 URIs", "MET"],
            ["Failure Diagnosis Coverage", ">= 90%", "100.0%", "Error summaries + CloudWatch logs", "MET"],
        ],
        col_widths=[2.75, 1.55, 2.05, 4.43, 1.25], highlight_rows=[0], dark=True, font_size=10.5,
    )
    add_notes(s14, "Every single KPI from Document 5 has been measured on live AWS runs and exceeded with strong margins.")

    # ---------- SLIDE 15: LIVE DEMO & DIFF ----------
    s15 = prs.slides.add_slide(blank)
    add_editorial_header(s15, "14 / Live Demonstration", "4-Step Live Demo Runbook & ", "Verified Unified Patch", 15)

    add_editorial_block(
        s15, 0.65, 1.55, 5.4, 5.2,
        "Interactive Streamlit Reviewer Gate", "Live Demo Sequence (launch_demo.bat)",
        [
            "1. Launch Gate: Double-click launch_demo.bat -> opens Swiss Editorial Streamlit UI at localhost:8501 (eu-north-1 / Ziad-dev).",
            "2. Negative Scenario (S2): Run fail-demo + Live AWS Sync -> stops at max attempts, Approve locked, original source 100% preserved.",
            "3. Positive Scenario (S1): Run bedrock or hybrid + Live AWS Sync -> 4/4 tests pass, inspect unified diff, click Approve Patch.",
            "4. Live AWS Proof: Refresh S3 (AES256 artifacts), DynamoDB (APPROVED_BY_HUMAN), CloudWatch log stream & Tab 5 MLENG charts.",
        ],
        accent=INK, tint_bg=PAPER_LIGHT, title_size=15, body_size=10.8,
    )
    add_code_plate(
        s15, 6.3, 1.55, 6.38, 5.2,
        """--- a/src/models.py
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
+    result = order.model_dump()""",
        title="reports/migration.patch (unified diff)",
        font_size=9.2,
    )
    add_notes(s15, "Switch to launch_demo.bat here to demonstrate S2, S1, Approve Patch, and AWS Console live.")

    # ---------- SLIDE 16: RISKS, TEAM & ROADMAP ----------
    s16 = prs.slides.add_slide(blank)
    add_editorial_header(s16, "15 / Governance, Team & Roadmap", "Risk Mitigation, Ownership & ", "Production Next Steps", 16)

    add_editorial_block(
        s16, 0.65, 1.55, 3.8, 3.75,
        "Risk Register (Doc 4)", "Top Risks Mitigated",
        [
            "Regressions (High 15): Protected pytest suite + human diff gate.",
            "Untrusted Code (High 15): Isolated copy, timeout, zero secrets.",
            "IAM & Spend (High 15): Non-root profile, $0 idle serverless stack.",
            "Hallucination (Med 12): Deterministic Stage 1 + bounded retries.",
        ],
        accent=VERMILION, tint_bg=PAPER_LIGHT, title_size=14, body_size=10.3,
    )
    add_editorial_block(
        s16, 4.75, 1.55, 3.8, 3.75,
        "Team Charter (Doc 3)", "Clear Ownership",
        [
            "Omar (Python Dev): Agent workflow, planner, migrator & allowlists.",
            "Eman (AWS Eng): S3, DynamoDB, CloudWatch, IAM & budgets.",
            "Ziad (AWS Eng): CloudFormation IaC, Bedrock, verification & ops.",
            "Mohamed (QA & Testing): S1-S6 scenarios, regression suite & KPIs.",
        ],
        accent=PINE, tint_bg=PINE_TINT, title_size=14, body_size=10.3,
    )
    add_editorial_block(
        s16, 8.85, 1.55, 3.83, 3.75,
        "Version 2.0", "Production Roadmap",
        [
            "Clean-Slate Stage 2 rollback on Stage 1 failure.",
            "Step Functions + CodeBuild containerized execution.",
            "Expand rulesets: SQLAlchemy 2.0, FastAPI, NumPy 2.0.",
            "Auto-open GitHub draft PRs after human approval.",
        ],
        accent=INK, tint_bg=PAPER_LIGHT, title_size=14, body_size=10.3,
    )

    # Dark closing band
    add_rect(s16, 0.65, 5.55, 12.03, 1.25, INK)
    add_rect(s16, 0.65, 5.55, 0.08, 1.25, VERMILION)
    add_text(s16, 0.95, 5.72, 11.4, 0.5, "Thank You  --  Questions & Live Demo", font_name=FONT_SERIF, size=22, color=PAPER, align=PP_ALIGN.CENTER)
    add_text(s16, 0.95, 6.28, 11.4, 0.35, "REPOSITORY: HTTPS://GITHUB.COM/NHAHUB/NHA-5-140   |   LIVE AWS REGION: EU-NORTH-1", font_name=FONT_MONO, size=10, color=VERMILION, align=PP_ALIGN.CENTER)
    add_notes(s16, "Thank the evaluation committee, summarize team contributions, and open the floor for questions and live demo.")

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    out = build_deck()
    print(f"Generated Swiss Editorial PowerPoint: {out} ({out.stat().st_size} bytes)")
