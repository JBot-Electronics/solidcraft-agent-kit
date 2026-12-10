"""Unit tests for the inlay check, on meshes made in memory."""

from conftest import slab
from shapely.geometry import Point, box

from sckit import inlay_check


def test_inlay_check(plate, rules):
    good = slab(Point(20, 10).buffer(3), 2, 1)
    assert not inlay_check.check([plate, good], rules)["problems"]
    thin = slab(box(5, 5, 35, 5.5), 2.5, 0.5)
    probs = inlay_check.check([plate, thin], rules)["problems"]
    assert any("deep" in p for p in probs) and any("lines" in p for p in probs)
