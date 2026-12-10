"""Resolve an OrcaSlicer system profile (its `inherits` and `include` chain) into one JSON the CLI accepts.

flatten.py VENDOR_DIR machine|process|filament NAME OUT.json [key=value ...]
"""

import glob
import json
import os
import sys


def index(vendor):
    """Map every profile name under the vendor folder to its JSON (the first one found wins)."""
    out: dict = {}
    for f in glob.glob(os.path.join(vendor, "**", "*.json"), recursive=True):
        try:
            with open(f) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and "name" in d:
            out.setdefault(d["name"], d)
    return out


def resolve(idx, name):
    """Profile `name` with its parents applied first, so its own keys win."""
    if name not in idx:
        sys.exit(f"profile not found: {name}")
    d = idx[name]
    out = resolve(idx, d["inherits"]) if d.get("inherits") else {}
    for inc in d.get("include", []):
        out.update(resolve(idx, inc))
    out.update(d)
    return out


def main(vendor, kind, name, dest, *overrides):
    """Write the flattened profile to dest, with key=value overrides (a list-valued key gets a one-item list)."""
    p = resolve(index(vendor), name)
    for k in ("inherits", "include", "instantiation"):
        p.pop(k, None)
    p.update({"from": "system", "type": kind, "name": name})
    for kv in overrides:
        k, v = kv.split("=", 1)
        p[k] = [v] if isinstance(p.get(k), list) else v
    with open(dest, "w") as f:
        json.dump(p, f, indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:])
