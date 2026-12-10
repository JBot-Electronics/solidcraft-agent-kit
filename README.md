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

## Quick start

    ./setup                                  # builds two Docker images; nothing is installed on your machine
    ./check path/to/stl-or-3mf-folder        # mesh, print rules, support, slicer; Markdown report, exit 1 on a fail
    ./check --cad design.sc test.json        # SolidCraft: closed bodies, interference, motion (needs solidcraft-cli)

Use the skills in Claude Code: this folder is a plugin (`.claude-plugin/plugin.json`); load it with
`claude --plugin-dir /path/to/solidcraft-agent-kit`, or copy `skills/` into `.claude/skills/`. They are `solidcraft-build`, `solidcraft-verify`, `print-ready` and `modular-design`.

## What is where

- `skills/`: short rules and checklists for the agent.
- `rules/print_rules.json`: nozzle, line, gap, hole, inlay and printer settings. Put a `print_rules.json` in your
  project to override any of them; the nearest one wins. `rules/fits.yaml`: one clearance table for printed fits.
- `toolkit/sckit/`: the Python behind the checks, plus helpers for build scripts (`sc.py` steps and runner,
  `geom.printable()` for artwork, `text.py` outlines from your own font, `settings.py` print sheets).
- `examples/`: a bracket with a swinging lever, and a two-colour tag in a failing and a fixed version.
- `./check --self`: the kit's own ruff, mypy, pytest and shellcheck run.

MIT licence.
