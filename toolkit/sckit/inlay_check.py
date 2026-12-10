"""Inlay checks on a multi-body 3MF.

The largest body is the part, every other body is a colour inlay. For each face
that carries inlays (the bed face, the top, or inside), it measures the inlay depth, the thinnest stroke, the narrowest
gap of body colour between inlay pieces, and the narrowest hole inside a piece, against the print rules.
"""

import collections
import itertools

from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union

from .geom import opening


def faces(meshes):
    """{face: (depths, pieces)} for 'bed', 'top' and 'inside' inlays."""
    body = max(meshes, key=lambda m: abs(m.volume))
    z0, z1 = body.bounds[0][2], body.bounds[1][2]
    out: dict = collections.defaultdict(lambda: ([], []))
    for m in meshes:
        if m is body:
            continue
        a, b = m.bounds[0][2], m.bounds[1][2]
        side = "bed" if a - z0 < 0.05 else ("top" if b > (z0 + z1) / 2 else "inside")
        sec = m.section([0, 0, 1], [0, 0, (a + b) / 2])
        if sec is None:
            continue
        p, T = sec.to_2D()
        poly = affinity.affine_transform(
            unary_union(p.polygons_full), [T[0][0], T[0][1], T[1][0], T[1][1], T[0][3], T[1][3]]
        )
        out[side][0].append(b - a)
        out[side][1].extend(getattr(poly, "geoms", [poly]))
    return dict(out)


def check(meshes, rules):
    """{"faces": [{face, depth, line, gap, hole}], "problems": [...]}; empty for a single body."""
    if len(meshes) < 2:
        return {"faces": [], "problems": []}
    rows, bad = [], []
    for side, (depths, polys) in faces(meshes).items():
        merged = unary_union(polys)
        pieces = list(getattr(merged, "geoms", [merged]))
        line = min((opening(p) for p in polys if p.area > 0.05), default=9.0)
        gap = min((a.distance(b) for a, b in itertools.combinations(pieces, 2)), default=9.0)
        hole = min((opening(Polygon(h)) for p in pieces for h in p.interiors), default=9.0)
        depth = min(depths)
        rows.append(
            {
                "face": side,
                "depth": round(depth, 2),
                "line": round(line, 2),
                "gap": round(gap, 2),
                "hole": round(hole, 2),
            }
        )
        if depth < rules["inlay_depth_mm"] - 0.05:
            bad.append(f"{side} inlay {depth:.2f} mm deep (min {rules['inlay_depth_mm']})")
        if line < rules["min_line_mm"] - 0.15:  # the opening test reads tips and corners a little thin
            bad.append(f"{side} inlay lines {line:.2f} mm (min {rules['min_line_mm']})")
        if gap < rules["min_gap_mm"] - 0.02:
            bad.append(f"{side} inlay gaps {gap:.2f} mm (min {rules['min_gap_mm']})")
        if hole < rules["min_hole_mm"] - 0.02:
            bad.append(f"{side} inlay holes {hole:.2f} mm (min {rules['min_hole_mm']})")
    return {"faces": rows, "problems": bad}
