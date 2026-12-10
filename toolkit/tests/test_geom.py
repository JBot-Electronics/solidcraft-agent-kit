"""Unit tests for the rules and the flat-shape helpers."""

from shapely.geometry import LineString, box

from sckit.geom import opening, printable, thinnest, to_svg
from sckit.rules import fits


def test_rules_have_defaults(rules):
    assert rules["nozzle_mm"] == 0.4 and rules["min_line_mm"] == 0.9 and rules["printers"]


def test_nearest_rules_win(tmp_path):
    from sckit.rules import rules as load

    (tmp_path / "print_rules.json").write_text('{"inlay_depth_mm": 1.4}')
    r = load(tmp_path)
    assert r["inlay_depth_mm"] == 1.4 and r["min_gap_mm"] == 0.8


def test_fits_table():
    assert fits()["screw_clear"] == 0.4


def test_opening_measures_stroke_width():
    assert abs(opening(box(0, 0, 10, 0.6)) - 0.6) < 0.06


def test_printable_grows_thin_lines(rules):
    line = LineString([(0, 0), (10, 0)]).buffer(0.3)
    out = printable({"ink": line}, rules=rules)["ink"]
    assert thinnest(out, 0.84) < thinnest(line, 0.84)
    assert opening(out) >= 0.85


def test_printable_opens_gaps(rules):
    a, b = box(0, 0, 5, 5), box(5.3, 0, 10.3, 5)
    out = printable({"a": a, "b": b}, rules=rules)
    assert out["a"].distance(out["b"]) >= rules["min_gap_mm"]


def test_to_svg_centre():
    svg, x, y, w = to_svg(box(2, 4, 6, 8))
    assert (x, y, w) == (4, 6, 4) and svg.startswith("<svg")
