"""Build the African Omics Atlas logo files from the map data.

The mark draws the African continent as a series of vertical bars, like the peaks of a spectrum or
the lanes of a chromatogram: each bar is one slice of land, so the continent is made of
measurements. The wordmark is set in Bitstream Charter (freely redistributable), converted to
outlines so the files look the same everywhere.

Program: Terminal, from the repository folder.
    python scripts/brand/make_logo.py
Needs: shapely and fontTools (pip install shapely fonttools), the Charter Type 1 fonts
(Debian/Ubuntu package fonts-bitstream-charter or xfonts-scalable), and rsvg-convert for PNGs.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.t1Lib import T1Font
from shapely.geometry import LineString, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "brand"
GEO = ROOT / "site" / "vendor" / "africa.geo.json"
FONT_DIR = Path("/usr/share/fonts/X11/Type1")
BOLD, ROMAN = "c0632bt_", "c0648bt_"   # CharterBT-Bold, CharterBT-Roman

INK = "#174a7c"        # site accent
TEXT = "#191919"
PAPER = "#fbfaf7"
INK_DARK = "#8fbdf2"
TEXT_DARK = "#efefef"
PAPER_DARK = "#0b0b0b"
N_BARS = 23
SMALL_BARS = 13   # fewer, wider bars stay legible at 16 to 32 pixels


def mark_paths(size: float, n_bars: int = None) -> tuple[list[tuple[float, float, float, float]], float, float]:
    """Capsules (x, y, w, h) in a size x size box."""
    feats = json.loads(GEO.read_text(encoding="utf-8"))["features"]
    land = unary_union([shape(f["geometry"]) for f in feats]).buffer(0)
    minx, miny, maxx, maxy = land.bounds
    w, h = maxx - minx, maxy - miny
    scale = size / max(w, h)
    ox = (size - w * scale) / 2
    oy = (size - h * scale) / 2
    n = n_bars or N_BARS
    step = w / n
    bar = step * (0.62 if n == N_BARS else 0.74)
    caps = []
    for i in range(n):
        x = minx + step * (i + 0.5)
        cut = land.intersection(LineString([(x, miny - 1), (x, maxy + 1)]))
        parts = getattr(cut, "geoms", [cut])
        for seg in parts:
            if seg.is_empty or seg.geom_type != "LineString":
                continue
            ys = [p[1] for p in seg.coords]
            lo, hi = min(ys), max(ys)
            if hi - lo < bar * 1.2:   # drop slivers and tiny islands; a bar must read as a bar
                continue
            X = ox + (x - minx - bar / 2) * scale
            Y = oy + (maxy - hi) * scale
            caps.append((round(X, 2), round(Y, 2), round(bar * scale, 2), round((hi - lo) * scale, 2)))
    return caps, bar * scale, size


def mark_svg_elements(caps, color: str) -> str:
    return "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{w / 2:.2f}" fill="{color}"/>' for x, y, w, h in caps)


def text_path(text: str, font_file: str, size: float, x: float, y: float, tracking: float = 0) -> tuple[str, float]:
    """SVG path data for text set at baseline (x, y); returns (d, advance width)."""
    t1 = T1Font(str(FONT_DIR / f"{font_file}.pfb"))
    t1.parse()
    gs = t1.getGlyphSet()
    afm = (FONT_DIR / f"{font_file}.afm").read_text(encoding="latin-1").splitlines()
    widths, names, kern = {}, {}, {}
    for line in afm:
        if line.startswith("C "):
            parts = dict(p.strip().split(" ", 1) for p in line.split(";") if p.strip() and " " in p.strip())
            code, wx, n = int(parts["C"]), float(parts["WX"]), parts["N"]
            widths[n] = wx
            if code > 0:
                names[chr(code)] = n
        elif line.startswith("KPX "):
            _, a, b, v = line.split()
            kern[(a, b)] = float(v)
    k = size / 1000
    pen = SVGPathPen(gs)
    cursor, prev = 0.0, None
    for ch in text:
        n = names.get(ch, "space")
        if prev:
            cursor += kern.get((prev, n), 0)
        if n != "space":
            gs[n].draw(TransformPen(pen, (k, 0, 0, -k, x + cursor * k, y)))
        cursor += widths[n] + tracking
        prev = n
    return pen.getCommands(), cursor * k


def write(name: str, svg: str) -> Path:
    p = OUT / f"{name}.svg"
    p.write_text(svg, encoding="utf-8")
    return p


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    caps, _, S = mark_paths(100)
    # 1. Mark alone (square), light and dark
    for suffix, color in (("", INK), ("-dark", INK_DARK)):
        write(f"aoa-mark{suffix}", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="African Omics Atlas">'
              f'<title>African Omics Atlas</title>{mark_svg_elements(caps, color)}</svg>')
    small, _, _ = mark_paths(100, SMALL_BARS)
    for suffix, color in (("", INK), ("-dark", INK_DARK)):
        write(f"aoa-mark-small{suffix}", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="African Omics Atlas">'
              f'<title>African Omics Atlas</title>{mark_svg_elements(small, color)}</svg>')
    # 2. Favicon: the mark on a rounded tile so it reads at 16 px
    tile_caps, _, _ = mark_paths(76, SMALL_BARS)
    write("favicon", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="18" fill="#174a7c"/>'
          f'<g transform="translate(12,12)">{mark_svg_elements(tile_caps, "#ffffff")}</g></svg>')
    # 3. Horizontal lockup: mark + wordmark (+ tagline variant), light and dark
    for suffix, ink, txt, sub in (("", INK, TEXT, "#666666"), ("-dark", INK_DARK, TEXT_DARK, "#9c9c9c")):
        d1, w1 = text_path("African Omics Atlas", BOLD, 46, 118, 62)
        write(f"aoa-logo{suffix}", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {int(118 + w1 + 6)} 100" role="img" aria-label="African Omics Atlas">'
              f'<title>African Omics Atlas</title>{mark_svg_elements(caps, ink)}<path d="{d1}" fill="{txt}"/></svg>')
        d1, w1 = text_path("African Omics Atlas", BOLD, 46, 118, 52)
        d2, w2 = text_path("Open catalog of omics research involving Africa", ROMAN, 17.5, 119, 80)
        width = int(118 + max(w1, w2) + 6)
        write(f"aoa-logo-tagline{suffix}", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 100" role="img" aria-label="African Omics Atlas: open catalog of omics research involving Africa">'
              f'<title>African Omics Atlas</title>{mark_svg_elements(caps, ink)}<path d="{d1}" fill="{txt}"/><path d="{d2}" fill="{sub}"/></svg>')
    # 4. Social card 1200 x 630 for link previews
    big, _, _ = mark_paths(360)
    d1, w1 = text_path("African Omics Atlas", BOLD, 64, 470, 290)
    d2, _ = text_path("Who leads, measures, holds and funds", ROMAN, 30, 472, 350)
    d3, _ = text_path("omics research involving Africa", ROMAN, 30, 472, 392)
    write("social-card", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630"><rect width="1200" height="630" fill="{PAPER}"/>'
          f'<g transform="translate(70,135)">{mark_svg_elements(big, INK)}</g><path d="{d1}" fill="{TEXT}"/>'
          f'<path d="{d2}" fill="#444444"/><path d="{d3}" fill="#444444"/><rect x="472" y="420" width="120" height="4" fill="{INK}"/></svg>')
    # PNG renders
    if shutil.which("rsvg-convert"):
        for name, w in (("favicon", 32), ("favicon", 180), ("favicon", 512), ("aoa-mark", 1024), ("aoa-logo", 1600),
                        ("aoa-logo-dark", 1600), ("aoa-logo-tagline", 2000), ("social-card", 1200)):
            out = OUT / (f"{name}-{w}.png" if name == "favicon" else f"{name}.png")
            subprocess.run(["rsvg-convert", "-w", str(w), "-o", str(out), str(OUT / f"{name}.svg")], check=True)
    print(f"Logo files written to {OUT.relative_to(ROOT)}: {', '.join(sorted(p.name for p in OUT.iterdir()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
