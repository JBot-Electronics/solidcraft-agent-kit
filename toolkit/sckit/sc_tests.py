"""Run a SolidCraft test script headless on a design (the design file is never changed) and judge the results.

    python3 sc_tests.py DESIGN.sc TEST.json      exit 1 on a fail

TEST.json is a command script ({"commands": [...]}); {DESIGN} in it becomes the design's folder (SolidCraft wants
absolute paths). It fails on: an open body in any inspect.measure, an inspect.interference count over 0, a motion
study that collides, a joint.drive with errors, conflicts or a stop by contact, and a step that did not run.
Plain Python, no packages: it runs where solidcraft-cli is (the host), as the CAD app is not in a container.
"""

import json
import pathlib
import subprocess
import sys
import tempfile

ALIASES = {"measure": "inspect.measure"}  # names only the live app's batch takes


def load(test, design):
    """Read a test script, fill {DESIGN} with the design's folder and map live-app command names to CLI ones."""
    text = pathlib.Path(test).read_text().replace("{DESIGN}", str(pathlib.Path(design).resolve().parent))
    cmds = json.loads(text)
    cmds = cmds["commands"] if isinstance(cmds, dict) else cmds
    for c in cmds:
        c["command"] = ALIASES.get(c["command"], c["command"])
    return cmds


def judge(cmds, results):
    """(lines, fails) for each step's result."""
    lines, fails = [], []
    for i, (c, x) in enumerate(zip(cmds, results[: len(cmds)])):  # noqa: B905  (macOS ships Python 3.9)
        if not isinstance(x, dict):
            continue
        cmd = c["command"]
        if cmd == "inspect.measure":
            bodies = [b for b in x.get("bodies") or [] if isinstance(b, dict)]
            bad = [b["name"] for b in bodies if not b.get("closed", True)]
            lines.append(f"step {i} measure: {len(bodies)} bodies, open: {', '.join(bad) or 'none'}")
            if bad:
                fails.append(f"open bodies: {', '.join(bad)}")
        elif cmd == "inspect.interference":
            n = x.get("count", 0) or 0
            pairs = [f"{p.get('a')}/{p.get('b')}" for p in x.get("interferences", []) if isinstance(p, dict)]
            lines.append(f"step {i} interference: {n}" + (f" ({', '.join(pairs[:6])})" if pairs else ""))
            if n:
                fails.append(f"step {i}: {n} interference(s)")
        elif cmd == "motion.interference":
            ok = x.get("clear") and not x.get("truncated")
            lines.append(
                f"step {i} motion '{c['params'].get('study')}': {'clear' if ok else 'COLLIDES'}"
                f" over {x.get('samples', '?')} samples"
            )
            if not ok:
                fails.append(f"motion '{c['params'].get('study')}': {json.dumps(x.get('collisions'))[:300]}")
        elif cmd == "joint.drive":
            stuck = {k: x.get(k) for k in ("errors", "conflicts", "stopped_by_contact") if x.get(k)}
            if stuck:
                lines.append(f"step {i} joint.drive: {json.dumps(stuck)[:200]}")
                fails.append(f"step {i}: joint '{c['params'].get('joint')}' did not reach {c['params'].get('value')}")
    if len(results) < len(cmds):
        fails.append(f"stopped after step {len(results)} of {len(cmds)}")
    return lines, fails


def run(design, test, cli="solidcraft-cli"):
    """Run the test on the design with solidcraft-cli; return (lines, fails) as judge() does."""
    cmds = load(test, design)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"commands": cmds}, f)
    r = subprocess.run(
        [cli, "run", f.name, "--in", str(design), "--quiet", "--results", "--allow-errors"],
        capture_output=True,
        text=True,
    )
    out = r.stdout
    try:
        res = json.loads(out[min(i for i in (out.find("["), out.find("{")) if i >= 0) :])
    except (ValueError, json.JSONDecodeError):
        return [], [f"could not run: {(r.stderr or r.stdout)[-400:]}"]
    if isinstance(res, dict):
        err = res.get("error")
        lines, fails = judge(cmds, res.get("results", []))
        if err:
            fails.append(f"step {err.get('step')} ({err.get('command')}): {str(err.get('error'))[:300]}")
        return lines, fails
    return judge(cmds, res)


def main(design, test):
    """Print the Markdown result of one test; return the exit code."""
    lines, fails = run(design, test)
    print(f"# SolidCraft check: {pathlib.Path(test).name} on {pathlib.Path(design).name}\n")
    print("\n".join(f"- {ln}" for ln in lines))
    print("\n" + ("**FAIL**\n\n" + "\n".join(f"- {f}" for f in fails) if fails else "pass"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
