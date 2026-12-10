"""Mesh and print-rule checks on one STL or 3MF, in the orientation it is printed in (dropped onto the bed).

closed     every part is watertight, with consistent winding and outward normals
bed        it fits the bed, and rests on it with enough contact (rules: bed_mm, min_bed_contact_mm2)
thin       volume of walls under one line (rules: line_mm, max_thin_mm3); the slicer drops these
holes      holes narrower than min_hole_mm close up when printed
overhang   downward area steeper than 45 degrees off the bed (information: support or bridges)
"""

import numpy as np
from shapely.geometry import Polygon

from .geom import opening
from .mesh import drop_to_bed, layers


def check(meshes, rules, step=0.5):
    """Check a list of meshes printed together.

    Args:
        meshes: trimesh meshes, in print orientation (they are dropped onto z = 0 first).
        rules: the print rules (sckit.rules.rules()).
        step: mm between the cross-sections used for the thin-wall and hole checks.

    Returns:
        {"closed", "size", "bed_contact_mm2", "thin_mm3", "overhang_mm2", "problems": [text, ...]}.

    """
    meshes = drop_to_bed(meshes)
    r: dict = {}
    bad: list[str] = []
    open_ = [i for i, m in enumerate(meshes) if not (m.is_watertight and m.is_winding_consistent)]
    inside_out = [i for i, m in enumerate(meshes) if m.is_watertight and m.volume < 0]
    r["closed"] = not open_ and not inside_out
    if open_:
        bad.append(f"{len(open_)} part(s) not closed")
    if inside_out:
        bad.append(f"{len(inside_out)} part(s) inside out (normals point in)")
    lo = np.min([m.bounds[0] for m in meshes], axis=0)
    hi = np.max([m.bounds[1] for m in meshes], axis=0)
    ext = hi - lo
    r["size"] = [round(float(v), 1) for v in ext]
    bx, by = sorted(rules["bed_mm"], reverse=True)
    xy = sorted(ext[:2], reverse=True)
    if xy[0] > bx or xy[1] > by:
        bad.append(f"does not fit a {bx} x {by} mm bed")
    w = rules["line_mm"]
    thin, worst, small_holes, contact = 0.0, (0.0, 0.0), [], 0.0
    for i, (z, s) in enumerate(layers(meshes, step, start=0.1)):
        if s is None:
            continue
        if i == 0:
            contact = s.area
        lost = s.difference(s.buffer(-w / 2, join_style=1).buffer(w / 2, join_style=1)).buffer(-0.03).buffer(0.03).area
        thin += lost * step
        if lost > worst[0]:
            worst = (lost, z)
        for p in getattr(s, "geoms", [s]):
            for ring in getattr(p, "interiors", []):
                h = Polygon(ring)
                if h.area > 0.01 and opening(h, 0.05) < rules["min_hole_mm"]:
                    small_holes.append(round(z, 1))
    r["bed_contact_mm2"] = round(float(contact), 1)
    if contact < rules["min_bed_contact_mm2"]:
        bad.append(f"rests on {contact:.1f} mm2 of the bed (min {rules['min_bed_contact_mm2']}): turn it or add a flat")
    r["thin_mm3"] = round(float(thin), 1)
    if thin > rules["max_thin_mm3"] and worst[0] > 1.0:
        bad.append(f"{thin:.1f} mm3 of walls under {w} mm (worst {worst[0]:.2f} mm2 at z {worst[1]:.1f})")
    if small_holes:
        bad.append(f"holes under {rules['min_hole_mm']} mm at z {sorted(set(small_holes))[:5]}")
    over = 0.0
    for m in meshes:
        nz, zc = m.face_normals[:, 2], m.triangles_center[:, 2]
        over += float(m.area_faces[(nz < -np.cos(np.radians(45))) & (zc > 0.3)].sum())
    r["overhang_mm2"] = round(over, 1)
    r["problems"] = bad
    return r
