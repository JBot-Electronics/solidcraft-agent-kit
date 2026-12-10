"""A print settings sheet that travels with the files.

print_settings.json is for tools and PRINT.md for the person printing. A part states only what differs from DEFAULT.

    write("out", "Desk bracket", {"Bracket": part(), "Lever": part(infill_percent=50)})
"""

import json
import pathlib

DEFAULT = {
    "material": "PETG or PLA",
    "nozzle_mm": 0.4,
    "layer_mm": 0.2,
    "walls": 4,
    "top_bottom_layers": 4,
    "infill_percent": 30,
    "infill_pattern": "gyroid",
    "supports": "none",
    "orientation": "as in the file (already laid flat)",
    "brim": "no",
    "quantity": 1,
    "colours": [],
    "note": "",
}


def part(rules=None, **kw):
    """Settings for one part: DEFAULT, the nozzle and layer from `rules`, then `kw`. Unknown keys raise KeyError."""
    unknown = set(kw) - set(DEFAULT)
    if unknown:
        raise KeyError(f"unknown print setting(s): {sorted(unknown)}")
    r = rules or {}
    base = {**DEFAULT, **{k: r[k] for k in ("nozzle_mm", "layer_mm") if k in r}}
    return {**base, **kw}


def inlay_colours(body, inks, top_mm, depth_mm):
    """List the colours of a body with flush inlays in its top face, and where a one-colour printer swaps.

    body and each ink are (name, hex); top_mm is the part's height and depth_mm the inlay depth.
    """
    out = [{"name": body[0], "hex": body[1], "parts": "body"}]
    out += [{"name": n, "hex": h, "parts": f"{n} inlay"} for n, h in inks]
    out.append({"swap_at_mm": round(top_mm - depth_mm, 2)})
    return out


def markdown(title, sheet):
    """Render the sheet ({part: settings}) as a short Markdown page."""
    cols = ["Part", "Qty", "Material", "Layer", "Walls", "Infill", "Supports", "Colours"]
    lines = [f"# {title}", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    notes = []
    for name, s in sheet.items():
        colours = ", ".join(c["name"] for c in s["colours"] if "name" in c) or "any"
        lines.append(
            f"| {name} | {s['quantity']} | {s['material']} | {s['layer_mm']} mm | {s['walls']} | "
            f"{s['infill_percent']} % {s['infill_pattern']} | {s['supports']} | {colours} |"
        )
        for c in s["colours"]:
            if "swap_at_mm" in c:
                notes.append(f"{name}: on a one-colour printer, pause at {c['swap_at_mm']} mm and swap filament.")
        if s["note"]:
            notes.append(f"{name}: {s['note']}")
    notes.append("Print one first and check it before printing the rest.")
    return "\n".join(lines + ["", *[f"- {n}" for n in notes]]) + "\n"


def write(out_dir, title, sheet):
    """Write print_settings.json and PRINT.md into out_dir; return the PRINT.md path."""
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "print_settings.json").write_text(json.dumps({"title": title, "parts": sheet}, indent=1))
    (out / "PRINT.md").write_text(markdown(title, sheet))
    return out / "PRINT.md"
