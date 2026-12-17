"""Can printed text and inlays be read? WCAG contrast between body and ink, on the colours as printed.

python -m sckit.contrast colours.json    exit 1 if a pair is under min_text_contrast or failed a test print

colours.json: {"tag_fixed.3mf": ["black", "white"]}    file: [body filament, ink filament]
Filaments come from the print rules ("filaments"): {"hex": "#RRGGBB", "printed": "#RRGGBB"}; "printed" is measured
on a real print and wins over the spool colour, which is often brighter than what comes off the nozzle.
"failed_samples" lists pairs a test print showed to be unreadable: refused whatever the ratio says.
"""

import json
import pathlib
import sys

from .rules import rules as load_rules


def luminance(hexc):
    """WCAG relative luminance of #RRGGBB."""
    h = hexc.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"colour must be #RRGGBB: {hexc!r}")
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    """Contrast ratio from 1 (same) to 21 (black on white)."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check(path):
    """Rows (file, body, ink, ratio, need, result, why) for one colours file."""
    path = pathlib.Path(path)
    r = load_rules(path.parent)
    fil, need = r.get("filaments", {}), r["min_text_contrast"]
    failed = {frozenset(p) for p in r.get("failed_samples", [])}
    rows = []
    for f, (body, ink) in json.loads(path.read_text()).items():
        row = dict(file=f, body=body, ink=ink, ratio=None, need=need, result="UNKNOWN", why="")
        missing = [n for n in (body, ink) if n not in fil]
        if missing:
            row["why"] = f"no filament named {', '.join(missing)} in the rules"
        else:
            x = ratio(*(fil[n].get("printed", fil[n]["hex"]) for n in (body, ink)))
            row["ratio"] = round(x, 2)
            if frozenset((body, ink)) in failed:
                row.update(result="FAIL", why="failed a test print")
            else:
                row["result"] = "PASS" if x >= need else "FAIL"
                row["why"] = "as printed" if any("printed" in fil[n] for n in (body, ink)) else "spool colours"
        rows.append(row)
    return rows


def main(argv):
    """Print a table per file; exit 1 unless every pair passes."""
    ok = bool(argv)
    for p in argv:
        rows = check(p)
        print("| File | Body | Ink | Contrast | Needs | Result | Why |\n|---|---|---|---|---|---|---|")
        for r in rows:
            print(
                f"| {r['file']} | {r['body']} | {r['ink']} | {r['ratio']} | {r['need']} | {r['result']} | {r['why']} |"
            )
        ok &= bool(rows) and all(r["result"] == "PASS" for r in rows)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
