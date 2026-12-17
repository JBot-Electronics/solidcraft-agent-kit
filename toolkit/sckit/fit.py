"""Fit check: the least gap between printed parts at their worst printed size.

python -m sckit.fit fit.yaml     prints a PASS/FAIL/UNKNOWN table, writes fit.json beside it; exit 1 unless all pass

fit.yaml (paths relative to it):
    parts: {Box: out/Box.stl, Lid: out/Lid.stl}
    moving: [[Box, Lid]]                       pairs that move against each other
    contact: [[Box, Lid, "pin seats in bore"]] contacts meant to be there, with why
    bought: [Bearing*]                          parts that are not printed, so do not grow
Each printed part grows by print_allowance per side (rules/fits.yaml). A moving pair must keep run_gap after that
growth; parts that do not move may touch but not overlap. Curved outlines are faceted in a mesh, so every
comparison allows measure_tol. A run that measured nothing is UNKNOWN, never PASS.
"""

import fnmatch
import json
import pathlib
import sys

import numpy as np

from . import trace
from .rules import fits

SAMPLES = 6000


def load(path):
    """One trimesh from an STL or 3MF file."""
    import trimesh

    m = trimesh.load(path, force="mesh")
    return m


def gap(a, b):
    """Least distance between two meshes, negative if they overlap (sampled surface points, both ways)."""
    import trimesh

    best = np.inf
    for p, q in ((a, b), (b, a)):
        pts = np.vstack([p.vertices, trimesh.sample.sample_surface_even(p, SAMPLES, seed=1)[0]])
        if q.is_watertight and q.contains(pts).any():
            return -1.0
        _, d, _ = trimesh.proximity.closest_point(q, pts)
        best = min(best, float(d.min()))
    return best


def near(a, b, search):
    """True if the bounding boxes of a and b come within search of each other."""
    lo = np.maximum(a.bounds[0], b.bounds[0])
    hi = np.minimum(a.bounds[1], b.bounds[1])
    return bool((lo - hi <= search).all())


def has(pairs, a, b):
    """The first entry of pairs that matches a and b either way round (glob names), else None."""
    for x in pairs:
        if (fnmatch.fnmatch(a, x[0]) and fnmatch.fnmatch(b, x[1])) or (
            fnmatch.fnmatch(a, x[1]) and fnmatch.fnmatch(b, x[0])
        ):
            return x
    return None


def check(cfg_path, table=None):
    """The fit rows for one fit.yaml: dicts with a, b, kind, gap, worst, need, result."""
    import yaml

    cfg_path = pathlib.Path(cfg_path)
    cfg = yaml.safe_load(cfg_path.read_text()) or {}
    t = table or fits()
    allow, need_run, tol = t["print_allowance"], t["run_gap"], t["measure_tol"]
    meshes, rows = {}, []
    for name, rel in (cfg.get("parts") or {}).items():
        f = cfg_path.parent / rel
        if not f.exists():
            rows.append(dict(a=name, b="-", kind="missing", gap=None, worst=None, need=None, result="UNKNOWN"))
            continue
        meshes[name] = load(f)
    names = sorted(meshes)
    bought = cfg.get("bought") or []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            if not near(meshes[a], meshes[b], t["search"]):
                continue
            d = gap(meshes[a], meshes[b])
            grow = sum(0.0 if any(fnmatch.fnmatch(n, g) for g in bought) else allow for n in (a, b))
            row = dict(a=a, b=b, gap=round(d, 3))
            c = has(cfg.get("contact") or [], a, b)
            if c:
                row.update(kind=f"contact: {c[2]}", worst=round(d, 3), need=0.0, result="PASS")
            elif has(cfg.get("moving") or [], a, b):
                w = d - grow
                row.update(kind="moving", worst=round(w, 3) + 0.0, need=need_run)
                row["result"] = "PASS" if w >= need_run - tol else "FAIL"
            else:
                row.update(kind="fixed", worst=round(d, 3), need=0.0)
                row["result"] = "PASS" if d >= -tol else "FAIL"
            rows.append(row)
    if not rows:
        rows.append(dict(a="-", b="-", kind="nothing measured", gap=None, worst=None, need=None, result="UNKNOWN"))
    return rows


def table(rows):
    """The rows as a Markdown table."""
    out = ["| Pair | Kind | Drawn gap | Worst gap | Needs | Result |", "|---|---|---|---|---|---|"]
    for r in rows:
        f = ["-" if r[k] is None else f"{r[k]:.2f}" for k in ("gap", "worst", "need")]
        out.append(f"| {r['a']} x {r['b']} | {r['kind']} | {f[0]} | {f[1]} | {f[2]} | {r['result']} |")
    return "\n".join(out)


def main(argv):
    """Check each fit.yaml given; exit 1 unless every row passes."""
    bad = 0
    for p in argv:
        rows = check(p)
        print(f"# Fit: {p}\n\n{table(rows)}\n")
        out = pathlib.Path(p).with_name(pathlib.Path(p).stem + ".json")
        out.write_text(json.dumps({"rows": rows}, indent=1) + "\n")
        cfg = pathlib.Path(p)
        import yaml

        parts = [cfg.parent / v for v in (yaml.safe_load(cfg.read_text()) or {}).get("parts", {}).values()]
        trace.record(out, [cfg, *[x for x in parts if x.exists()]])
        bad += any(r["result"] != "PASS" for r in rows)
    return 1 if bad or not argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
