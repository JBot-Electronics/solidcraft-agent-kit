---
name: print-ready
description: Use before sending any part to a 3D printer, or when artwork, inlays or text must print cleanly. Set print rules, fix thin lines and small gaps, run ./check, print one first.
---

# Make it print-ready

## Rules first
- The kit's defaults live in `rules/print_rules.json` (0.4 nozzle, 0.2 layers, lines from 0.9 mm, gaps from 0.8 mm, holes from 0.7 mm, inlays 1.0 mm deep, text from 4.5 mm cap height).
- A project overrides only what differs in its own `print_rules.json`; the nearest file wins. Printers and slicer settings are set there too.
- Learn the numbers from test prints, then write them down. Never tune a part alone.

## Design for the nozzle
- Export each part lying on its print face (`body.print_face`, then export with `lay_on_print_faces`).
- Lines under one nozzle line vanish; under two look ragged. Keep strokes at `min_line_mm` or more.
- Inlays: pocket and fill body share one sketch, so they are flush; keep gaps between pieces at `min_gap_mm`.
- Run artwork through `sckit.geom.printable()`: it grows thin strokes a little and opens small gaps without breaking parts. It polishes; it cannot make room. If the check still fails, redraw larger or simpler.
- Text: `sckit.text.outline()` with your own font file (none ships with the kit).

## Check
    ./check out/            # mesh, print rules, support, slicer on every STL and 3MF
    ./check --no-slicer out/  # quick pass while iterating

- [ ] report says pass for every file; exit code 0
- [ ] no island starts in mid-air; supports under the waste limit
- [ ] slices cleanly on every listed printer, no warnings
- [ ] a check that checked nothing is UNKNOWN, not a pass
- [ ] `sckit.settings.write()` sheet next to the files (material, walls, colours, swap height)

## Fits at the printed size
- Printed parts come out larger than drawn. `./check --fit fit.yaml` grows each printed part by `print_allowance` and checks that parts moving against each other keep `run_gap` (both in `rules/fits.yaml`).
- Declare contacts you mean (`contact: [[Pin, Bore, "press fit"]]`); anything else touching is a fail.
- Curved outlines are faceted in a mesh, so a measured gap is off by a little: compare with `measure_tol`, never exact.

## Colours that read
- Text and inlays need contrast: `./check --contrast colours.json` (WCAG ratio, `min_text_contrast`).
- Use the colour measured on a real print (`"printed"`), not the spool's; record pairs a test print showed unreadable in `failed_samples`.

## Print one first
Print a single part, check fits and looks, then the batch. Feed what you learnt back into the rules file.
