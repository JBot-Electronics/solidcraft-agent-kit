"""Change tracing: each result keeps a sidecar with the SHA-256 of every input it was made from.

python -m sckit.trace record OUT INPUT...   write OUT.trace.json
python -m sckit.trace stale [FOLDER]        list results whose inputs changed since; exit 1 if any
python -m sckit.trace why OUT               which inputs changed, were added or went missing
A result with no sidecar is untraced: it cannot be trusted any more than a stale one.
"""

import hashlib
import json
import pathlib
import sys

SUFFIX = ".trace.json"


def sha(path):
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def sidecar(out):
    """The sidecar path for a result file."""
    out = pathlib.Path(out)
    return out.with_name(out.name + SUFFIX)


def record(out, inputs):
    """Write the sidecar for out: its own hash and each input's, paths relative to out's folder."""
    out = pathlib.Path(out)
    base = out.resolve().parent

    def rel(p):
        p = pathlib.Path(p).resolve()
        return str(p.relative_to(base)) if p.is_relative_to(base) else str(p)

    data = {"output": sha(out), "inputs": {rel(p): sha(p) for p in inputs}}
    sidecar(out).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")


def why(out):
    """Reasons out is stale, empty if it is current; ["untraced"] if it has no sidecar."""
    out = pathlib.Path(out)
    s = sidecar(out)
    if not s.exists():
        return ["untraced: no sidecar"]
    if not out.exists():
        return ["result missing"]
    data = json.loads(s.read_text())
    reasons = [] if sha(out) == data["output"] else ["result edited after it was traced"]
    for rel, h in data["inputs"].items():
        p = out.resolve().parent / rel
        if not p.exists():
            reasons.append(f"{rel}: missing")
        elif sha(p) != h:
            reasons.append(f"{rel}: changed")
    return reasons


def stale(folder="."):
    """{result: reasons} for every traced result under folder that is stale."""
    out = {}
    for s in sorted(pathlib.Path(folder).rglob("*" + SUFFIX)):
        r = s.with_name(s.name[: -len(SUFFIX)])
        if w := why(r):
            out[str(r)] = w
    return out


def main(argv):
    """The command line; see the module doc."""
    if argv[:1] == ["record"] and len(argv) >= 3:
        record(argv[1], argv[2:])
        return 0
    if argv[:1] == ["why"] and len(argv) == 2:
        w = why(argv[1])
        print("\n".join(w) or "current")
        return 1 if w else 0
    if argv[:1] == ["stale"]:
        s = stale(argv[1] if len(argv) > 1 else ".")
        for r, w in s.items():
            print(f"{r}: {'; '.join(w)}")
        print(f"{len(s)} stale")
        return 1 if s else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
