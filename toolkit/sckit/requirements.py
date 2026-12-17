"""Requirements table: requirement, limit, measured, result, evidence.

python -m sckit.requirements requirements.yaml    prints the table; exit 1 unless every row is PASS

requirements.yaml (paths relative to it):
    limits: limits.yaml                 optional: named limits, see sckit.limits
    rows:
      - text: lever swings clear
        evidence: fit.json              a JSON result, traced by sckit.trace
        key: rows.0.worst               dotted path to the number in it
        op: ">="                        >=, <=, ==
        limit: 0.2                      a number, or the name of a limit
        units: mm
A row whose evidence is missing, stale, untraced or has no such key is UNKNOWN, and UNKNOWN is never a pass.
"""

import json
import pathlib
import sys

import yaml

from . import limits as limits_mod
from . import trace

OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, "==": lambda a, b: abs(a - b) < 1e-9}


def dig(data, key):
    """Data at a dotted key (list indexes as numbers), or None."""
    for k in str(key).split("."):
        if isinstance(data, list) and k.isdigit() and int(k) < len(data):
            data = data[int(k)]
        elif isinstance(data, dict) and k in data:
            data = data[k]
        else:
            return None
    return data


def evaluate(path):
    """The rows of one requirements file, each with result PASS, FAIL or UNKNOWN and a why."""
    path = pathlib.Path(path)
    cfg = yaml.safe_load(path.read_text()) or {}
    lim = limits_mod.load(path.parent / cfg["limits"]) if cfg.get("limits") else {}
    out = []
    for r in cfg.get("rows") or []:
        row = dict(text=r["text"], units=r.get("units", ""), measured=None, result="UNKNOWN", why="")
        limit = r["limit"]
        if isinstance(limit, str):
            if limit not in lim:
                row.update(limit=limit, why=f"no limit named {limit}")
                out.append(row)
                continue
            limit = lim[limit]["value"]
        row["limit"] = f"{r['op']} {limit}"
        ev = path.parent / r["evidence"]
        stale = trace.why(ev)
        if not ev.exists():
            row["why"] = f"{r['evidence']} missing: the check did not run"
        elif stale:
            row["why"] = f"{r['evidence']}: {'; '.join(stale)}"
        else:
            v = dig(json.loads(ev.read_text()), r["key"])
            if not isinstance(v, (int, float)):
                row["why"] = f"no number at {r['key']}"
            else:
                row["measured"] = v
                row["result"] = "PASS" if OPS[r["op"]](v, limit) else "FAIL"
                row["why"] = r["evidence"]
        out.append(row)
    if not out:
        out.append(dict(text="nothing checked", units="", measured=None, limit="-", result="UNKNOWN", why="no rows"))
    return out


def table(rows):
    """The rows as a Markdown table."""
    t = ["| Requirement | Limit | Measured | Result | Evidence |", "|---|---|---|---|---|"]
    for r in rows:
        m = "-" if r["measured"] is None else f"{r['measured']} {r['units']}".strip()
        t.append(f"| {r['text']} | {r['limit']} {r['units']} | {m} | {r['result']} | {r['why']} |")
    return "\n".join(t)


def main(argv):
    """Print each file's table; exit 1 unless every row passes."""
    ok = bool(argv)
    for p in argv:
        rows = evaluate(p)
        print(f"# Requirements: {p}\n\n{table(rows)}\n")
        ok &= all(r["result"] == "PASS" for r in rows)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
