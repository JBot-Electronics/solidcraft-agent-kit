"""Text as print-safe outlines (shapely, mm), from any TrueType/OpenType font you point it at.

No font ships with the kit: pass `font=` or set "font" in print_rules.json (or SCKIT_FONT). Small round parts
(dots of i, j, '.', ':') grow to `dot` mm and are pushed clear of their letter, so a 0.4 mm nozzle keeps them.

    shape = outline("OPEN", cap_h=5, cx=0, cy=0, font="/fonts/MyFont.ttf")
"""

import math
import os

from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points, unary_union

DOT = 0.84  # mm: smallest dot (two lines)
CLEAR = 0.3  # mm: kept between a dot and its letter
SMALL = 0.45  # mm2: parts smaller than this are dots


def _font(path):
    from fontTools.ttLib import TTFont

    path = path or os.environ.get("SCKIT_FONT")
    if not path:
        from .rules import rules

        path = rules().get("font")
    if not path:
        raise LookupError('no font set: pass font=, set SCKIT_FONT, or "font" in print_rules.json')
    return TTFont(path)


def _glyphs(font, text):
    from fontTools.pens.basePen import BasePen

    class Flat(BasePen):
        """Collects each contour as points, curves cut into 8 straight steps."""

        def __init__(self, gs):
            super().__init__(gs)
            self.shape, self.cur = Polygon(), []

        def _moveTo(self, p):
            self.cur = [p]

        def _lineTo(self, p):
            self.cur.append(p)

        def _curve(self, ctrl):
            for i in range(1, 9):
                t, pts = i / 8, list(ctrl)
                while len(pts) > 1:  # de Casteljau
                    pts = [
                        ((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1])
                        for a, b in zip(pts, pts[1:], strict=False)
                    ]
                self.cur.append(pts[0])

        def _qCurveToOne(self, p1, p2):
            self._curve([self.cur[-1], p1, p2])

        def _curveToOne(self, p1, p2, p3):
            self._curve([self.cur[-1], p1, p2, p3])

        def _closePath(self):
            if len(self.cur) > 2:
                self.shape = self.shape.symmetric_difference(Polygon(self.cur).buffer(0))
            self.cur = []

        _endPath = _closePath

    gs, cmap = font.getGlyphSet(), font.getBestCmap()
    out = []
    for ch in text:
        name = cmap.get(ord(ch))
        if name is None:
            raise KeyError(f"the font has no {ch!r}")
        pen = Flat(gs)
        gs[name].draw(pen)
        out.append((pen.shape, gs[name].width))
    return out


def is_dot(p):
    """Tell whether a part is a dot (of i, j, '.', ':') at any text size."""
    x0, y0, x1, y1 = p.bounds
    return p.area < SMALL or max(x1 - x0, y1 - y0) < 1.8


def grow_dots(shape, dot=DOT, clear=CLEAR):
    """Grow every dot to at least `dot` mm and push it `clear` mm away from its letter."""
    polys = list(getattr(shape, "geoms", [shape]))
    letters = [p for p in polys if not is_dot(p)]
    rest, out = unary_union(letters), list(letters)
    for p in polys:
        if not is_dot(p):
            continue
        c = p.centroid
        d = p if p.area >= math.pi * (dot / 2) ** 2 else Point(c.x, c.y).buffer(dot / 2, 32)
        for _ in range(8):
            gap = rest.distance(d)
            if gap >= clear or rest.is_empty:
                break
            a, b = nearest_points(rest, d)
            dx, dy = b.x - a.x, b.y - a.y
            n = math.hypot(dx, dy)
            if n < 1e-6:
                a, _ = nearest_points(rest, d.centroid)
                dx, dy = d.centroid.x - a.x, d.centroid.y - a.y
                n = math.hypot(dx, dy) or 1.0
            step = clear + 0.02 - gap
            d = affinity.translate(d, dx / n * step, dy / n * step)
        out.append(d)
    return unary_union(out)


def outline(text, cap_h, cx=0.0, cy=0.0, font=None, grow=0.0):
    """Text centred at (cx, cy) with cap height cap_h mm. grow thickens every stroke by that much per side."""
    f = _font(font)
    cap = getattr(f["OS/2"], "sCapHeight", 0) or 0.7 * f["head"].unitsPerEm
    k = cap_h / cap
    parts, x = [], 0.0
    for g, adv in _glyphs(f, text):
        if not g.is_empty:
            parts.append(affinity.translate(g, x, 0))
        x += adv + 2 * grow / k
    shape = affinity.scale(unary_union(parts), k, k, origin=(0, 0))
    shape = affinity.translate(shape, cx - x * k / 2, cy - cap_h / 2)
    if grow:
        shape = shape.buffer(grow, 16)
    return grow_dots(shape).simplify(0.005)
