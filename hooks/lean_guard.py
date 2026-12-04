"""Stop a Lake command that would compile Mathlib from source (PreToolUse on Bash and PowerShell).

A Lean project that depends on Mathlib reaches it through `.lake/packages/mathlib`. When that
directory is missing, holds another revision than `lake-manifest.json` pins, or has no built
`Mathlib.olean`, a `lake build` (or `lake env`, `lake lean`, `lake test`, `lake exe`, `lake serve`)
clones Mathlib and compiles it: hours of CPU on a laptop, and nothing tells the session until it
is well under way. The fix is always minutes: link the project to a shared store that holds the
built revision (the hub's `lake-store.py link`), or download Mathlib's built files with
`lake exe cache get`.

So this hook reads the command a session is about to run. If it runs one of those Lake
subcommands in a project whose Mathlib is not built, it denies the command and says which of the
two fixes applies. In every other case it says nothing. `lake exe cache …` is always let through,
since it is the fix. A command that sets `LEAN_GUARD=off` is let through, for a source build that
is meant.

Where the command runs: the session's `cwd`, moved by the last `cd`, `pushd`, `Set-Location` or
`Push-Location` before the Lake call, and by Lake's own `-d`/`--dir`. The project is the nearest
directory at or above that one holding a `lakefile.lean` or `lakefile.toml`.

The shared store: `$LAKE_STORE`, else a `.lake-store` directory beside the project's repository
(the dev-root layout, `<dev>/<repo>` and `<dev>/.lake-store`). An entry is `<package>-<rev[:10]>`.

Every failure is silent and lets the command run: a guard must not be able to break a session.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

GUARDED = {"build", "env", "lean", "test", "exe", "serve", "run", "check-build"}
# Lake's options that take a value, so that the value is not read as the subcommand.
VALUED = {"-d", "--dir", "-f", "--file", "-K", "-R"}
TOKEN = re.compile(r'"[^"]*"|\'[^\']*\'|[^\s;&|()]+|[;&|()]')
CD = {"cd", "pushd", "set-location", "push-location", "sl"}
OFF = re.compile(r"LEAN_GUARD\s*=\s*['\"]?off", re.IGNORECASE)
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def unquote(tok: str) -> str:
    if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in "\"'":
        return tok[1:-1]
    return tok


def to_path(raw: str, base: Path) -> Path | None:
    """A path as a shell would read it, or None if it cannot be resolved here."""
    s = os.path.expandvars(os.path.expanduser(unquote(raw)))
    if "$" in s or "%" in s or not s:
        return None
    if os.name == "nt":
        m = re.match(r"^/([a-zA-Z])(/|$)(.*)", s)   # Git Bash: /c/Users/... -> C:/Users/...
        if m:
            s = f"{m.group(1).upper()}:/{m.group(3)}"
    p = Path(s)
    return p if p.is_absolute() else base / p


def lake_calls(command: str, cwd: Path) -> list[tuple[Path, str]]:
    """(directory, subcommand) for each guarded Lake call in the command."""
    toks = TOKEN.findall(command)
    here = cwd
    out = []
    i = 0
    while i < len(toks):
        t = unquote(toks[i])
        low = t.lower()
        name = re.split(r"[\\/]", low)[-1]
        if low in CD and i + 1 < len(toks) and toks[i + 1] not in ";&|()":
            nxt = toks[i + 1]
            if nxt.lower() in ("-path", "-literalpath") and i + 2 < len(toks):
                nxt = toks[i + 2]
                i += 1
            p = to_path(nxt, here)
            if p is not None:
                here = p
            i += 2
            continue
        if name in ("lake", "lake.exe"):
            d = here
            j = i + 1
            sub = None
            while j < len(toks):
                a = unquote(toks[j])
                if a in ";&|()":
                    break
                if a in ("-d", "--dir") and j + 1 < len(toks):
                    p = to_path(toks[j + 1], here)
                    d = p if p is not None else d
                    j += 2
                    continue
                if a.startswith("--dir="):
                    p = to_path(a[len("--dir="):], here)
                    d = p if p is not None else d
                    j += 1
                    continue
                if a in VALUED:
                    j += 2
                    continue
                if a.startswith("-"):
                    j += 1
                    continue
                sub = a
                break
            if sub in GUARDED:
                nxt = unquote(toks[j + 1]) if j + 1 < len(toks) else ""
                if not (sub == "exe" and nxt == "cache"):
                    out.append((d, sub))
            i = j + 1
            continue
        i += 1
    return out


def project_root(start: Path) -> Path | None:
    p = start
    for _ in range(6):
        if (p / "lakefile.lean").is_file() or (p / "lakefile.toml").is_file():
            return p
        if p.parent == p:
            return None
        p = p.parent
    return None


def built(pkg_dir: Path) -> bool:
    lib = pkg_dir / ".lake" / "build" / "lib"
    return (lib / "lean" / "Mathlib.olean").is_file() or (lib / "Mathlib.olean").is_file()


def head_rev(pkg_dir: Path) -> str | None:
    """The checked-out commit, when `.git/HEAD` is a plain detached commit; else None."""
    try:
        h = (pkg_dir / ".git" / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return h if HEX40.match(h) else None


def find_store(root: Path) -> Path | None:
    env = os.environ.get("LAKE_STORE")
    if env:
        return Path(env) if Path(env).is_dir() else None
    p = root
    for _ in range(4):
        if (p / ".lake-store").is_dir():
            return p / ".lake-store"
        if p.parent == p:
            return None
        p = p.parent
    return None


def problem(root: Path) -> str | None:
    """Why a Lake call in this project would compile Mathlib, or None if it would not."""
    try:
        manifest = json.loads((root / "lake-manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None   # no manifest yet: nothing pinned to check against
    pins = {p.get("name"): p for p in manifest.get("packages", []) if isinstance(p, dict)}
    if "mathlib" not in pins:
        return None
    rev = pins["mathlib"].get("rev") or ""
    pkgs = root / (manifest.get("packagesDir") or ".lake/packages")
    ml = pkgs / "mathlib"
    if not ml.is_dir():
        return "it has no Mathlib checkout in `.lake/packages`"
    have = head_rev(ml)
    if have and rev and have != rev:
        return f"its Mathlib checkout is at {have[:10]}, but the manifest pins {rev[:10]}"
    if not built(ml):
        return "its Mathlib checkout has no built `Mathlib.olean`"
    return None


def advice(root: Path, why: str) -> str:
    manifest = json.loads((root / "lake-manifest.json").read_text(encoding="utf-8"))
    pins = {p["name"]: p.get("rev") or "" for p in manifest.get("packages", [])
            if isinstance(p, dict) and p.get("name")}
    head = (f"lean-guard: this Lake command would compile Mathlib from source in {root}, "
            f"because {why}. That takes hours.")
    store = find_store(root)
    if store is not None:
        missing = [n for n, r in pins.items() if not (store / f"{n}-{r[:10]}").is_dir()]
        ml_ok = built(store / f"mathlib-{pins.get('mathlib', '')[:10]}")
        if ml_ok:
            dev = store.parent
            try:
                project = root.resolve().relative_to(dev.resolve()).parts[0]
            except (ValueError, IndexError):
                project = root.name
            script = os.environ.get("LAKE_STORE_SCRIPT") or "<hub>/lake-store.py"
            rest = (f" The store lacks {', '.join(missing)}: Lake fetches and builds those, which "
                    f"is quick, and a second `link` afterwards moves them into the store."
                    if missing else "")
            return (f"{head} The shared store {store} holds Mathlib built at the pinned revision. "
                    f"Link the project to it instead, then run the command again: "
                    f"`python {script} link {project}` (add `--yes` if the project has its own "
                    f"copies of the packages, which the link deletes).{rest} Never `lake update` "
                    f"or `lake clean` in a linked project.")
        return (f"{head} The shared store {store} has no built Mathlib at the pinned revision. "
                f"Download Mathlib's built files first, in {root}: `lake exe cache get`. Then the "
                f"hub's `lake-store.py link` adds this project's packages to the store, so the "
                f"next checkout finds them.")
    return (f"{head} Download Mathlib's built files first, in {root}: `lake exe cache get` "
            f"(minutes). Then run the command again.")


def decide(event: dict) -> str | None:
    if event.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    command = (event.get("tool_input") or {}).get("command") or ""
    if "lake" not in command or OFF.search(command):
        return None
    cwd = Path(event.get("cwd") or os.getcwd())
    seen = set()
    for d, _sub in lake_calls(command, cwd):
        root = project_root(d)
        if root is None or root in seen:
            continue
        seen.add(root)
        why = problem(root)
        if why:
            return advice(root, why) + (" If a source build is really meant, put `LEAN_GUARD=off` "
                                        "in the command.")
    return None


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        if not isinstance(event, dict):
            return 0
        reason = decide(event)
        if reason:
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }}))
    except Exception:   # noqa: BLE001 — a guard never breaks the session
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
