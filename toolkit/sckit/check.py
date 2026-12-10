"""The geometry half of ./check, run in sckit-geom.

python -m sckit.check prepare WORK PATH...   mesh, rules and support checks; laid-flat STLs for the slicer
python -m sckit.check report WORK            adds the slicer results, prints the Markdown report, exit 1 on a fail
"""

import glob
import json
import os
import pathlib
import sys

from . import inlay_check, mesh_check, support_check
from .mesh import drop_to_bed, load
from .rules import rules as load_rules

SKIP = {".git", "node_modules", "__pycache__", ".venv"}


def find(paths):
    """Every STL and 3MF under the given files and folders, skipping tool folders such as .git."""
    out = []
    for p in map(pathlib.Path, paths):
        if p.is_file():
            out.append(p)
            continue
        for f in sorted(p.rglob("*")):
            if f.suffix.lower() in (".stl", ".3mf") and not (set(f.relative_to(p).parts) & SKIP):
                out.append(f)
    return out


def key(f, base):
    """A flat file name for `f`, unique within `base` (sub/dir/Part.stl becomes sub__dir__Part)."""
    try:
        rel = f.resolve().relative_to(base)
    except ValueError:
        rel = pathlib.Path(f.name)
    return str(rel.with_suffix("")).replace(os.sep, "__")


def prepare(work, paths):
    """Run the mesh, rules and support checks on every file; write WORK/geom.json and laid-flat STLs.

    The printers and slicer settings come from the rules of the folder checked, for slice.sh to read.
    """
    import trimesh

    work = pathlib.Path(work)
    (work / "stl").mkdir(parents=True, exist_ok=True)
    files = find(paths)
    base = pathlib.Path(os.path.commonpath([str(pathlib.Path(p).resolve()) for p in paths]))
    base = base if base.is_dir() else base.parent
    top = load_rules(base)
    (work / "printers.txt").write_text("\n".join(top["printers"]) + "\n")
    (work / "slice.env").write_text(
        f'MATERIAL="{top["material"]}"\nWALLS={top["walls"]}\nINFILL={top["infill_percent"]}\nLAYER={top["layer_mm"]}\n'
    )
    rows = []
    for f in files:
        r = load_rules(f)
        row = {
            "file": str(f.resolve().relative_to(base)) if f.resolve().is_relative_to(base) else f.name,
            "key": key(f, base),
            "max_support_share": r["max_support_share"],
        }
        try:
            meshes = load(f)
            row["mesh"] = mesh_check.check(meshes, r)
            row["rules"] = inlay_check.check(meshes, r)
            row["support"] = support_check.check(meshes, r)
            trimesh.util.concatenate(drop_to_bed(meshes)).export(work / "stl" / f"{row['key']}.stl")
        except Exception as e:  # a file that will not load is a failed check, not a crash
            row["error"] = f"{type(e).__name__}: {e}"
        rows.append(row)
        print(f"checked {row['file']}", file=sys.stderr)
    (work / "geom.json").write_text(json.dumps(rows, indent=1))


def slicer_results(work, part):
    """{printer: {"ok", "problems", "g", "sup_g"}} from slice.sh's output."""
    out = {}
    for d in sorted(glob.glob(os.path.join(work, "slice", "*"))):
        name = pathlib.Path(d, "name.txt").read_text().strip() if os.path.exists(os.path.join(d, "name.txt")) else d
        if os.path.exists(os.path.join(d, "error.txt")):
            out[name] = {"ok": False, "problems": [pathlib.Path(d, "error.txt").read_text().strip()]}
            continue
        res: dict = {"ok": True, "problems": []}
        for s in (0, 1):
            o = os.path.join(d, f"sup{s}", part)
            rj = os.path.join(o, "result.json")
            if not os.path.exists(rj):
                res["ok"] = False
                res["problems"].append(f"{'with' if s else 'without'} supports: did not slice")
                continue
            with open(rj) as fh:
                j = json.load(fh)
            if j.get("return_code") != 0:
                res["ok"] = False
                res["problems"].append(f"{'with' if s else 'without'} supports: {j.get('error_string')}")
            warns = [w.get("msg", w) if isinstance(w, dict) else w for w in j.get("warnings", [])]
            warns += [p.get("warning_message") for p in j.get("sliced_plates", []) if p.get("warning_message")]
            if s == 0 and warns:
                res["ok"] = False
                res["problems"] += [f"warning: {w}" for w in warns]
            st = glob.glob(os.path.join(o, "*.statistics.json"))
            if st:
                with open(st[0]) as fh:
                    summ = json.load(fh)["summary"]
                g = sum(f["weight"] for f in summ["filaments"])
                sg = sum(f["support"]["weight"] for f in summ["filaments"])
                res["g" if s == 0 else "sup_g"] = round(sg if s else g, 1)
        out[name] = res
    return out


def report(work):
    """Print the Markdown report from WORK/geom.json and the slicer output; return 1 if any file fails."""
    rows: list[dict] = json.loads(pathlib.Path(work, "geom.json").read_text())
    sliced = os.path.isdir(os.path.join(work, "slice"))
    lines = [
        "# Print check",
        "",
        "| File | Mesh | Print rules | Support | Slicer | Result |",
        "|---|---|---|---|---|---|",
    ]
    problems, failed = [], 0
    for row in rows:
        mark = {}
        if "error" in row:
            mark = dict.fromkeys(("mesh", "rules", "support", "slicer"), "error")
            probs = [row["error"]]
        else:
            probs = []
            for k in ("mesh", "rules", "support"):
                p = row[k]["problems"]
                mark[k] = "fail" if p else "ok"
                probs += p
            if row["rules"]["faces"]:
                mark["rules"] += " (inlays)"
            if sliced:
                sr = slicer_results(work, row["key"])
                okn = sum(v["ok"] for v in sr.values())
                for name, v in sr.items():
                    probs += [f"{name}: {p}" for p in v["problems"]]
                    g, sg = v.get("g"), v.get("sup_g")
                    if g and sg is not None and sg > row["max_support_share"] * g:
                        probs.append(
                            f"{name}: supports weigh {sg} g for a {g} g part "
                            f"(over {row['max_support_share']:.0%}): turn it or give it a flat face"
                        )
                        v["ok"] = False
                        okn -= 1
                first: dict = next(iter(sr.values()), {})
                mark["slicer"] = f"{okn}/{len(sr)} printers" + (f", {first['g']} g" if first.get("g") else "")
                if okn < len(sr):
                    mark["slicer"] = "fail: " + mark["slicer"]
            else:
                mark["slicer"] = "skipped"
        bad = bool(probs)
        failed += bad
        line = (
            f"| {row['file']} | {mark['mesh']} | {mark['rules']} | {mark['support']} | {mark['slicer']} | "
            f"{'**FAIL**' if bad else 'pass'} |"
        )
        lines.append(line)
        problems += [f"- {row['file']}: {p}" for p in probs]
    lines += ["", f"{len(rows) - failed} of {len(rows)} passed."]
    if problems:
        lines += ["", "## Problems", "", *problems]
    print("\n".join(lines))
    return 1 if failed or not rows else 0


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(sys.argv[2], sys.argv[3:])
    else:
        sys.exit(report(sys.argv[2]))
