"""Print rules and the fits table.

The rules are the kit's defaults, then every print_rules.json from the top folder down to the checked one, the
nearest winning. A project overrides only what differs, for example {"inlay_depth_mm": 1.2} for a dark body.
"""

import json
import os
import pathlib

NAME = "print_rules.json"
KIT = pathlib.Path(__file__).resolve().parents[2]
DEFAULTS = KIT / "rules" / NAME


def files(start=None):
    """The rules files that apply to `start`, the kit's own first, the nearest last."""
    start = pathlib.Path(start or os.getcwd()).resolve()
    if start.is_file():
        start = start.parent
    found = [d / NAME for d in [start, *start.parents] if (d / NAME).is_file()]
    out = [DEFAULTS] if DEFAULTS.is_file() else []
    return out + [f for f in reversed(found) if f.resolve() != DEFAULTS.resolve()]


def rules(start=None):
    """Merge the rules that apply to `start` (a file or folder; the current folder by default).

    SCKIT_PRINTERS, one "vendor|machine|process" per line, replaces the printer list.
    """
    out: dict = {}
    for f in files(start):
        out.update(json.loads(f.read_text()))
    if os.environ.get("SCKIT_PRINTERS"):
        out["printers"] = [p for p in os.environ["SCKIT_PRINTERS"].splitlines() if p.strip()]
    return out


def fits(path=None):
    """The fits table as a dict (rules/fits.yaml unless a path is given)."""
    import yaml  # only the fits table needs it

    return yaml.safe_load(pathlib.Path(path or KIT / "rules" / "fits.yaml").read_text())


if __name__ == "__main__":
    import sys

    print(json.dumps(rules(sys.argv[1] if len(sys.argv) > 1 else None), indent=1))
