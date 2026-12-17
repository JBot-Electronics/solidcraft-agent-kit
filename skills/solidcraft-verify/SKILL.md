---
name: solidcraft-verify
description: Use before calling a SolidCraft assembly or moving part done. Proves closed bodies, no interference at rest and at joint limits, clear motion, swap path, and that every part is held.
---

# Verify a design in SolidCraft

"Done" means proven by a test script that anyone can rerun, not a screenshot that looks right.

## Write a test script
Keep `tests/<name>_test.json` next to the design: a `{"commands": [...]}` list that runs on a copy of the design.
Use `{DESIGN}` for the design's folder in any file path. Run it with:

    ./check --cad design.sc tests/name_test.json

It fails on an open body, any interference, a colliding motion study, a joint that does not reach its value, or a step that did not run.

## What the test must cover
- [ ] `inspect.measure {"summary":true}`: every body `closed`.
- [ ] `inspect.interference` on all bodies at rest: count 0.
- [ ] Joints: put bodies in components, `joint.as_built` with real limits, then `joint.drive` to each limit and run `inspect.interference` there too.
- [ ] Motion: `motion.study` over the full range and `motion.interference`: `clear`, not `truncated`.
- [ ] Swap path: move the swappable module out along its removal path in steps (`solid.move`) and check interference at each step. A part that cannot come out is not modular.
- [ ] Contact only where declared: parts closer than 0.3 mm should be the fits you meant (pin in bore, face on face). Anything else touching is a mistake waiting to rub.
- [ ] No floating parts: every part is held by a fit, a screw or a joint to the fixed base. A part that hovers over nothing in CAD falls off in real life.

## Numbers, not looks
- Verify with numbers: each check states the value it needs and the value it measured.
- A result is PASS, FAIL or UNKNOWN. A check that did not run, measured nothing, or whose evidence is stale is UNKNOWN, and UNKNOWN is never a pass. Say so in the report.
- Keep requirements in `requirements.yaml` and run `./check --req requirements.yaml`. Results carry a trace sidecar; `./check --trace why <result>` says which input changed.
- Limits live in one `limits.yaml`. Tighten freely; loosen only with a `LIMITS-CHANGELOG.md` line giving the reason (`./check --limits`).
- Stress results: look at the stress plot before you diagnose. A coarse mesh overstates deflection on thin walls: refine it until the number stops moving before you stiffen anything.
- Run one heavy job (slicing, FEA, long sweeps) at a time; `./check` queues for a machine-wide slot.

## Show it
- One iso snapshot and one at a joint limit: `solidcraft-cli snapshot --in design.sc --out shot.png --view iso`.
- Report what the test printed, word for word. If a check was skipped (no CLI, file outside an allowed folder), say so.
