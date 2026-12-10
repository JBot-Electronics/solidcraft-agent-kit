"""Unit tests for the mesh and support checks, on meshes made in memory."""

from conftest import slab
from shapely.geometry import box

from sckit import mesh_check, support_check


def test_mesh_check_passes_a_plate(plate, rules):
    r = mesh_check.check([plate], rules)
    assert r["closed"] and not r["problems"]


def test_mesh_check_flags_thin_wall(rules):
    wall = slab(box(0, 0, 40, 0.3), 0, 20)
    base = slab(box(0, -5, 40, 5), -2, 2)
    r = mesh_check.check([base, wall], rules)
    assert any("walls under" in p for p in r["problems"])


def test_support_finds_a_floating_island(plate, rules):
    island = slab(box(10, 5, 20, 15), 6, 2)
    assert support_check.check([plate, island], rules)["floating"]
    assert not support_check.check([plate], rules)["floating"]
