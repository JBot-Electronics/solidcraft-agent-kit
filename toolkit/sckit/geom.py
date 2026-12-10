"""Flat shapes (shapely, mm, y up): to SVG for SolidCraft's sketch.insert_svg, and the printability fixer."""

from shapely.geometry import Polygon
from shapely.ops import unary_union

SIMPLIFY = 0.01  # mm: points this close to a straight line are dropped; no printer shows them, CAD pays for them


def to_svg(shape, tolerance=SIMPLIFY):
    """(svg, at_x, at_y, width) for sketch.insert_svg with align center."""
    if tolerance:
        shape = shape.simplify(tolerance, preserve_topology=True)
    x0, y0, x1, y1 = shape.bounds
    w, h = x1 - x0, y1 - y0
    d = []
    for p in getattr(shape, "geoms", [shape]):
        for ring in [p.exterior, *p.interiors]:
            d.append("M" + " L".join(f"{x - x0:.3f},{y1 - y:.3f}" for x, y in ring.coords[:-1]) + " Z")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.3f} {h:.3f}">'
        f'<path fill="#000" fill-rule="evenodd" d="{" ".join(d)}"/></svg>'
    )
    return svg, (x0 + x1) / 2, (y0 + y1) / 2, w


def thinnest(shape, width=0.42):
    """Area (mm2) of strokes narrower than `width` (one nozzle line by default): the slicer drops these."""
    return shape.difference(shape.buffer(-width / 2, 16).buffer(width / 2, 16)).area


def opening(poly, step=0.05):
    """Width of a shape's thinnest strokes: the widest morphological opening that keeps 90 % of its area."""
    w = 0.0
    for k in range(1, 80):
        t = k * step
        if poly.buffer(-t / 2).buffer(t / 2).area < 0.9 * poly.area:
            break
        w = t
    return w


def _count(shape):
    return 0 if shape.is_empty else len(getattr(shape, "geoms", [shape]))


def _safe_cut(before, after):
    """Tell whether a cut may open a gap: only only if it neither splits the part nor leaves strokes under one line."""
    return _count(after) <= _count(before) and thinnest(after) <= thinnest(before) + 0.05


def printable(colours, line=None, gap=None, hole=None, rules=None):
    """Make multi-colour artwork printable. `colours` maps a colour name to its shape; the same keys come back.

    - a stroke under `line` grows evenly towards it, by at most max_grow_mm per side (an even grow keeps the look;
      growing only the thin bits makes bumps); wider strokes stay as drawn
    - every gap between two parts, of any colours, is kept at least `gap` wide: small parts keep their shape,
      the larger neighbour gives way
    - a hole inside a part narrower than `hole` opens up evenly
    It never splits or slivers a part: what it cannot fix (artwork too small for the rules) is left for the check.
    """
    if rules is None:
        from .rules import rules as load

        rules = load()
    line = line or rules["min_line_mm"]
    gap = gap or rules["min_gap_mm"]
    hole = hole or rules["min_hole_mm"]
    pieces = []
    for k, g in colours.items():
        for p in [] if g.is_empty else getattr(g, "geoms", [g]):
            grow = min(rules["max_grow_mm"], max(0.0, (line - opening(p)) / 2))
            pieces.append([k, p.buffer(grow, 32) if grow > 0 else p])
    pieces.sort(key=lambda kp: kp[1].area)
    for i in range(len(pieces)):
        for j in range(i + 1, len(pieces)):
            if pieces[i][1].distance(pieces[j][1]) < gap:
                cut = pieces[j][1].difference(pieces[i][1].buffer(gap + 0.01, 16))
                if _safe_cut(pieces[j][1], cut):
                    pieces[j][1] = cut
    for kp in pieces:
        p = kp[1]
        for q in list(getattr(p, "geoms", [p])):
            for ring in q.interiors:
                h = Polygon(ring)
                w = opening(h)
                if w < hole:
                    cut = p.difference(h.buffer((hole - w) / 2 + 0.04, 32))
                    if _safe_cut(p, cut):
                        p = cut
        kp[1] = p
    return {k: unary_union([p for c, p in pieces if c == k] or [Polygon()]) for k in colours}
