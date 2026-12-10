"""Load printable meshes (STL or 3MF) and cut them into layers."""

import numpy as np
from shapely import make_valid
from shapely.ops import unary_union


def load(path):
    """The parts of a file as trimesh meshes, in the file's own placement (a 3MF keeps one mesh per body)."""
    import trimesh

    scene = trimesh.load(str(path), force="scene")
    # a scene keeps each body as its own mesh, so a 3MF's inlays stay apart from the part
    return [g for g in scene.dump() if len(g.faces)]  # type: ignore[attr-defined]


def drop_to_bed(meshes):
    """Move the parts together so the lowest point sits on z = 0, as a slicer does."""
    z0 = min(m.bounds[0][2] for m in meshes)
    out = []
    for m in meshes:
        m = m.copy()
        m.apply_translation([0, 0, -z0])
        out.append(m)
    return out


def layers(meshes, step, start=None):
    """[(z, shapely outline of every part at z)] from z = start (half a step by default) to the top."""
    top = max(m.bounds[1][2] for m in meshes)
    zs = np.arange(step / 2 if start is None else start, top, step)
    per = []
    for m in meshes:
        secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=zs)
        per.append(
            [make_valid(unary_union([make_valid(q) for q in s.polygons_full])) if s is not None else None for s in secs]
        )
    out = []
    for i, z in enumerate(zs):
        polys = [q for q in (p[i] for p in per) if q is not None and not q.is_empty]
        out.append((float(z), unary_union(polys) if polys else None))
    return out
