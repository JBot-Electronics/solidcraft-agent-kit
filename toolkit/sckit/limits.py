"""Frozen limits: tighten freely, but loosening or dropping one needs a reason in the changelog.

python -m sckit.limits limits.yaml OLD.yaml LIMITS-CHANGELOG.md    exit 1 if a limit was loosened without a reason

limits.yaml:
    min_gap: {value: 0.2, keep: min}    keep: min (the value is a floor) or max (a ceiling)
    max_mass: {value: 120, keep: max}
OLD.yaml is the same file as it was before the change (in CI: git show origin/main:limits.yaml > OLD.yaml).
A loosening is covered by a changelog line "- <name>: <old> -> <new>: <reason>", so a later loosening needs its own.
"""

import pathlib
import re
import sys

import yaml


def load(path):
    """The limits in a file, each checked to have a number value and keep min or max."""
    data = yaml.safe_load(pathlib.Path(path).read_text()) or {}
    for k, v in data.items():
        if not (isinstance(v, dict) and isinstance(v.get("value"), (int, float)) and v.get("keep") in ("min", "max")):
            raise ValueError(f"{path}: limit {k}: want {{value: <number>, keep: min|max}}")
    return data


def looser(old, new):
    """True if new is looser than old (a lower floor or a higher ceiling)."""
    return new["value"] < old["value"] if old["keep"] == "min" else new["value"] > old["value"]


def covered(log, name, old, new):
    """True if the changelog has a line naming this change with a reason."""
    pat = re.compile(rf"^\s*-\s*{re.escape(name)}:\s*{old:g}\s*->\s*{new}\s*:\s*\S")
    return any(pat.match(ln) for ln in log.splitlines())


def check(now, was, log):
    """Problems: each limit loosened or dropped without its changelog line."""
    probs = []
    for name, o in was.items():
        n = now.get(name)
        if n is None:
            if not covered(log, name, o["value"], "removed"):
                probs.append(f"{name}: removed; add '- {name}: {o['value']:g} -> removed: <why>' to the changelog")
        elif n["keep"] != o["keep"] or looser(o, n):
            new = f"{n['value']:g}"
            if not covered(log, name, o["value"], new):
                probs.append(
                    f"{name}: {o['value']:g} -> {new} is looser; add '- {name}: {o['value']:g} -> {new}: <why>'"
                )
    return probs


def main(argv):
    """The command line; see the module doc."""
    if len(argv) != 3:
        print(__doc__)
        return 2
    log = pathlib.Path(argv[2])
    probs = check(load(argv[0]), load(argv[1]), log.read_text() if log.exists() else "")
    print("\n".join(probs) or "limits: none loosened without a reason")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
