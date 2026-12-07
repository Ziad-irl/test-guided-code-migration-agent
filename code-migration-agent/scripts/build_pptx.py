"""Generate the 16-slide Swiss Editorial Warm Paper PowerPoint presentation (docs/presentation.pptx).

Matches docs/presentation.html 1:1 with plain presenter-friendly wording, a native vector
System Architecture Flow Graph (Slide 5), native editable charts (Slides 8, 11, 12, 16),
4 supersampled editorial visuals, and speaker-tagged Presenter Notes (Eman/Omar/Ziad/Mohamed).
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

FONT_SERIF = "Georgia"
FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"

# RGB tuples for Pillow rendering (pre-blended opaque tints)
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
    for cx, cy in ((64, 60), (576, 660)):
        d.line([((cx - 10) * s, cy * s), ((cx + 10) * s, cy * s)], fill=HEX_INK, width=int(1.5 * s))
        d.line([(cx * s, (cy - 10) * s), (cx * s, (cy + 10) * s)], fill=HEX_INK, width=int(1.5 * s))
    ox, oy = 88, 92
    d.polygon(_rot_rect((ox + 56) * s, (oy + 49) * s, 76 * s, 58 * s, -11), fill=HEX_VERM)
    d.polygon(_rot_rect((ox + 160) * s, (oy + 66) * s, 64 * s, 64 * s, 14), outline=HEX_INK, width=int(2.5 * s))
    d.polygon([((ox + x) * s, (oy + y) * s) for x, y in [(240, 18), (312, 48), (268, 108), (214, 82)]], fill=HEX_INK)
    d.polygon(_rot_rect((ox + 384) * s, (oy + 50) * s, 84 * s, 44 * s, -17), fill=HEX_VERM_SOFT, outline=HEX_VERM, width=2 * s)
    _dashed_line(d, ((ox + 60) * s, (oy + 108) * s), ((ox + 176) * s, (oy + 148) * s), HEX_VERM, int(1.6 * s))
    _dashed_line(d, ((ox + 264) * s, (oy + 110) * s), ((ox + 232) * s, (oy + 152) * s), HEX_INK, int(1.6 * s))
    _dashed_line(d, ((ox + 382) * s, (oy + 90) * s), ((ox + 288) * s, (oy + 148) * s), HEX_VERM, int(1.6 * s))
    cx, cy = 320 * s, 355 * s
    r_out, r_mid, r_in = 136 * s, 118 * s, 76 * s
    d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=HEX_PAPER, outline=HEX_INK, width=2 * s)
    d.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid], fill=HEX_PINE_SOFT, outline=HEX_PINE, width=2 * s)
    d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=HEX_PINE)
    d.line([(cx - 175 * s, cy), (cx - r_out, cy)], fill=HEX_INK, width=int(2.5 * s))
    d.line([(cx + r_out, cy), (cx + 175 * s, cy)], fill=HEX_INK, width=int(2.5 * s))
    d.line([(cx, cy - 156 * s), (cx, cy - r_mid)], fill=HEX_VERM, width=int(2.5 * s))
    d.line([(cx, cy + r_mid), (cx, cy + 156 * s)], fill=HEX_PINE, width=int(2.5 * s))
    d.line([(cx - 28 * s, cy + 2 * s), (cx - 8 * s, cy + 22 * s), (cx + 32 * s, cy - 20 * s)], fill=HEX_PAPER, width=6 * s, joint="curve")
    for dx, dy, col in [(-118, 0, HEX_INK), (118, 0, HEX_INK), (0, -118, HEX_VERM), (0, 118, HEX_PINE)]:
        rr = 6 * s
        d.ellipse([cx + dx * s - rr, cy + dy * s - rr, cx + dx * s + rr, cy + dy * s + rr], fill=col)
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
    img.resize((960, 1080), Image.Resampling.LANCZOS).save(out_path, "PNG")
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
    d.rectangle([44 * s, 56 * s, 248 * s, 484 * s], fill=HEX_PINE_SOFT, outline=HEX_PINE, width=int(2.5 * s))
    d.rectangle([74 * s, 138 * s, 218 * s, 334 * s], fill=HEX_PAPER, outline=HEX_PINE, width=2 * s)
    for y, x2 in [(176, 198), (204, 176), (232, 190), (260, 164)]:
        d.line([(94 * s, y * s), (x2 * s, y * s)], fill=HEX_PINE, width=2 * s)
    d.line([(94 * s, 294 * s), (106 * s, 306 * s), (128 * s, 282 * s)], fill=HEX_PINE, width=3 * s)
    d.line([(142 * s, 296 * s), (196 * s, 296 * s)], fill=HEX_PINE, width=2 * s)
    px, py = 146 * s, 398 * s
    d.arc([px - 18 * s, py - 42 * s, px + 18 * s, py - 6 * s], 180, 360, fill=HEX_PINE, width=4 * s)
    d.line([(px - 18 * s, py - 24 * s), (px - 18 * s, py - 8 * s)], fill=HEX_PINE, width=4 * s)
    d.line([(px + 18 * s, py - 24 * s), (px + 18 * s, py - 8 * s)], fill=HEX_PINE, width=4 * s)
    d.rectangle([px - 28 * s, py - 8 * s, px + 28 * s, py + 36 * s], fill=HEX_PINE)
    d.ellipse([px - 6 * s, py + 5 * s, px + 6 * s, py + 17 * s], fill=HEX_PAPER)
    d.rectangle([px - 2.5 * s, py + 14 * s, px + 2.5 * s, py + 26 * s], fill=HEX_PAPER)
    d.rectangle([268 * s, 34 * s, 292 * s, 506 * s], fill=HEX_INK)
    for y in range(68, 440, 50):
        d.line([(268 * s, y * s), (292 * s, (y + 24) * s)], fill=HEX_VERM, width=2 * s)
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
    d.line([(356 * s, 392 * s), (302 * s, 392 * s)], fill=HEX_VERM, width=int(3.5 * s))
    d.line([(298 * s, 378 * s), (314 * s, 406 * s)], fill=HEX_VERM, width=int(3.5 * s))
    d.line([(314 * s, 378 * s), (298 * s, 406 * s)], fill=HEX_VERM, width=int(3.5 * s))
    d.line([(468 * s, 432 * s), (418 * s, 378 * s)], fill=HEX_INK, width=5 * s)
    d.line([(418 * s, 378 * s), (430 * s, 332 * s)], fill=HEX_INK, width=int(3.5 * s))
    d.ellipse([454 * s, 418 * s, 482 * s, 446 * s], fill=HEX_VERM)
    d.ellipse([411 * s, 371 * s, 425 * s, 385 * s], fill=HEX_INK)
    img.resize((840, 810), Image.Resampling.LANCZOS).save(out_path, "PNG")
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
    d.line([(40 * s, 312 * s), (548 * s, 312 * s)], fill=HEX_PINE, width=6 * s)
    for x, col in [(64, HEX_PINE), (118, HEX_PINE_MUTED), (332, HEX_PINE), (386, HEX_PINE_MUTED)]:
        d.rectangle([x * s, 294 * s, (x + 36) * s, 330 * s], fill=col)
    pts_up = _cubic_bezier((206, 294), (206, 168), (232, 132), (314, 132), steps=28) + _cubic_bezier(
        (428, 132), (474, 132), (492, 162), (492, 294), steps=28
    )
    d.line([(x * s, y * s) for x, y in pts_up], fill=HEX_VERM, width=4 * s, joint="curve")
    d.ellipse([(206 - 18) * s, (312 - 18) * s, (206 + 18) * s, (312 + 18) * s], fill=HEX_PAPER, outline=HEX_INK, width=4 * s)
    d.ellipse([(206 - 6) * s, (312 - 6) * s, (206 + 6) * s, (312 + 6) * s], fill=HEX_VERM)
    px, py = 346 * s, 132 * s
    d.polygon([(px, py - 64 * s), (px + 62 * s, py), (px, py + 64 * s), (px - 62 * s, py)], fill=HEX_VERM_SOFT, outline=HEX_VERM, width=3 * s)
    d.polygon([(px, py - 38 * s), (px + 38 * s, py), (px, py + 38 * s), (px - 38 * s, py)], fill=HEX_INK)
    d.line([(px - 62 * s, py), (px + 62 * s, py)], fill=HEX_VERM, width=int(1.6 * s))
    d.line([(px, py - 64 * s), (px, py + 64 * s)], fill=HEX_VERM, width=int(1.6 * s))
    d.ellipse([px - 10 * s, py - 10 * s, px + 10 * s, py + 10 * s], fill=HEX_PAPER)
    ret_arc = _cubic_bezier((440, 162), (440, 226), (396, 244), (346, 244), steps=14) + _cubic_bezier(
        (346, 244), (296, 244), (260, 226), (260, 174), steps=14
    )
    for i in range(0, len(ret_arc) - 1, 2):
        d.line([(ret_arc[i][0] * s, ret_arc[i][1] * s), (ret_arc[i + 1][0] * s, ret_arc[i + 1][1] * s)], fill=HEX_INK, width=int(2.4 * s))
    d.polygon([(260 * s, 160 * s), (253 * s, 176 * s), (267 * s, 176 * s)], fill=HEX_INK)
    ax, ay = 512 * s, 312 * s
    d.ellipse([ax - 54 * s, ay - 54 * s, ax + 54 * s, ay + 54 * s], outline=HEX_INK, width=2 * s)
    d.ellipse([ax - 44 * s, ay - 44 * s, ax + 44 * s, ay + 44 * s], fill=HEX_PINE)
    d.line([(ax - 16 * s, ay + 2 * s), (ax - 4 * s, ay + 14 * s), (ax + 18 * s, ay - 12 * s)], fill=HEX_PAPER, width=5 * s)
    img.resize((900, 690), Image.Resampling.LANCZOS).save(out_path, "PNG")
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
    _dashed_line(d, (168 * s, 156 * s), (388 * s, 156 * s), HEX_INK, 2 * s)
    d.line([(168 * s, 156 * s), (168 * s, 366 * s)], fill=HEX_PINE, width=int(2.5 * s))
    d.line([(388 * s, 156 * s), (388 * s, 366 * s)], fill=HEX_VERM, width=int(2.5 * s))
    d.line([(168 * s, 366 * s), (388 * s, 366 * s)], fill=HEX_INK, width=2 * s)
    d.line([(168 * s, 156 * s), (388 * s, 366 * s)], fill=HEX_GRID, width=int(1.6 * s))
    mx, my = 168 * s, 156 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_PAPER, outline=HEX_PINE, width=2 * s)
    d.rectangle([mx - 40 * s, my - 26 * s, mx + 40 * s, my + 26 * s], fill=HEX_PINE)
    d.ellipse([mx - 40 * s, my + 12 * s, mx + 40 * s, my + 40 * s], fill=HEX_PINE)
    d.ellipse([mx - 40 * s, my - 40 * s, mx + 40 * s, my - 12 * s], fill=HEX_PINE_MID, outline=HEX_PAPER, width=2 * s)
    d.line([(mx - 22 * s, my + 8 * s), (mx + 22 * s, my + 8 * s)], fill=HEX_PAPER, width=2 * s)
    mx, my = 388 * s, 156 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_PAPER, outline=HEX_VERM, width=2 * s)
    d.polygon([(mx, my - 46 * s), (mx + 46 * s, my), (mx, my + 46 * s), (mx - 46 * s, my)], fill=HEX_VERM)
    d.polygon([(mx, my - 24 * s), (mx + 24 * s, my), (mx, my + 24 * s), (mx - 24 * s, my)], fill=HEX_PAPER)
    d.ellipse([mx - 7 * s, my - 7 * s, mx + 7 * s, my + 7 * s], fill=HEX_INK)
    mx, my = 168 * s, 366 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_PAPER, outline=HEX_INK, width=2 * s)
    for dy, col in [(-36, HEX_INK), (-9, HEX_INK_SOFT), (18, HEX_PINE)]:
        d.rectangle([mx - 44 * s, my + dy * s, mx + 44 * s, my + (dy + 18) * s], fill=col)
        d.ellipse([mx - 31 * s, my + (dy + 6) * s, mx - 25 * s, my + (dy + 12) * s], fill=HEX_PAPER)
    mx, my = 388 * s, 366 * s
    d.rectangle([mx - 74 * s, my - 74 * s, mx + 74 * s, my + 74 * s], fill=HEX_INK)
    d.line([(mx - 54 * s, my), (mx + 54 * s, my)], fill=HEX_SLATE, width=s)
    wave = [(-52, 18), (-32, 18), (-20, -24), (-6, 28), (10, -32), (24, 10), (38, -8), (52, -8)]
    d.line([(mx + x * s, my + y * s) for x, y in wave], fill=HEX_VERM, width=int(3.5 * s))
    d.ellipse([mx + 47 * s, my - 13 * s, mx + 57 * s, my - 3 * s], fill=HEX_PAPER)
    nx, ny = 278 * s, 261 * s
    d.ellipse([nx - 24 * s, ny - 24 * s, nx + 24 * s, ny + 24 * s], fill=HEX_INK)
    d.ellipse([nx - 10 * s, ny - 10 * s, nx + 10 * s, ny + 10 * s], fill=HEX_VERM)
    img.resize((840, 780), Image.Resampling.LANCZOS).save(out_path, "PNG")
    return out_path


def render_all_visuals() -> dict[str, Path]:
    VISUALS_DIR.mkdir(parents=True, exist_ok=True)
    return {
        "hero": _render_hero_png(VISUALS_DIR / "hero_editorial.png"),
        "guardrail": _render_guardrail_png(VISUALS_DIR / "guardrail_editorial.png"),
        "hybrid": _render_hybrid_png(VISUALS_DIR / "hybrid_editorial.png"),
        "aws_cloud": _render_aws_cloud_png(VISUALS_DIR / "aws_cloud_editorial.png"),
    }


# ---------- Slide Drawing Primitives ----------

def set_slide_bg(slide, color=PAPER):
    fill = slide.background.fill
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


def add_arrow_right(slide, left, top, width, height, fill_color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    return shape


def add_arrow_down(slide, left, top, width, height, fill_color):
    shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    return shape


def add_hairline(slide, left, top, width, color=RULE, height=0.015):
    return add_rect(slide, left, top, width, height, color)


def add_text(slide, left, top, width, height, text: str, font_name=FONT_SANS, size=12, color=INK, bold=False, italic=False, align=PP_ALIGN.LEFT):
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


def add_editorial_header(slide, kicker: str, title_prefix: str, title_emphasis: str, slide_num: int, speaker: str, total: int = 16, dark: bool = False):
    set_slide_bg(slide, INK if dark else PAPER)
    ink_main = PAPER if dark else INK
    rule_col = RULE_DARK if dark else RULE
    foot_col = STONE_DARK if dark else STONE

    add_rect(slide, 0.65, 0.34, 0.36, 0.045, VERMILION)
    add_text(slide, 1.12, 0.25, 8.0, 0.28, kicker.upper(), font_name=FONT_MONO, size=9.5, color=VERMILION, bold=True)
    add_text(slide, 9.2, 0.25, 3.48, 0.28, f"SPEAKER: {speaker.upper()}", font_name=FONT_MONO, size=9, color=foot_col, align=PP_ALIGN.RIGHT)

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.56), Inches(12.0), Inches(0.72))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    if title_prefix:
        r1 = p.add_run()
        r1.text = title_prefix
        r1.font.name = FONT_SERIF
        r1.font.size = Pt(27)
        r1.font.color.rgb = ink_main
    if title_emphasis:
        r2 = p.add_run()
        r2.text = title_emphasis
        r2.font.name = FONT_SERIF
        r2.font.size = Pt(27)
        r2.font.italic = True
        r2.font.color.rgb = VERMILION

    add_hairline(slide, 0.65, 1.3, 12.03, color=rule_col)
    add_hairline(slide, 0.65, 7.02, 12.03, color=rule_col)
    add_text(slide, 0.65, 7.08, 9.5, 0.28, "TEST-GUIDED CODE MIGRATION AGENT  /  DEPI AWS MLENG CAPSTONE  /  NHA-5-140", font_name=FONT_MONO, size=8.5, color=foot_col)
    add_text(slide, 11.2, 7.08, 1.48, 0.28, f"{slide_num:02d} / {total:02d}", font_name=FONT_MONO, size=9, color=VERMILION if dark else foot_col, bold=True, align=PP_ALIGN.RIGHT)


def add_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def add_editorial_block(slide, left, top, width, height, tag: str, title: str, bullets: list[str], accent=VERMILION, dark=False, tint_bg=None, title_size=14, body_size=10.8):
    if tint_bg is not None:
        add_rect(slide, left, top, width, height, tint_bg)
    add_rect(slide, left, top, 0.055, height, accent)
    ink_main = PAPER if dark else INK
    ink_body = STONE_DARK if dark else INK_SOFT

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.06), Inches(width - 0.24), Inches(height - 0.1))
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

    p0.space_after = Pt(5)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT_SERIF
    r0.font.size = Pt(title_size)
    r0.font.color.rgb = ink_main

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        rd = p.add_run()
        rd.text = "--  "
        rd.font.name = FONT_MONO
        rd.font.size = Pt(body_size - 1)
        rd.font.color.rgb = accent
        r = p.add_run()
        r.text = b
        r.font.name = FONT_SANS
        r.font.size = Pt(body_size)
        r.font.color.rgb = ink_body


def add_ledger_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], col_widths=None, highlight_rows=None, dark=False, font_size=10.0):
    highlight_rows = set(highlight_rows or [])
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    hdr_bg = VERMILION if dark else INK
    even_bg = DARK_PANEL if dark else PAPER_LIGHT
    odd_bg = INK if dark else PAPER
    hl_bg = PINE if dark else PINE_TINT

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = hdr_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        r = cell.text_frame.paragraphs[0].add_run()
        r.text = h.upper()
        r.font.name = FONT_MONO
        r.font.size = Pt(font_size - 0.8)
        r.font.bold = True
        r.font.color.rgb = PAPER

    for r_idx, row in enumerate(rows):
        is_hl = r_idx in highlight_rows
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = hl_bg if is_hl else (even_bg if r_idx % 2 == 0 else odd_bg)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            r = cell.text_frame.paragraphs[0].add_run()
            r.text = val
            is_badge = val.startswith(("PASS", "MET")) or val == "25 / 25"
            r.font.name = FONT_MONO if (c_idx == 0 or is_badge) else FONT_SANS
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or (c_idx == 0) or is_badge
            if is_badge:
                r.font.color.rgb = PINE_BRIGHT if dark else PINE
            elif dark:
                r.font.color.rgb = PAPER if (is_hl or c_idx == 0) else STONE_DARK
            else:
                r.font.color.rgb = INK if (is_hl or c_idx == 0) else INK_SOFT


def add_code_plate(slide, left, top, width, height, code: str, title: str = "", font_size=9.5, dark_slide=False):
    panel_bg = DARK_PANEL if dark_slide else INK
    add_rect(slide, left, top, width, height, panel_bg, border_color=RULE_DARK if dark_slide else None, border_pt=1.0)
    add_rect(slide, left, top, width, 0.045, VERMILION)
    top_offset = 0.14
    if title:
        add_text(slide, left + 0.18, top + 0.12, width - 0.36, 0.24, title.upper(), font_name=FONT_MONO, size=8.5, color=STONE_DARK, bold=True)
        add_hairline(slide, left + 0.18, top + 0.36, width - 0.36, color=RULE_DARK)
        top_offset = 0.44

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + top_offset), Inches(width - 0.36), Inches(height - top_offset - 0.1))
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


def add_arch_node(slide, left, top, width, height, tag: str, title: str, lines: list[str], fill_bg, border_col, accent_col, text_dark=True):
    add_rect(slide, left, top, width, height, fill_bg, border_color=border_col, border_pt=1.5)
    add_rect(slide, left, top, width, 0.06, accent_col)
    t_main = INK if text_dark else PAPER
    t_sub = INK_SOFT if text_dark else STONE_DARK
    add_text(slide, left + 0.12, top + 0.12, width - 0.24, 0.22, tag, font_name=FONT_MONO, size=8.0, color=accent_col if text_dark else PINE_BRIGHT, bold=True)
    add_text(slide, left + 0.12, top + 0.34, width - 0.24, 0.32, title, font_name=FONT_SANS, size=12.5, color=t_main, bold=True)
    y = top + 0.68
    for ln in lines:
        add_text(slide, left + 0.12, y, width - 0.24, 0.22, ln, font_name=FONT_SANS, size=9.8, color=t_sub)
        y += 0.22


def build_deck() -> Path:
    visuals = render_all_visuals()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------- SLIDE 1: COVER (EMAN) ----------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, PAPER)
    add_rect(s1, 0, 0, 13.333, 0.07, VERMILION)
    s1.shapes.add_picture(str(visuals["hero"]), Inches(8.15), Inches(0.45), width=Inches(4.65))

    add_text(s1, 0.65, 0.55, 7.2, 0.3, "DEPI AWS MLENG CAPSTONE  /  PROJECT 11 (NHA-5-140)", font_name=FONT_MONO, size=9.5, color=VERMILION, bold=True)
    add_hairline(s1, 0.65, 0.9, 7.1, color=RULE)

    tb1 = s1.shapes.add_textbox(Inches(0.65), Inches(1.12), Inches(7.2), Inches(2.2))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    for txt, ital, col in [("Test-Guided\n", False, INK), ("Code Migration", True, VERMILION), (" Agent", False, INK)]:
        r = p1.add_run()
        r.text = txt
        r.font.name = FONT_SERIF
        r.font.size = Pt(48)
        r.font.italic = ital
        r.font.color.rgb = col

    add_text(
        s1, 0.65, 3.35, 7.1, 1.05,
        "A safe, automated pipeline that upgrades legacy Pydantic v1 -> v2 Python code using locked unit tests, a hybrid Amazon Bedrock engine, live AWS tracking, and a Human Approval Gate.",
        font_name=FONT_SANS, size=13.5, color=INK_SOFT,
    )
    add_hairline(s1, 0.65, 4.6, 7.1, color=INK, height=0.02)
    for i, (num, lbl, col) in enumerate([("100%", "Pass Rate (8/8)", PINE), ("$0.0016", "Bedrock Cost", VERMILION), ("25 / 25", "Automated Tests", INK), ("7 / 7", "KPIs Met", PINE)]):
        x = 0.65 + i * 1.82
        add_text(s1, x, 4.78, 1.72, 0.55, num, font_name=FONT_SERIF, size=26, color=col)
        add_text(s1, x, 5.34, 1.72, 0.38, lbl.upper(), font_name=FONT_MONO, size=8, color=STONE)

    add_hairline(s1, 0.65, 6.42, 7.1, color=RULE)
    add_text(s1, 0.65, 6.55, 7.3, 0.5, "Team: Eman & Ziad (AWS Eng) | Omar (Python Dev) | Mohamed (QA & Testing)\nLive Region: eu-north-1  |  github.com/nhahub/NHA-5-140", font_name=FONT_MONO, size=9, color=STONE)
    add_notes(s1, "[SPEAKER: EMAN | ~45s] Welcome everyone. Today we present Project 11: our Test-Guided Code Migration Agent. It safely upgrades Python code from Pydantic v1 to v2, locks tests so AI can never cheat, keeps costs tiny via hybrid Amazon Bedrock, and pauses for human approval. Headline results: 100% pass rate (8/8), $0.0016 Bedrock spend, 25/25 automated tests passing, and 7/7 KPIs met.")

    # ---------- SLIDE 2: PROBLEM STATEMENT (DARK — EMAN) ----------
    s2 = prs.slides.add_slide(blank)
    add_editorial_header(s2, "01 / The Problem & Goal", "Why upgrades break -- and why ", "unconstrained AI isn't safe", 2, "Eman", dark=True)
    add_editorial_block(
        s2, 0.65, 1.6, 5.8, 5.0,
        "4 Ways Naive Upgrades Fail", "Risks of Manual & Unconstrained AI Edits",
        [
            "Hidden Runtime Bugs: Old APIs (@root_validator, orm_mode) look fine on screen, pass basic syntax checks, and crash in production.",
            "AI 'Test Cheating': When an unconstrained LLM sees a failing test, it often edits or deletes assertions to fake a green build.",
            "Zero Audit Trail: Ad-hoc local edits leave no clean diff, no proof original files stayed intact, and no cloud log.",
            "Unnecessary AI Cost: Calling flagship LLMs for simple renames (.dict() -> .model_dump()) wastes budget and time.",
        ],
        accent=VERMILION, dark=True, title_size=17, body_size=11.3,
    )
    add_editorial_block(
        s2, 6.85, 1.6, 5.83, 5.0,
        "Our 4 Engineering Promises (Doc 1)", "How Our Migration Agent Solves Them",
        [
            "Never Touch Original Code: Work only on a temp copy and prove 100% source preservation with SHA-256 hashes.",
            "Lock the Test Suite Read-Only: Block all writes to tests/ and verify snapshots after every single edit.",
            "Free Rules First, Bedrock Only When Needed: Solve common patterns locally at $0.00; escalate to Bedrock only on failures.",
            "Full Cloud Proof + Human Approval: Store encrypted artifacts in AWS eu-north-1 and require a human click before merge.",
        ],
        accent=PINE_BRIGHT, dark=True, title_size=17, body_size=11.3,
    )
    add_notes(s2, "[SPEAKER: EMAN | ~60s] Explain the 4 failure modes of manual and naive AI migrations on the left, then contrast with our 4 simple engineering promises on the right.")

    # ---------- SLIDE 3: USER STORIES (EMAN) ----------
    s3 = prs.slides.add_slide(blank)
    add_editorial_header(s3, "02 / Requirements & User Stories", "Four real users -- ", "every need tied to a test", 3, "Eman")
    stories = [
        ("US-01 / Python Developer", "Safe Automated Upgrades", [
            "Need: Upgrade old Pydantic v1 code in a safe copy without risking original files.",
            "Proof: 100% SHA-256 source preservation; free Stage 1 rules; Bedrock fallback <= 3 tries (S1 & S2).",
        ], INK),
        ("US-02 / Tech Lead & Reviewer", "Clear Diff Before Approving", [
            "Need: Inspect exact unified diff and locked-test proof before clicking Approve or Reject.",
            "Proof: Read-only tests/ vault; Approve disabled on failures; synced to DynamoDB (S3 & S6).",
        ], PINE),
        ("US-03 / AWS Cloud Engineer", "Repeatable, Low-Cost Cloud Stack", [
            "Need: Deploy private, encrypted, zero-idle-cost AWS stack from code with zero secrets in Git.",
            "Proof: CloudFormation in eu-north-1 (AES256 S3, DynamoDB, CloudWatch); bounded retries (S5 & S6).",
        ], VERMILION),
        ("US-04 / QA & MLENG Evaluator", "Honest Tests & Model Benchmarks", [
            "Need: Compare free rules vs. multiple Bedrock models fairly on accuracy, speed, and cost.",
            "Proof: 25/25 automated pytest passing + 80 live Bedrock benchmark runs across 8 repos.",
        ], STONE),
    ]
    for (x, y), (tag, title, bullets, acc) in zip([(0.65, 1.55), (6.85, 1.55), (0.65, 4.25), (6.85, 4.25)], stories):
        add_editorial_block(s3, x, y, 5.83, 2.45, tag, title, bullets, accent=acc, tint_bg=PAPER_LIGHT, title_size=15, body_size=10.8)
    add_notes(s3, "[SPEAKER: EMAN | ~50s] Walk through all 4 stakeholder user stories and show how each requirement maps straight to verifiable tests.")

    # ---------- SLIDE 4: 4-WEEK PLAN & SCOPE (EMAN) ----------
    s4 = prs.slides.add_slide(blank)
    add_editorial_header(s4, "03 / Delivery Plan & Safety Scope", "Delivered in 4 focused weeks -- ", "with clear safety limits", 4, "Eman")
    weeks = [
        ("WEEK 01 / M1", "Plan & Design", ["Picked Pydantic v1 sample repo", "Designed 5-stage workflow", "Defined S1-S6 QA tests & 7 KPIs"], INK),
        ("WEEK 02 / M2", "Core Python Engine", ["Built safe reader & planner", "Stage 1 rules & path allowlists", "Locked pytest & SHA-256 diff"], PINE),
        ("WEEK 03 / M3", "AWS Cloud Stack", ["CloudFormation in eu-north-1", "Private S3, DynamoDB, CloudWatch", "Amazon Bedrock Converse API"], VERMILION),
        ("WEEK 04 / M4", "QA, Benchmark & Demo", ["Passed 25/25 automated tests", "Ran 80 live Bedrock benchmarks", "Hit 7/7 KPIs + Streamlit Cloud UI"], PINE),
    ]
    for i, (wk, title, items, acc) in enumerate(weeks):
        add_editorial_block(s4, 0.65 + i * 3.07, 1.55, 2.85, 2.75, wk, title, items, accent=acc, tint_bg=PAPER_LIGHT, title_size=14, body_size=10.3)
    add_hairline(s4, 0.65, 4.48, 12.03, color=RULE)
    add_editorial_block(s4, 0.65, 4.65, 5.83, 2.1, "What It Does (In Scope)", "Delivered Capstone Capabilities", [
        "Upgrades Python repos in a temp isolated copy with clean unified .patch diffs & JSON reports.",
        "Verifies against read-only pytest tests and syncs to AWS S3, DynamoDB, CloudWatch & Streamlit Gate.",
    ], accent=PINE, tint_bg=PINE_TINT, title_size=14, body_size=10.5)
    add_editorial_block(s4, 6.85, 4.65, 5.83, 2.1, "What It Never Does (Safety Boundary)", "Hard Limits Against Autonomous Risk", [
        "Never auto-deploys to production, never modifies original code, and never edits protected tests/.",
        "Never commits AWS secrets or accepts patches when protected tests fail.",
    ], accent=VERMILION, tint_bg=VERMILION_TINT, title_size=14, body_size=10.5)
    add_notes(s4, "[SPEAKER: EMAN | ~45s] Highlight our 4 weekly milestones and strict safety boundaries. [HANDOFF] Now Omar will walk through our System Architecture Graph and Python engine.")

    # ---------- SLIDE 5: CLEAN NATIVE VECTOR SYSTEM ARCHITECTURE GRAPH (OMAR) ----------
    s5 = prs.slides.add_slide(blank)
    add_editorial_header(s5, "04 / System Architecture Graph", "How a migration flows -- ", "from legacy repo to human approval", 5, "Omar")

    # Zone 1: Local Sandbox
    add_rect(s5, 0.65, 1.5, 7.6, 5.25, PAPER_LIGHT, border_color=RULE, border_pt=1.2)
    add_text(s5, 0.8, 1.58, 7.3, 0.25, "ISOLATED LOCAL SANDBOX (ORIGINAL REPO UNTOUCHED  |  SHA-256 VERIFIED)", font_name=FONT_MONO, size=8.5, color=STONE, bold=True)

    # Zone 2: AWS Cloud
    add_rect(s5, 8.45, 1.5, 2.1, 5.25, PINE_TINT, border_color=PINE, border_pt=1.5)
    add_text(s5, 8.55, 1.58, 1.9, 0.25, "AWS EU-NORTH-1", font_name=FONT_MONO, size=8.5, color=PINE, bold=True)

    # Zone 3: Human Gate
    add_rect(s5, 10.75, 1.5, 1.93, 5.25, INK, border_color=VERMILION, border_pt=1.5)
    add_text(s5, 10.88, 1.58, 1.7, 0.25, "HUMAN GATE", font_name=FONT_MONO, size=8.5, color=VERMILION, bold=True)

    # Nodes inside Sandbox
    add_arch_node(s5, 0.82, 2.0, 2.0, 1.45, "01 / INGEST", "Copy & Plan", ["Hash original repo", "Spot Pydantic v1", "Tag tests/ locked"], PAPER, INK, INK)
    add_arrow_right(s5, 2.9, 2.58, 0.32, 0.28, INK)

    add_arch_node(s5, 3.3, 2.0, 2.05, 1.45, "02 / STAGE 1 ($0)", "Rule Engine", ["Token-safe rewrites", "Writes only to src/", "Solves 62.5% free"], PAPER, PINE, PINE)
    add_arrow_right(s5, 5.42, 2.58, 0.32, 0.28, INK)

    add_arch_node(s5, 5.82, 1.92, 2.25, 1.62, "03 / READ-ONLY GUARD", "Locked Pytest Gate", ["tests/ strictly read-only", "Tamper snapshot check", "Subprocess timeout"], PINE, INK, VERMILION, text_dark=False)

    # Fast-pass badge + arrow into AWS
    add_arrow_right(s5, 8.12, 2.58, 0.38, 0.28, PINE)
    add_rect(s5, 6.72, 3.65, 1.45, 0.34, PINE_TINT, border_color=PINE, border_pt=1)
    add_text(s5, 6.76, 3.72, 1.38, 0.22, "PASS: 62.5% $0", font_name=FONT_MONO, size=8.5, color=PINE, bold=True, align=PP_ALIGN.CENTER)

    # Fail Escalation Down -> Bedrock Box
    add_arrow_down(s5, 6.2, 3.62, 0.28, 0.5, VERMILION)
    add_text(s5, 4.9, 3.72, 1.25, 0.35, "FAIL (37.5%)\nSend pytest log", font_name=FONT_MONO, size=8.0, color=VERMILION, bold=True, align=PP_ALIGN.RIGHT)

    add_arch_node(
        s5, 2.65, 4.25, 4.2, 1.55,
        "04 / STAGE 2  |  MAX 3 ATTEMPTS", "Amazon Bedrock Converse API",
        ["Models: Qwen3 Coder / Nova Pro / Nova Lite", "Reads exact pytest failure traceback & fixes src/", "Re-tests every candidate patch against locked tests"],
        VERMILION_TINT, VERMILION, VERMILION,
    )
    add_text(s5, 0.85, 4.75, 1.7, 0.8, "Loops back to\nLocked Pytest Gate\n(max 3 tries)", font_name=FONT_MONO, size=8.5, color=INK_SOFT, align=PP_ALIGN.CENTER)

    # AWS Cloud Services inside Zone 2
    add_arch_node(s5, 8.6, 1.95, 1.8, 1.25, "STORAGE", "Amazon S3", ["Private AES256", "Patch & report"], PAPER, PINE, PINE)
    add_arch_node(s5, 8.6, 3.38, 1.8, 1.25, "STATE LEDGER", "DynamoDB", ["$0 idle + PITR", "Approval status"], PAPER, INK, INK)
    add_arch_node(s5, 8.6, 4.82, 1.8, 1.25, "AUDIT LOGS", "CloudWatch", ["JSON run logs", "14-day expiry"], INK, INK, VERMILION, text_dark=False)
    add_text(s5, 8.6, 6.22, 1.8, 0.35, "Provisioned via\nCloudFormation IaC", font_name=FONT_MONO, size=8.0, color=PINE, align=PP_ALIGN.CENTER)

    # Arrow AWS -> Human Gate
    add_arrow_right(s5, 10.45, 3.85, 0.36, 0.28, VERMILION)

    # Human Gate inside Zone 3
    add_text(s5, 10.9, 2.05, 1.65, 0.4, "Streamlit\nApproval Gate", font_name=FONT_SERIF, size=16, color=PAPER)
    add_text(s5, 10.9, 2.75, 1.65, 0.9, "Inspect unified diff\nVerify 4/4 tests\nCheck SHA-256", font_name=FONT_SANS, size=10.2, color=STONE_DARK)
    add_rect(s5, 10.9, 3.9, 1.62, 0.45, PINE)
    add_text(s5, 10.9, 4.02, 1.62, 0.25, "APPROVE PATCH", font_name=FONT_MONO, size=9.0, color=PAPER, bold=True, align=PP_ALIGN.CENTER)
    add_rect(s5, 10.9, 4.5, 1.62, 0.45, DARK_PANEL, border_color=VERMILION, border_pt=1.5)
    add_text(s5, 10.9, 4.62, 1.62, 0.25, "REJECT PATCH", font_name=FONT_MONO, size=9.0, color=VERMILION, bold=True, align=PP_ALIGN.CENTER)
    add_text(s5, 10.9, 5.2, 1.62, 0.8, "Approve locked if\nany test fails.\nSyncs DynamoDB.", font_name=FONT_MONO, size=8.2, color=STONE_DARK)

    add_notes(s5, "[SPEAKER: OMAR | ~70s] Walk left-to-right across the architecture graph: Copy & Plan -> Free Stage 1 Rules -> Locked Pytest Gate (62.5% pass right here at $0!) -> Bedrock escalation loop (max 3x on failures) -> Live AWS eu-north-1 proof -> Human Approval Gate.")

    # ---------- SLIDE 6: CODEBASE MAP (OMAR) ----------
    s6 = prs.slides.add_slide(blank)
    add_editorial_header(s6, "05 / Software Design", "Clean modular codebase -- ", "one clear job per module", 6, "Omar")
    add_ledger_table(
        s6, 0.65, 1.5, 12.03, 5.3,
        ["File", "Component", "What It Does (Plain English)"],
        [
            ["config/settings.py", "Settings", "Loads region (eu-north-1), S3 bucket, DynamoDB table, Bedrock model & timeouts from .env or Secrets."],
            ["engine/repository_reader.py", "RepositoryReader", "Scans repo safely (skips .git, venv, symlinks & >1MB files) and marks tests/ as protected."],
            ["agent/planner.py", "MigrationPlanner", "Finds old Pydantic v1 syntax (orm_mode, @validator, @root_validator, .dict(), .parse_obj())."],
            ["engine/code_migrator.py", "CodeMigrator", "Stage 1 ($0): Applies token-safe method renames and structural rules without breaking comments/strings."],
            ["agent/migration_agent.py", "CodeMigrationAgent", "Stage 2 (Bedrock): Sends failing code + pytest tracebacks to Bedrock Converse API and tracks cost."],
            ["engine/test_runner + repair", "TestRunner & Repair", "Runs isolated pytest with timeout, verifies tests/ snapshots after every edit, caps retries at 3."],
            ["engine/diff_manager.py", "DiffManager", "Creates unified .patch diff and proves with SHA-256 hashes that the original repo is 100% untouched."],
            ["aws/aws_storage + dashboard", "AWS Store & UI", "Uploads encrypted S3 artifacts, updates DynamoDB status, logs CloudWatch JSON & powers Streamlit UI."],
        ],
        col_widths=[3.15, 2.25, 6.63], font_size=9.8,
    )
    add_notes(s6, "[SPEAKER: OMAR | ~55s] Explain how every step is split into its own small, unit-tested module rather than one big script.")

    # ---------- SLIDE 7: 4-LAYER GUARDRAILS (OMAR) ----------
    s7 = prs.slides.add_slide(blank)
    add_editorial_header(s7, "06 / Safety-First Agentic Design", "Four independent guardrails -- ", "zero trust for AI edits", 7, "Omar")
    s7.shapes.add_picture(str(visuals["guardrail"]), Inches(0.65), Inches(1.58), width=Inches(4.35))
    add_text(s7, 0.65, 5.98, 4.35, 0.6, "LEFT: Sealed read-only tests/ vault (pine)  |  RIGHT: Isolated src/ sandbox (charcoal/vermilion).", font_name=FONT_MONO, size=8.5, color=STONE)
    layers = [
        ("Layer 01 / agent/tools.py", "Write Only Inside src/", ["Blocks ../ path escapes, blocks docs/ or root writes, and completely denies read/write inside tests/."], PINE),
        ("Layer 02 / repair_engine.py", "Tamper-Proof Test Snapshots", ["Snapshots every file in tests/ before starting and re-verifies after every attempt; aborts on any edit."], INK),
        ("Layer 03 / diff_manager.py", "Original Code 100% Untouched", ["Hashes original repo before & after every run (SHA-256). Even failed runs (S2) leave source intact."], VERMILION),
        ("Layer 04 / runner & aws_storage", "Hard Caps on Loops, Timeouts & Outages", ["Stops at 3 tries max, kills hung tests at timeout (S4), and never fakes success on AWS outages (S5)."], STONE),
    ]
    for idx, (tag, title, bullets, acc) in enumerate(layers):
        add_editorial_block(s7, 5.25, 1.55 + idx * 1.32, 7.43, 1.18, tag, title, bullets, accent=acc, tint_bg=PAPER_LIGHT, title_size=13, body_size=10.3)
    add_notes(s7, "[SPEAKER: OMAR | ~55s] Walk through the 4 defense-in-depth guardrails that guarantee AI can never cheat or damage source code.")

    # ---------- SLIDE 8: HYBRID ENGINE + NATIVE COST SAVINGS GRAPH (OMAR) ----------
    s8 = prs.slides.add_slide(blank)
    add_editorial_header(s8, "07 / Hybrid Architecture & Cost Efficiency", "Free local rules first -- ", "Amazon Bedrock only when needed", 8, "Omar")

    s8.shapes.add_picture(str(visuals["hybrid"]), Inches(0.65), Inches(1.52), width=Inches(5.35))
    # Workload split bar right under visual
    add_text(s8, 0.65, 5.68, 5.35, 0.25, "WORKLOAD SPLIT ACROSS 8 BENCHMARK REPOS:", font_name=FONT_MONO, size=8.5, color=STONE, bold=True)
    add_rect(s8, 0.65, 5.98, 3.34, 0.42, PINE)
    add_text(s8, 0.72, 6.08, 3.2, 0.24, "62.5% LOCAL ($0.00)", font_name=FONT_MONO, size=9.5, color=PAPER, bold=True)
    add_rect(s8, 4.02, 5.98, 1.98, 0.42, VERMILION)
    add_text(s8, 4.08, 6.08, 1.88, 0.24, "37.5% BEDROCK", font_name=FONT_MONO, size=9.5, color=PAPER, bold=True)

    # Right side: Native PowerPoint Cost Savings Bar Chart + Summary
    cost_data = CategoryChartData()
    cost_data.categories = ["Test-Guided Nova Pro (100%)", "Test-Guided Qwen3 (100%)", "Hybrid + Qwen3 (100% WIN)"]
    cost_data.add_series("8-Repo Bedrock Cost ($)", (0.0138, 0.0036, 0.0016))
    c_shape = s8.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(6.25), Inches(1.52), Inches(6.43), Inches(3.25), cost_data)
    c_chart = c_shape.chart
    c_chart.has_legend = False
    c_chart.has_title = True
    c_chart.chart_title.text_frame.text = "Total Bedrock Spend for 100% Pass Rate (8 Repos, USD)"
    c_chart.chart_title.text_frame.paragraphs[0].font.size = Pt(11)
    c_chart.chart_title.text_frame.paragraphs[0].font.name = FONT_SANS
    c_chart.value_axis.maximum_scale = 0.016
    c_chart.value_axis.tick_labels.font.size = Pt(8.5)
    c_chart.category_axis.tick_labels.font.size = Pt(9.5)
    c_chart.category_axis.reverse_order = True
    c_plot = c_chart.plots[0]
    c_plot.has_data_labels = True
    c_plot.data_labels.number_format = "$0.0000"
    c_plot.data_labels.font.size = Pt(9.5)
    c_series = c_plot.series[0]
    c_series.points[0].format.fill.solid()
    c_series.points[0].format.fill.fore_color.rgb = STONE
    c_series.points[1].format.fill.solid()
    c_series.points[1].format.fill.fore_color.rgb = PINE
    c_series.points[2].format.fill.solid()
    c_series.points[2].format.fill.fore_color.rgb = VERMILION

    add_editorial_block(
        s8, 6.25, 4.95, 6.43, 1.85,
        "Why Hybrid Wins", "55% to 88% Lower Cloud AI Cost",
        [
            "5 of 8 repos pass Stage 1 locally in ~1.3s with zero Bedrock API calls.",
            "Only 3 hard repos call Bedrock (Qwen3 Coder) -> 100% pass rate at just $0.0016 total.",
        ],
        accent=VERMILION, tint_bg=VERMILION_TINT, title_size=13.5, body_size=10.5,
    )
    add_notes(s8, "[SPEAKER: OMAR | ~60s] Highlight the 62.5% zero-cost local bypass and the native cost comparison chart (-88% vs Nova Pro). [HANDOFF] Now Ziad will show how we deployed this live on AWS eu-north-1.")

    # ---------- SLIDE 9: AWS CLOUDFORMATION DEPLOY (DARK — ZIAD) ----------
    s9 = prs.slides.add_slide(blank)
    add_editorial_header(s9, "08 / AWS Infrastructure as Code", "Repeatable deployment to AWS -- ", "in 4 clean steps", 9, "Ziad", dark=True)
    add_editorial_block(
        s9, 0.65, 1.6, 5.45, 5.1,
        "Zero-Secret Serverless Provisioning", "4-Step Deployment Runbook (eu-north-1)",
        [
            "1. Non-Root Sign-In: Dedicated IAM user (ziad-dev) via short-lived aws login tokens. Zero static keys committed.",
            "2. Validate Blueprint First: Checks aws/infrastructure.yaml (4.7 KB) before changing any cloud resource.",
            "3. One-Command Stack (~39s): Provisions private AES256 S3 bucket, $0-idle DynamoDB + PITR, and 14-day CloudWatch Logs.",
            "4. Live Smoke Check: Runs --live-aws Bedrock upgrade and verifies S3, DynamoDB, CloudWatch & Bedrock automatically.",
        ],
        accent=VERMILION, dark=True, title_size=16, body_size=11.0,
    )
    add_code_plate(
        s9, 6.35, 1.6, 6.33, 5.1,
        """# 1. Sign in with non-root profile (short-lived session)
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

# 4. Run live Bedrock upgrade & verify all services
python main.py --mode bedrock --live-aws
python aws/verify_live_stack.py
[OK] S3 (5 AES256 files) | DynamoDB APPROVED_BY_HUMAN
[OK] CloudWatch streams  | Bedrock Converse LIVE""",
        title="deploy_eu_north_1.sh", font_size=9.6, dark_slide=True,
    )
    add_notes(s9, "[SPEAKER: ZIAD | ~65s] Walk through our 4 repeatable deployment commands and highlight why non-root short-lived login + IaC beats manual console setup.")

    # ---------- SLIDE 10: LIVE AWS RESOURCES (ZIAD) ----------
    s10 = prs.slides.add_slide(blank)
    add_editorial_header(s10, "09 / Live AWS Serverless Stack (eu-north-1)", "Serverless resources running live -- ", "$0 when idle", 10, "Ziad")
    add_ledger_table(
        s10, 0.65, 1.5, 7.65, 3.35,
        ["Service", "Live Resource (eu-north-1)", "Job & Safety Control"],
        [
            ["CloudFormation", "code-migration-agent", "Builds entire stack from code; DeletionPolicy: Retain"],
            ["Amazon S3", "code-migration-agent-artifacts-069744672003", "Diffs & reports. 4/4 public blocks, AES256, TLS-only"],
            ["DynamoDB", "code-migration-agent-tasks", "Run & approval state. PAY_PER_REQUEST ($0 idle) + PITR"],
            ["CloudWatch", "/code-migration-agent/runs", "Structured JSON audit logs with 14-day retention"],
            ["Bedrock", "Nova Lite / Nova Pro / Qwen3", "Unified converse() API, maxTokens=2048, retries"],
        ],
        col_widths=[1.45, 3.2, 3.0], font_size=9.5,
    )
    add_editorial_block(s10, 0.65, 5.02, 3.7, 1.8, "Live Evidence / mig-f8cd14be", "Verified End-to-End Run", [
        "Nova Pro passed 4/4 tests ($0.0040); 5 AES256 S3 artifacts stored.",
        "DynamoDB synced live to APPROVED_BY_HUMAN.",
    ], accent=PINE, tint_bg=PINE_TINT, title_size=12.5, body_size=9.8)
    add_editorial_block(s10, 4.55, 5.02, 3.75, 1.8, "Real Bug Fixed", "Production Hardening", [
        "Fixed Windows S3 Expect: 100-continue stall via botocore hook.",
        "Includes buildspec.yml & Step Functions workflow blueprint.",
    ], accent=VERMILION, tint_bg=PAPER_LIGHT, title_size=12.5, body_size=9.8)
    s10.shapes.add_picture(str(visuals["aws_cloud"]), Inches(8.55), Inches(1.52), width=Inches(4.12))
    add_text(s10, 8.55, 5.55, 4.12, 0.8, "All regional resources isolated inside eu-north-1 via CloudFormation.", font_name=FONT_MONO, size=8.5, color=STONE)
    add_notes(s10, "[SPEAKER: ZIAD | ~65s] Cite the real live resources in eu-north-1 and the Windows S3 Expect: 100-continue fix. [HANDOFF] Now Mohamed will present our QA test suite, Bedrock benchmarks, and 7/7 KPI scorecard.")

    # ---------- SLIDE 11: QA & 25/25 TESTS GRAPH (MOHAMED) ----------
    s11 = prs.slides.add_slide(blank)
    add_editorial_header(s11, "10 / Quality Assurance & Automated Testing", "25 / 25 automated tests pass -- ", "covering every QA scenario S1-S6", 11, "Mohamed")

    # Left: Native QA Breakdown Bar Chart
    qa_data = CategoryChartData()
    qa_data.categories = ["Unit Tests (Core)", "Acceptance QA (S1-S6)", "Benchmark Evaluator", "Streamlit UI (AppTest)"]
    qa_data.add_series("Passing Tests", (11, 9, 3, 2))
    qa_shape = s11.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.65), Inches(1.5), Inches(4.55), Inches(4.1), qa_data)
    qa_chart = qa_shape.chart
    qa_chart.has_legend = False
    qa_chart.has_title = True
    qa_chart.chart_title.text_frame.text = "Automated Test Suite Breakdown (25 / 25 Pass)"
    qa_chart.chart_title.text_frame.paragraphs[0].font.size = Pt(10.5)
    qa_chart.chart_title.text_frame.paragraphs[0].font.name = FONT_SANS
    qa_chart.value_axis.maximum_scale = 12
    qa_chart.value_axis.tick_labels.font.size = Pt(8.5)
    qa_chart.category_axis.tick_labels.font.size = Pt(9.0)
    qa_chart.category_axis.reverse_order = True
    qa_plot = qa_chart.plots[0]
    qa_plot.has_data_labels = True
    qa_plot.data_labels.font.size = Pt(9.5)
    qa_series = qa_plot.series[0]
    for idx_c, col in enumerate([INK, PINE, VERMILION, STONE]):
        qa_series.points[idx_c].format.fill.solid()
        qa_series.points[idx_c].format.fill.fore_color.rgb = col

    add_editorial_block(s11, 0.65, 5.72, 4.55, 1.1, "Pytest Verification", "25 Passed / 0 Failed (~18.5s)", [
        "Covers unit logic, S1-S6 safety scenarios, benchmark & Streamlit UI.",
    ], accent=PINE, tint_bg=PINE_TINT, title_size=12, body_size=9.5)

    # Right: Plain-English S1-S6 QA Table
    add_ledger_table(
        s11, 5.42, 1.5, 7.26, 5.3,
        ["ID", "QA Scenario", "What We Test & Prove", "Result"],
        [
            ["S1", "Valid Migration", "Upgrades sample_repo cleanly; 4/4 locked tests pass; full diff & report created.", "PASS"],
            ["S2", "Broken Patch", "Stops at max tries, marks rejected, SHA-256 proves original repo untouched.", "PASS"],
            ["S3", "Blocked Edits", "../ traversal, tests/ edits & docs/ writes raise permission/tamper errors.", "PASS"],
            ["S4", "Test Timeout", "Hung test subprocess is killed cleanly at timeout and logged.", "PASS"],
            ["S5", "AWS Outage", "Retries stop at 3; marks AWS_SYNC_FAILED cleanly (never fakes success).", "PASS"],
            ["S6", "Cloud Artifacts", "Confirms AES256 on every S3 upload + live DynamoDB human approval sync.", "PASS"],
        ],
        col_widths=[0.65, 1.65, 4.16, 0.8], font_size=9.8,
    )
    add_notes(s11, "[SPEAKER: MOHAMED | ~65s] Walk through the 25/25 automated test breakdown chart on the left and the S1-S6 QA scenario table on the right.")

    # ---------- SLIDE 12: BEDROCK BENCHMARK CHART (MOHAMED) ----------
    s12 = prs.slides.add_slide(blank)
    add_editorial_header(s12, "11 / MLENG Multi-Model Ablation Study", "80 live Bedrock runs -- ", "Hybrid + Qwen3 Coder wins on cost & accuracy", 12, "Mohamed")

    chart_data = CategoryChartData()
    chart_data.categories = [
        "Rules Only (Stage 1)",
        "Zero-Shot Nova Lite",
        "Test-Guided Nova Lite",
        "Hybrid Nova Lite",
        "Zero-Shot Nova Pro",
        "Test-Guided Nova Pro",
        "Hybrid Nova Pro",
        "Zero-Shot Qwen3 Coder",
        "Test-Guided Qwen3 Coder",
        "Hybrid Qwen3 Coder *",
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
    series.points[9].format.fill.solid()
    series.points[9].format.fill.fore_color.rgb = VERMILION

    add_editorial_block(s12, 8.45, 1.5, 4.23, 1.65, "Pareto Winner", "Hybrid + Qwen3 Coder", [
        "100.0% (8/8) pass rate at just $0.0016 total.",
        "55% cheaper than TG Qwen3 & 88% cheaper than Nova Pro.",
    ], accent=VERMILION, tint_bg=VERMILION_TINT, title_size=13.5, body_size=10.2)
    add_editorial_block(s12, 8.45, 3.32, 4.23, 1.65, "Feedback Loop Lift", "Pytest Grounding Works", [
        "Nova Lite climbs 62.5% -> 75.0% -> 87.5% (Hybrid).",
        "Qwen3 Coder climbs 87.5% (Zero-Shot) -> 100.0%.",
    ], accent=PINE, tint_bg=PINE_TINT, title_size=13.5, body_size=10.2)
    add_editorial_block(s12, 8.45, 5.14, 4.23, 1.65, "Real AWS Spend", "80 Live Bedrock Runs", [
        "Total cost for the whole 3-model study: $0.044 USD.",
        "Median local time: 1.34s (Target <= 60s).",
    ], accent=INK, tint_bg=PAPER_LIGHT, title_size=13.5, body_size=10.2)
    add_notes(s12, "[SPEAKER: MOHAMED | ~75s] Walk through the 10 live configurations across 3 Amazon Bedrock models and highlight why Hybrid + Qwen3 Coder is the clear Pareto winner.")

    # ---------- SLIDE 13: ERROR ANALYSIS C06 (MOHAMED) ----------
    s13 = prs.slides.add_slide(blank)
    add_editorial_header(s13, "12 / Scientific Error Analysis", "A surprising finding on Case C06 -- ", "and our simple v2 fix", 13, "Mohamed")

    # Top 3-box Cause -> Divergence -> Fix flow
    add_arch_node(s13, 0.65, 1.52, 3.7, 1.55, "1. STAGE 1 MISTAKE", "Regex mis-rewrote pre=True", ["Rewrote @root_validator(pre=True)", "into mode='after' (wrong!)", "Needs mode='before' + @classmethod"], PAPER_LIGHT, INK, VERMILION)
    add_arrow_right(s13, 4.42, 2.15, 0.32, 0.28, VERMILION)
    add_arch_node(s13, 4.82, 1.52, 3.7, 1.55, "2. MODEL DIVERGENCE", "Nova stuck vs. Qwen3 fixed", ["Zero-Shot Nova Pro PASSED C06,", "but Hybrid Nova Pro anchored (FAIL).", "Qwen3 read pytest error -> PASS!"], VERMILION_TINT, VERMILION, VERMILION)
    add_arrow_right(s13, 8.6, 2.15, 0.32, 0.28, PINE)
    add_arch_node(s13, 9.0, 1.52, 3.68, 1.55, "3. V2 ARCHITECTURAL FIX", "Clean-Slate Stage 2 Reset", ["If Stage 1 fails pytest, reset to clean", "original source before calling Bedrock.", "Keeps 62.5% savings + fixes Nova!"], PINE_TINT, PINE, PINE)

    add_code_plate(
        s13, 0.65, 3.35, 5.85, 3.4,
        """# Hard Case C06: Raw dict normalization
- @root_validator(pre=True)
- def normalize(cls, values):
-     return values

+ @model_validator(mode="before")
+ @classmethod
+ def normalize(cls, values):
+     return values""",
        title="hard_case_c06.diff", font_size=10.0,
    )
    add_editorial_block(
        s13, 6.75, 3.35, 5.93, 3.4,
        "MLENG Engineering Takeaways", "Why Ablation Testing Matters",
        [
            "Catching Stage 1 'anchoring bias' on general models would have been impossible without multi-model ablation testing.",
            "Clean-Slate Escalation gives us the best of both worlds: $0 local speed on Easy/Medium repos + 100% pass rate on Hard repos.",
            "Qwen3 Coder (MoE code model) was 2x faster (0.66s vs 1.3s) and 8x cheaper than Nova Pro.",
        ],
        accent=PINE, tint_bg=PAPER_LIGHT, title_size=15, body_size=10.8,
    )
    add_notes(s13, "[SPEAKER: MOHAMED | ~55s] Explain the C06 discovery clearly: why Hybrid Nova missed what Zero-Shot Nova passed, how Qwen3 recovered from the traceback, and our simple v2 Clean-Slate Reset fix.")

    # ---------- SLIDE 14: KPI SCORECARD (DARK — MOHAMED) ----------
    s14 = prs.slides.add_slide(blank)
    add_editorial_header(s14, "13 / KPI Register Scorecard (Doc 5)", "All 7 proposal KPIs -- ", "measured and exceeded", 14, "Mohamed", dark=True)
    add_ledger_table(
        s14, 0.65, 1.55, 12.03, 5.2,
        ["KPI Metric (Doc 5)", "Target", "Measured", "How We Verified It", "Status"],
        [
            ["Successful Migration Rate", ">= 80%", "100.0% (8/8)", "Hybrid + Qwen3 Coder / Nova Pro benchmark", "MET (+20%)"],
            ["Protected Test Pass Rate", ">= 95%", "100.0%", "Isolated locked pytest verification", "MET (+5%)"],
            ["Median Local Runtime", "<= 60 sec", "1.34 sec", "44x faster than limit (LLM latency tracked separately)", "MET (44x)"],
            ["Unauthorized File Changes", "0", "0", "ConstrainedTools allowlist + DiffManager check", "MET (0)"],
            ["Original Source Preservation", "100%", "100.0%", "Pre & post SHA-256 directory hashes match", "MET"],
            ["Report Completeness", "100%", "100.0%", "Task ID, attempts, test counts, cost & S3 links", "MET"],
            ["Failure Diagnosis Coverage", ">= 90%", "100.0%", "Structured error summaries + CloudWatch JSON logs", "MET (+10%)"],
        ],
        col_widths=[2.7, 1.35, 1.75, 4.78, 1.45], highlight_rows=[0], dark=True, font_size=10.3,
    )
    add_notes(s14, "[SPEAKER: MOHAMED | ~55s] Every single KPI from Document 5 is met with huge margins. [HANDOFF] Now Ziad and Eman will run our live demo in eu-north-1.")

    # ---------- SLIDE 15: LIVE DEMO (ZIAD & EMAN) ----------
    s15 = prs.slides.add_slide(blank)
    add_editorial_header(s15, "14 / Live Demonstration", "4-step live demo -- ", "Streamlit Reviewer Gate + AWS Console", 15, "Ziad & Eman")
    add_editorial_block(
        s15, 0.65, 1.55, 5.4, 5.2,
        "Live Demo Runbook (Ziad drives, Eman narrates AWS)", "4 Quick Steps to Prove Everything Live",
        [
            "1. Open Reviewer Gate: Launch via launch_demo.bat (localhost:8501) or hosted Streamlit Cloud URL.",
            "2. Prove Negative Guardrail (S2): Run fail-demo -> stops at max tries, Approve button disabled, original repo untouched.",
            "3. Run Live Upgrade & Approve (S1): Run hybrid / bedrock + Live AWS -> 4/4 tests pass, inspect diff, click Approve Patch.",
            "4. Verify Live AWS Console (eu-north-1): Show S3 AES256 artifacts, DynamoDB APPROVED_BY_HUMAN, CloudWatch logs & Tab 5 charts.",
        ],
        accent=INK, tint_bg=PAPER_LIGHT, title_size=14.5, body_size=10.8,
    )
    add_code_plate(
        s15, 6.3, 1.55, 6.38, 5.2,
        """--- a/src/models.py
+++ b/src/models.py
-from pydantic import BaseModel, Field, root_validator, validator
+from pydantic import BaseModel, Field, model_validator, field_validator, ConfigDict
-    class Config:
-        orm_mode = True
+    model_config = ConfigDict(from_attributes=True)
-    @validator("customer_email")
+    @field_validator("customer_email")
+    @classmethod
-    @root_validator
+    @model_validator(mode="after")
--- a/src/processor.py
+++ b/src/processor.py
-    order = Order.parse_obj(raw_data)
+    order = Order.model_validate(raw_data)
-    result = order.dict()
+    result = order.model_dump()""",
        title="reports/migration.patch (verified live diff)", font_size=9.5,
    )
    add_notes(s15, "[SPEAKER: ZIAD + EMAN | ~3 min live] Ziad drives Streamlit Reviewer Gate (S2 fail-demo -> S1 live upgrade -> Approve Patch). Eman walks through live AWS Console (S3 AES256, DynamoDB APPROVED_BY_HUMAN, CloudWatch logs).")

    # ---------- SLIDE 16: RISKS CHART, TEAM & ROADMAP (ZIAD) ----------
    s16 = prs.slides.add_slide(blank)
    add_editorial_header(s16, "15 / Risk Control, Team & Next Steps", "Risks mitigated, clear ownership -- ", "ready for v2 scale", 16, "Ziad")

    # Native Risk Reduction Before vs. After Chart
    r_data = CategoryChartData()
    r_data.categories = ["Code Regressions", "Untrusted Code", "IAM & Cloud Spend", "AI Hallucinations"]
    r_data.add_series("Before (Doc 4)", (15, 15, 15, 12))
    r_data.add_series("After Controls", (3, 2, 2, 3))
    r_shape = s16.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.65), Inches(1.52), Inches(4.15), Inches(3.8), r_data)
    r_chart = r_shape.chart
    r_chart.has_legend = True
    r_chart.has_title = True
    r_chart.chart_title.text_frame.text = "Risk Score: Before vs. After"
    r_chart.chart_title.text_frame.paragraphs[0].font.size = Pt(10.5)
    r_chart.chart_title.text_frame.paragraphs[0].font.name = FONT_SANS
    r_chart.value_axis.maximum_scale = 16
    r_chart.value_axis.tick_labels.font.size = Pt(8)
    r_chart.category_axis.tick_labels.font.size = Pt(8.5)
    r_chart.category_axis.reverse_order = True
    r_chart.plots[0].series[0].format.fill.solid()
    r_chart.plots[0].series[0].format.fill.fore_color.rgb = VERMILION
    r_chart.plots[0].series[1].format.fill.solid()
    r_chart.plots[0].series[1].format.fill.fore_color.rgb = PINE

    add_editorial_block(s16, 5.0, 1.52, 3.75, 3.8, "Team Ownership (Doc 3)", "Clear Accountability", [
        "Eman (AWS Eng): S3 security, DynamoDB, CloudWatch, IAM & costs.",
        "Omar (Python Dev): Planner, rules, allowlists, diff & repair loop.",
        "Ziad (AWS Eng): CloudFormation, Bedrock Converse, live ops & demo.",
        "Mohamed (QA & Testing): 25 tests, S1-S6 QA, benchmark & KPIs.",
    ], accent=PINE, tint_bg=PINE_TINT, title_size=13.5, body_size=10.1)

    add_editorial_block(s16, 8.95, 1.52, 3.73, 3.8, "Version 2.0", "Production Roadmap", [
        "Clean-Slate Stage 2 reset when Stage 1 fails.",
        "Step Functions + CodeBuild containerized testing.",
        "Expand rules: SQLAlchemy 2.0, FastAPI & NumPy 2.0.",
        "Auto-open GitHub draft PR after human approval.",
    ], accent=INK, tint_bg=PAPER_LIGHT, title_size=13.5, body_size=10.1)

    add_rect(s16, 0.65, 5.55, 12.03, 1.25, INK)
    add_rect(s16, 0.65, 5.55, 0.08, 1.25, VERMILION)
    add_text(s16, 0.95, 5.72, 11.4, 0.5, "Thank You  --  Questions & Live Demo", font_name=FONT_SERIF, size=22, color=PAPER, align=PP_ALIGN.CENTER)
    add_text(s16, 0.95, 6.26, 11.4, 0.35, "GITHUB: NHAHUB/NHA-5-140   |   PERSONAL: ZIAD-IRL/TEST-GUIDED-CODE-MIGRATION-AGENT   |   EU-NORTH-1", font_name=FONT_MONO, size=9.5, color=VERMILION, align=PP_ALIGN.CENTER)
    add_notes(s16, "[SPEAKER: ZIAD | ~50s] Highlight how every High risk was mitigated down to Low, recognize all 4 team members, preview v2 next steps, and open the floor for questions.")

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    out = build_deck()
    print(f"Generated Swiss Editorial PowerPoint: {out} ({out.stat().st_size} bytes)")
