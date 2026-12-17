"""The fit, trace, requirements, limits, contrast and BOM checks on small fixtures."""

import json

import trimesh
from shapely.geometry import Point

from sckit import bom, contrast, fit, limits, requirements, trace
from sckit.rules import fits

TABLE = fits()


def hinge(tmp_path, bore):
    """A pin of radius 2.5 in a knuckle with the given bore radius; returns its fit.yaml."""
    trimesh.creation.cylinder(2.5, 10, sections=128).apply_translation([0, 0, 5]).export(tmp_path / "pin.stl")
    ring = Point(0, 0).buffer(5, 32).difference(Point(0, 0).buffer(bore, 32))
    trimesh.creation.extrude_polygon(ring, 10).export(tmp_path / "knuckle.stl")
    f = tmp_path / "fit.yaml"
    f.write_text("parts: {Pin: pin.stl, Knuckle: knuckle.stl}\nmoving: [[Pin, Knuckle]]\n")
    return f


def test_fit_running_gap_after_growth(tmp_path):
    (row,) = fit.check(hinge(tmp_path, 2.9), TABLE)
    assert row["result"] == "PASS" and abs(row["gap"] - 0.4) < 0.01


def test_fit_tight_bore_fails(tmp_path):
    (row,) = fit.check(hinge(tmp_path, 2.7), TABLE)
    assert row["result"] == "FAIL" and abs(row["worst"]) < 0.01


def test_fit_declared_contact_passes(tmp_path):
    f = hinge(tmp_path, 2.5)
    f.write_text(f.read_text() + "contact: [[Pin, Knuckle, press fit]]\n")
    (row,) = fit.check(f, TABLE)
    assert row["result"] == "PASS" and row["kind"].startswith("contact")


def test_fit_nothing_measured_is_unknown(tmp_path):
    f = tmp_path / "fit.yaml"
    f.write_text("parts: {}\n")
    assert [r["result"] for r in fit.check(f, TABLE)] == ["UNKNOWN"]


def test_trace_stale_and_why(tmp_path):
    src, out = tmp_path / "in.txt", tmp_path / "out.json"
    src.write_text("a")
    out.write_text("{}")
    assert trace.why(out) == ["untraced: no sidecar"]
    trace.record(out, [src])
    assert trace.why(out) == [] and trace.stale(tmp_path) == {}
    src.write_text("b")
    assert trace.why(out) == ["in.txt: changed"]


def reqs(tmp_path, value):
    """A one-row requirements file over a traced result holding value."""
    ev = tmp_path / "r.json"
    ev.write_text(json.dumps({"gap": value}))
    trace.record(ev, [])
    f = tmp_path / "req.yaml"
    f.write_text("rows: [{text: gap, evidence: r.json, key: gap, op: '>=', limit: 0.2, units: mm}]\n")
    return f, ev


def test_requirements_pass_fail(tmp_path):
    f, _ = reqs(tmp_path, 0.3)
    assert requirements.evaluate(f)[0]["result"] == "PASS"
    f, _ = reqs(tmp_path, 0.1)
    assert requirements.evaluate(f)[0]["result"] == "FAIL"


def test_requirements_unknown_is_never_pass(tmp_path):
    f, ev = reqs(tmp_path, 0.3)
    ev.write_text(json.dumps({"gap": 0.3, "edited": True}))
    assert requirements.evaluate(f)[0]["result"] == "UNKNOWN"
    ev.unlink()
    assert requirements.evaluate(f)[0]["result"] == "UNKNOWN"
    (tmp_path / "empty.yaml").write_text("rows: []\n")
    assert requirements.main([str(tmp_path / "empty.yaml")]) == 1


def test_limits_loosening_needs_reason():
    was = {"gap": {"value": 0.2, "keep": "min"}, "mass": {"value": 100, "keep": "max"}}
    tighter = {"gap": {"value": 0.25, "keep": "min"}, "mass": {"value": 90, "keep": "max"}}
    assert limits.check(tighter, was, "") == []
    looser = {"gap": {"value": 0.15, "keep": "min"}}
    assert len(limits.check(looser, was, "")) == 2
    log = "- gap: 0.2 -> 0.15: coupons ran free\n- mass: 100 -> removed: no weight budget now\n"
    assert limits.check(looser, was, log) == []
    assert limits.check(looser, was, "- gap: 0.2 -> 0.15:\n- mass: 100 -> removed: x\n") != []


def test_contrast_uses_printed_colour_and_failed_samples(tmp_path):
    assert round(contrast.ratio("#000000", "#FFFFFF")) == 21
    (tmp_path / "print_rules.json").write_text(
        json.dumps(
            {
                "min_text_contrast": 3.0,
                "filaments": {
                    "w": {"hex": "#FFFFFF"},
                    "b": {"hex": "#3A7BD5", "printed": "#9CC3F0"},
                    "k": {"hex": "#000000"},
                },
                "failed_samples": [["w", "k"]],
            }
        )
    )
    (tmp_path / "c.json").write_text(json.dumps({"a": ["w", "b"], "b": ["w", "k"], "c": ["w", "nope"]}))
    assert [r["result"] for r in contrast.check(tmp_path / "c.json")] == ["FAIL", "FAIL", "UNKNOWN"]


def test_bom_counts_and_unknown_sizes(tmp_path):
    (tmp_path / "h.json").write_text(json.dumps([{"diameter": 3.4, "count": 3}, {"diameter": 7.1}]))
    (tmp_path / "b.csv").write_text("item,qty\nM3 screw,3\n")
    rows = bom.check(tmp_path / "h.json", tmp_path / "b.csv", TABLE)
    assert [r["result"] for r in rows] == ["PASS", "UNKNOWN"]
