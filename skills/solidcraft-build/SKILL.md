---
name: solidcraft-build
description: Use when building or changing a part in SolidCraft (MCP tools or solidcraft-cli scripts). Plan numbers first, build in few batches, measure every stage, fix instead of rebuilding.
---

# Build a part in SolidCraft

## Before the first command
- Read the app's own guide once: `skill_reference {"skill":"solidcraft-modeling"}` (MCP) or `solidcraft-cli skill solidcraft-modeling reference.md` (shell).
- `inspect_design {"measure":false,"sketches":false}`: know what is already open. Ask before `new_design` or `open` if there is unsaved work.
- Live or headless: the live app (user watches) is for building with them; `solidcraft-cli run script.json --save part.sc` is for repeatable builds and CI. Keep the build as a script in the repo either way.

## Plan on paper
- Parameters with units (`L = 60 mm`), the origin and which way is up.
- Every feature, its name, and the world point of each edge or face pick.
- Expected volume and bounding box after each stage. Without numbers you cannot tell a missed cut from a good one.
- Fits come from one table (`rules/fits.yaml`), never typed ad hoc.

## Build
1. Primitives first: `solid.box`, `solid.cylinder`, `solid.hole`, patterns, mirror. Sketch only when the profile is not a box or circle; every sketch ends at dof 0.
2. One batch per stage (body, rounds and shell, holes and cuts). Name every feature and body.
3. Sizes that must follow a parameter are expressions (`"L/2 - 10"`); a plain number never follows.
4. Fillet outside edges before a shell; holes and cuts through walls last.

## Measure after every stage
- `measure {"summary":true}`: compare volume, bbox and face count with the plan. `ok: true` alone proves nothing.
- Hole and boss positions: `body_topology {"faces":"cylinders"}`, not the centre of mass.
- Change a parameter, re-measure, set it back: the design must follow.

## Fix, don't rebuild
- A wrong value: `timeline.edit` or `parameters.change` on that feature.
- Try risky steps after `edit.checkpoint`; go back with `edit.restore_checkpoint`.
- A failed batch rolled back: fix only the step it names and resend.

## Done when
- [ ] every body closed and named, every sketch at dof 0
- [ ] measures match the plan; parameter change behaves
- [ ] build script and `.sc` saved; print files exported; then use `solidcraft-verify` and `print-ready`
