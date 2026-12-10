"""Build scripts for a two-colour tag: a rounded plate with flush inlay artwork (waves and a ring) in its top face.

    python build.py OUT_DIR     (in sckit-geom; ./build.sh does this and runs SolidCraft)

Writes two SolidCraft command scripts: tag_bad.json uses the artwork as drawn (lines 0.6 mm, gaps 0.4 mm, too fine
for a 0.4 mm nozzle), tag_fixed.json passes the same artwork through sckit.geom.printable() first.
"""

import json
import pathlib
import sys

from shapely.geometry import LineString, Point

from sckit import sc
from sckit.geom import printable
from sckit.rules import rules

W, H, T = 50.0, 25.0, 3.0  # plate, mm
DEPTH = 1.0  # inlay depth, mm


def artwork(pitch):
    """Three wavy lines 0.6 mm wide, `pitch` mm apart centre to centre, and a ring 0.6 mm wide."""
    import math

    waves = []
    for k in range(3):
        y0 = (k - 1) * pitch
        pts = [(x / 4 - 12, y0 + 1.2 * math.sin(x / 8)) for x in range(0, 121)]
        waves.append(LineString(pts).buffer(0.3, 16))
    ring = Point(15, 0).buffer(4.0, 64).difference(Point(15, 0).buffer(3.4, 64))
    from shapely.ops import unary_union

    return unary_union([*waves, ring])


def script(ink, out, name):
    """Plate, hanging hole and inlay, then a 3MF export with both bodies."""
    steps = [
        {
            "command": "solid.box",
            "params": {
                "name": "Plate",
                "length": W,
                "width": H,
                "height": T,
                "center": [0, 0, T / 2],
                "body_name": "Tag",
            },
        },
        {
            "command": "solid.fillet",
            "params": {
                "name": "Round",
                "radius": 4,
                "edges": [
                    [W / 2, H / 2, T / 2],
                    [-W / 2, H / 2, T / 2],
                    [W / 2, -H / 2, T / 2],
                    [-W / 2, -H / 2, T / 2],
                ],
            },
        },
        {"command": "solid.hole", "params": {"name": "Hang", "position": [-W / 2 + 6, 0, T], "diameter": 4}},
        *sc.inlay("Ink", sc.plane(T), [sc.svg_shape(ink)], "Tag", DEPTH),
        {"command": "inspect.measure", "params": {"summary": True}},
        sc.export(str(out / f"{name}.3mf"), ["Tag", "Ink"]),
    ]
    return {"commands": steps}


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]).resolve()
    # bad: drawn at 1.0 mm pitch (0.4 mm gaps) and sent as is. fixed: the drawing spaced to 1.9 mm, then
    # printable() grows the 0.6 mm lines to the 0.9 mm minimum. printable() polishes; it cannot make room.
    bad = artwork(1.0)
    fixed = printable({"ink": artwork(1.9)}, rules=rules(out))["ink"]
    for name, ink in (("tag_bad", bad), ("tag_fixed", fixed)):
        (out.parent / f"{name}.json").write_text(json.dumps(script(ink, out, name), indent=1))
