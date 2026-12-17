"""A pin in a hinge knuckle, drawn twice: a bore with room to run and one too tight once printed."""

import pathlib

import trimesh
from shapely.geometry import Point

OUT = pathlib.Path(__file__).parent / "out"
PIN_R, KNUCKLE_R, H = 2.5, 5.0, 10.0


def tube(inner, outer, h):
    """A closed tube, 128 facets round."""
    return trimesh.creation.extrude_polygon(Point(0, 0).buffer(outer, 32).difference(Point(0, 0).buffer(inner, 32)), h)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    trimesh.creation.cylinder(PIN_R, H, sections=128).apply_translation([0, 0, H / 2]).export(OUT / "Pin.stl")
    tube(2.9, KNUCKLE_R, H).export(OUT / "Knuckle.stl")  # 0.4 mm drawn gap: 0.2 left after both grow 0.1
    tube(2.7, KNUCKLE_R, H).export(OUT / "Knuckle_tight.stl")  # 0.2 mm drawn: rubs once printed
