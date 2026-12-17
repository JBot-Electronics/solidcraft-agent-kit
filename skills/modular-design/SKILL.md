---
name: modular-design
description: Use when designing parts meant to be swapped, serviced or reused across designs. Few screws, lock then screw, bearings carry and screws clamp, one shared fits table and shared connectors.
---

# Design modules that swap

## Rules
- A swap takes few screws (aim for 2 to 4), one tool, and no other part removed first.
- Locate, then lock, then screw: a module drops onto pins, a rail or a key that sets its position and takes the load; screws only hold it there.
- Bearings and shafts carry turning loads; screws clamp. Never let a screw thread be a pivot.
- Joints between modules use a few shared connector standards (one mount pattern, one shaft interface). A new connector needs a reason.
- Every clearance comes from `rules/fits.yaml`. Change a fit there after printing a coupon, never in one part.
- Cables and connectors leave room to unplug before the module comes out.

## Checklist
- [ ] the swap path is clear: move the module out along it in CAD and check interference each step (see `solidcraft-verify`)
- [ ] fits named by table entry (press, slide, free, bearing_seat, screw_clear ...)
- [ ] the module is held with screws removed only by its locating features, and cannot be fitted the wrong way
- [ ] screws are reachable with the tool straight on
- [ ] every screw and insert on the BOM: `./check --bom holes.json bom.csv` counts them from the hole sizes (`hardware:` in the fits table)
- [ ] written swap steps: what to unplug, which screws, which way it comes out, under 5 lines
