# solidcraft-agent-kit

Skills and checks that let an AI agent build parts in [SolidCraft](https://github.com/tangency-labs/solidcraft),
prove they fit and move, and prove they will print.

| Built and verified by an agent | Inlay as drawn: fails | Fixed: passes |
|---|---|---|
| ![bracket](docs/bracket.png) | ![bad tag](docs/tag_bad.png) | ![fixed tag](docs/tag_fixed.png) |

```
$ ./check examples
| File                             | Mesh | Print rules   | Support | Slicer               | Result   |
| bracket/out/Bracket.stl          | ok   | ok            | ok      | 2/2 printers, 10.7 g | pass     |
| bracket/out/Lever.stl            | ok   | ok            | ok      | 2/2 printers, 1.2 g  | pass     |
| two-colour-tag/out/tag_bad.3mf   | ok   | fail (inlays) | ok      | 2/2 printers, 3.4 g  | **FAIL** |
| two-colour-tag/out/tag_fixed.3mf | ok   | ok (inlays)   | ok      | 2/2 printers, 3.4 g  | pass     |
```

## What you need

- **Docker.** Every check runs in a container; nothing is installed on your machine.
- **SolidCraft** (with its `solidcraft-cli`), only for building parts and for the CAD checks.
- **Claude Code** (or another agent that loads skills), only for the skills.

## Get started

**1. Build the check images** (once, a few minutes; the slicer image is about 2 GB):

    ./setup

**2. Check some print files:**

    ./check path/to/folder-or-file           # STL or 3MF: mesh, print rules, support, slicer
    ./check --no-slicer path/to/folder       # the same without slicing, in seconds

You get a Markdown table and a list of what failed and why. The exit code is 1 if anything fails, so it drops
straight into CI. A file that passed before with the same bytes and rules comes from the cache (`--force` reruns it;
failures are never cached), slicing runs printers in parallel and one heavy job at a time machine-wide, and each
stage's time is printed against its budget (`budgets_s` in the rules).

**More checks**, each a PASS/FAIL/UNKNOWN table (UNKNOWN never passes). See [examples/hinge](examples/hinge):

    ./check --fit fit.yaml                 moving parts keep a running gap at the worst printed size
    ./check --req requirements.yaml        requirements against measured, traced results
    ./check --trace stale .                results whose inputs changed since they were made
    ./check --limits limits.yaml OLD.yaml LIMITS-CHANGELOG.md   loosening a limit needs a reason
    ./check --contrast colours.json        text and inlays readable in the colours as printed
    ./check --bom holes.json bom.csv       enough screws and inserts for the holes

**3. Check a design in SolidCraft** (closed bodies, no overlaps, joints move freely):

    ./check --cad path/to/design.sc path/to/test.json

See [examples/bracket/verify_test.json](examples/bracket/verify_test.json) for a test file to copy.

**4. Give your agent the skills.** This folder is a Claude Code plugin:

    claude --plugin-dir /path/to/solidcraft-agent-kit

Or copy `skills/` into your project's `.claude/skills/`.

## How a session goes

1. You ask the agent for a part. `solidcraft-build` has it work out the numbers first, build in small named
   steps and measure after each one.
2. `solidcraft-verify` has it prove the part: closed bodies, no interference at rest or at the joint limits,
   and a motion study through the full range.
3. `print-ready` has it export, run `./check`, fix what fails (thicker lines, wider gaps, bigger text) and
   check again.
4. `modular-design` keeps parts swappable: they lock in place before the screws go in, bearings do the turning
   and screws only clamp, and every fit comes from one clearance table.
5. You print one, look at it, and only then print the batch.

## Make the rules yours

The defaults live in [rules/print_rules.json](rules/print_rules.json): 0.4 mm nozzle, lines at least 0.9 mm,
gaps 0.8 mm, holes 0.7 mm, inlays 1 mm deep, text at least 4.5 mm, and the printer profiles to slice on.
Put a `print_rules.json` in your project with only the values you want to change; the nearest one wins.
Printed-fit clearances (press, slide, free, bearing seat), the print allowance and running gap, and the hole sizes
for each screw and insert are in [rules/fits.yaml](rules/fits.yaml).

## Use it in CI

    - run: ./setup
    - run: ./check --no-slicer out/

This repo's own [CI](.github/workflows/ci.yml) does the same on the examples, and checks that the bad tag fails.

## What is where

| Folder | What |
|---|---|
| `skills/` | the four agent skills: short rules and checklists |
| `rules/` | print rules and the fits table |
| `toolkit/sckit/` | the Python behind the checks, plus helpers for build scripts (`sc.py`, `geom.printable()`, `text.py`) |
| `docker/` | the geometry and slicer images |
| `examples/` | a bracket with a swinging lever, a two-colour tag (failing and fixed), and a hinge for the fit and requirement checks |

## If something goes wrong

- **"image not found":** run `./setup` first.
- **`--cad` can't find `solidcraft-cli`:** install SolidCraft, or put `solidcraft-cli` on your `PATH`.
- **SolidCraft won't open the design:** it only opens files in the folders it allows; keep designs inside one.
- **The slicer step is slow:** use `--no-slicer` while you iterate, and the full check before you print.

## Contributing

Ideas, checks and skills are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and our
[code of conduct](CODE_OF_CONDUCT.md). Run `./check --self` before you open a pull request.

MIT licence.
