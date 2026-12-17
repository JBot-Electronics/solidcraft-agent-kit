# Contributing

Thanks for helping. Small, focused changes are the easiest to review.

## Set up

    ./setup          # builds the two Docker images; nothing is installed on your machine
    ./dev-check      # ruff format, ruff lint, mypy, pytest, shellcheck, ./neutral (same as ./check --self)

`./dev-check` must end with "all clean" before you open a pull request. CI runs the same command.

## Add a check
- Put it in `toolkit/sckit/` as its own module with a docstring that says what it checks and how to run it.
- Read limits from the print rules (`sckit.rules.rules()`), never hard-code them. New limits go in
  `rules/print_rules.json` with a sensible default.
- Add a test in `toolkit/tests/` on a mesh built in memory (see `conftest.py`); no SolidCraft or slicer needed.
- Wire it into `sckit/check.py` so it shows in the report.
- Every result is PASS, FAIL or UNKNOWN; a check that measured nothing is UNKNOWN, never PASS.
- Examples stay generic (a bracket, a hinge, a tag). `./neutral` keeps personal paths and emails out; set
  `NEUTRAL_WORDS` to your own word list to keep other names out too.

## Add a skill
- One folder in `skills/<name>/` with a `SKILL.md`: front matter (`name`, `description` saying when to use it),
  then rules and a checklist. Keep it short; link to the app's own guide rather than copying it.

## Commits and pull requests
- One change per commit, each passing `./dev-check` on its own.
- Plain-sentence commit messages ("Add a hole size check to the mesh check"), no trailers.
- Open a pull request with what changed and how you checked it (paste the report if it is a check).

## Keep it neutral
Examples, tests and docs use generic parts (brackets, hinges, tags). No project, product, brand or person names,
no personal paths or email addresses, no bundled fonts or other licensed files.

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).
