"""SolidCraft command-script steps, and a runner for `solidcraft-cli run`.

Steps are plain dicts ({"command", "params"}), so a build is a list you can print, diff and save as JSON.
"""

import json
import pathlib
import subprocess
import tempfile

from .geom import to_svg


def plane(z=0.0, from_below=False):
    """A horizontal sketch plane at height z. from_below: read from underneath (sketch x = -world x)."""
    return {"origin": [0, 0, z], "x_dir": [-1 if from_below else 1, 0, 0], "y_dir": [0, 1, 0]}


def svg_shape(shape, from_below=False):
    """Insert a shapely shape (world mm) into the open sketch, in place."""
    svg, ax, ay, w = to_svg(shape)
    return {
        "command": "sketch.insert_svg",
        "params": {"text": svg, "at": [-ax if from_below else ax, ay], "width": w, "align": "center", "fixed": True},
    }


def svg_file(path, cx, cy, width=None, height=None, from_below=False):
    """Insert an SVG file centred at world (cx, cy), scaled to a width or a height."""
    p = {
        "text": pathlib.Path(path).read_text(),
        "at": [-cx if from_below else cx, cy],
        "align": "center",
        "fixed": True,
    }
    p.update({"width": width} if width else {"height": height})
    return {"command": "sketch.insert_svg", "params": p}


def solid(body, shape, z0, height, operation="new_body", target=None, name=None):
    """Extrude a shapely shape from z0 up by height: a new body, or a join or cut on `target`."""
    n = name or body
    p = {"name": n, "sketch": n + "_sk", "distance": height, "operation": operation}
    p.update({"body_name": body} if operation == "new_body" else {"targets": [target]})
    return [
        {"command": "sketch.create", "params": {"plane": plane(z0), "name": n + "_sk"}},
        svg_shape(shape),
        {"command": "sketch.finish", "params": {}},
        {"command": "solid.extrude", "params": p},
    ]


def inlay(name, plane_, draw, target, depth):
    """A pocket cut `depth` deep into `target` and a body `name` that fills it exactly (a second colour, flush)."""
    sk = name + "_sk"
    return [
        {"command": "sketch.create", "params": {"plane": plane_, "name": sk}},
        *draw,
        {"command": "sketch.finish", "params": {}},
        {
            "command": "solid.extrude",
            "params": {
                "name": name + "_Pocket",
                "sketch": sk,
                "distance": depth,
                "direction": "negative",
                "operation": "cut",
                "targets": [target],
            },
        },
        {
            "command": "solid.extrude",
            "params": {
                "name": name,
                "sketch": sk,
                "distance": depth,
                "direction": "negative",
                "operation": "new_body",
                "body_name": name,
            },
        },
    ]


def export(path, bodies=None, fmt=None, lay_flat=False):
    """A file.export step: 3mf, stl or step, chosen from the extension unless given."""
    fmt = fmt or pathlib.Path(path).suffix[1:]
    p = {"path": str(path), "format": fmt}
    if fmt in ("3mf", "stl"):
        p["quality"] = "fine"
        if lay_flat:
            p["lay_on_print_faces"] = True
    if bodies:
        p["bodies"] = list(bodies)
    return {"command": "file.export", "params": p}


def run(commands, save=None, design=None, cli="solidcraft-cli"):
    """Run steps with solidcraft-cli and return their results. Raises with the CLI's error."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"commands": commands}, f)
    cmd = [cli, "run", f.name, "--quiet", "--results"]
    if design:
        cmd += ["--in", str(design)]
    if save:
        cmd += ["--save", str(save)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:] or r.stdout[-2000:])
    return json.loads(r.stdout)


def bodies(results):
    """The [{name, volume_mm3, closed, ...}] list from the first inspect.measure in a run's results."""
    for x in results if isinstance(results, list) else [results]:
        if isinstance(x, dict) and isinstance(x.get("bodies"), list):
            return x["bodies"]
    return []
