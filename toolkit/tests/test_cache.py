"""The ./check stage cache: keyed on the file, its rules and the kit, and never holding a failure."""

import json

from sckit import check


def test_key_follows_file_and_rules(tmp_path):
    f = tmp_path / "a.stl"
    f.write_bytes(b"solid a")
    k = check.cache_key(f, {"x": 1}, True)
    assert k == check.cache_key(f, {"x": 1}, True)
    assert k != check.cache_key(f, {"x": 2}, True) != check.cache_key(f, {"x": 1}, False)
    f.write_bytes(b"solid b")
    assert k != check.cache_key(f, {"x": 1}, True)


def test_failures_not_cached_and_force(tmp_path, monkeypatch, capsys):
    cache, work = tmp_path / "cache", tmp_path / "work"
    cache.mkdir()
    work.mkdir()
    monkeypatch.setenv("SCKIT_CACHE", str(cache))
    ok = {"problems": [], "faces": []}
    rows = [
        {
            "file": "good",
            "key": "good",
            "max_support_share": 0.25,
            "cache_key": "g",
            "mesh": ok,
            "rules": ok,
            "support": ok,
        },
        {"file": "bad", "key": "bad", "max_support_share": 0.25, "cache_key": "b", "error": "broken"},
    ]
    (work / "geom.json").write_text(json.dumps(rows))
    (work / "timings.txt").write_text("geometry 5\nslicer 999\n")
    (work / "budgets.json").write_text(json.dumps({"slicer": 900}))
    assert check.report(work) == 1
    assert [p.name for p in cache.iterdir()] == ["g.json"]
    assert "slicer: 999 s **SLOW**" in capsys.readouterr().out
    monkeypatch.setenv("SCKIT_FORCE", "1")
    assert check.cache_dir() is None
