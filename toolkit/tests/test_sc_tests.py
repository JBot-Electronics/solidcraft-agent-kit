"""Unit tests for judging SolidCraft test results, on canned results (no SolidCraft needed)."""

import json

from sckit.sc_tests import judge, load


def test_judge_flags_open_bodies_interference_and_collisions():
    cmds = [
        {"command": "inspect.measure", "params": {}},
        {"command": "inspect.interference", "params": {}},
        {"command": "motion.interference", "params": {"study": "Sweep"}},
    ]
    res = [
        {"bodies": [{"name": "A", "closed": False}]},
        {"count": 2, "interferences": []},
        {"clear": False, "collisions": [["A", "B"]]},
    ]
    _, fails = judge(cmds, res)
    assert len(fails) == 3


def test_judge_passes_clean_results():
    cmds = [{"command": "inspect.measure", "params": {}}, {"command": "joint.drive", "params": {"joint": "J"}}]
    res = [{"bodies": [{"name": "A", "closed": True}]}, {"errors": [], "conflicts": []}]
    assert judge(cmds, res)[1] == []


def test_judge_notes_a_stopped_run():
    assert judge([{"command": "x", "params": {}}] * 2, [{}])[1]


def test_load_fills_design_folder(tmp_path):
    t = tmp_path / "t.json"
    t.write_text(json.dumps({"commands": [{"command": "measure", "params": {"p": "{DESIGN}/x"}}]}))
    cmds = load(t, tmp_path / "d.sc")
    assert cmds[0]["command"] == "inspect.measure" and cmds[0]["params"]["p"] == f"{tmp_path}/x"
