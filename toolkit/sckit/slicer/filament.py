"""Print the name of a system filament profile of the given material made for a machine (empty if none).

filament.py VENDOR_DIR "MACHINE NAME" PETG
"""

import glob
import json
import re
import sys


def _read(path):
    with open(path) as f:
        return json.load(f)


def pick(vendor, machine, material):
    """Return the best system filament profile name for the machine, or "" (prefers Basic and Generic ones)."""
    nozzle = (re.search(r"(\d\.\d+) nozzle", machine) or [None, None])[1]

    def wrong_nozzle(n):  # "@Printer 0.6" on a 0.4 machine, or a high-flow profile, sets the wrong line widths
        tag = re.search(r"@.*?(HF)?(\d\.\d)\b", n)
        return bool(nozzle and tag and (tag[1] or tag[2] != nozzle))

    machines = [_read(f) for f in glob.glob(vendor + "/machine/*.json")]
    model = next((m.get("printer_model", "") for m in machines if m.get("name") == machine), "")
    best = None
    for f in sorted(glob.glob(vendor + "/filament/**/*.json", recursive=True)):
        d = _read(f)
        n = d.get("name", "")
        if (
            d.get("instantiation") != "true"
            or material.upper() not in n.upper()
            or "CF" in n.upper()
            or wrong_nozzle(n)
        ):
            continue
        if machine in " ".join(d.get("compatible_printers", [])) or (model and model in n):
            best = n
            if any(w in n for w in ("Basic", "Generic")):
                break
    return best or ""


if __name__ == "__main__":
    print(pick(*sys.argv[1:4]))
