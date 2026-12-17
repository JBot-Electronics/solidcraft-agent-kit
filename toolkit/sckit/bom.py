"""BOM check: enough screws and inserts on the bill of materials for the holes in the CAD.

python -m sckit.bom holes.json bom.csv    exit 1 if an item is short or a hole size is unknown

holes.json: [{"diameter": 3.4, "count": 4}, ...]   from SolidCraft's inspect.holes, or written by hand
bom.csv: item,qty rows, item names as in the fits table's "hardware:" (drawn hole diameter: item).
A hole whose size maps to no item is UNKNOWN: either add it to the table or it is not hardware.
"""

import csv
import json
import pathlib
import sys

from .rules import fits

TOL = 0.05


def check(holes_path, bom_path, table=None):
    """Rows (item, need, have, result) plus one UNKNOWN row per unmapped hole size."""
    hw = {float(k): v for k, v in (table or fits()).get("hardware", {}).items()}
    need: dict = {}
    unknown: dict = {}
    for h in json.loads(pathlib.Path(holes_path).read_text()):
        d, n = float(h["diameter"]), int(h.get("count", 1))
        item = next((v for k, v in hw.items() if abs(k - d) <= TOL), None)
        if item:
            need[item] = need.get(item, 0) + n
        else:
            unknown[d] = unknown.get(d, 0) + n
    have: dict = {}
    with open(bom_path, newline="") as fh:
        for r in csv.DictReader(fh):
            have[r["item"].strip()] = have.get(r["item"].strip(), 0) + int(r["qty"])
    rows = [
        dict(item=i, need=n, have=have.get(i, 0), result="PASS" if have.get(i, 0) >= n else "FAIL")
        for i, n in need.items()
    ]
    rows += [dict(item=f"{d:g} mm hole", need=n, have="-", result="UNKNOWN") for d, n in unknown.items()]
    return rows or [dict(item="no holes", need=0, have="-", result="UNKNOWN")]


def main(argv):
    """Print the table; exit 1 unless every row passes."""
    if len(argv) != 2:
        print(__doc__)
        return 2
    rows = check(*argv)
    print("| Item | Holes | On BOM | Result |\n|---|---|---|---|")
    for r in rows:
        print(f"| {r['item']} | {r['need']} | {r['have']} | {r['result']} |")
    return 0 if all(r["result"] == "PASS" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
