"""The guard against compiling Mathlib from source: `hooks/lean_guard.py`, run on PreToolUse.

Held here: the hooks file runs it before every Bash and PowerShell command, synchronously; it
denies a guarded Lake call in a project whose Mathlib is missing, at another revision or unbuilt,
and names the fix (the shared store's link when the store has the packages, `lake exe cache get`
otherwise); it lets everything else through without a word, `lake exe cache` and `LEAN_GUARD=off`
included; and it never fails, whatever it is fed.
"""

from __future__ import annotations

import json
import os
import sys

import pytest

from conftest import REPO

HOOKS = REPO / "hooks" / "hooks.json"
SCRIPT = REPO / "hooks" / "lean_guard.py"
REV = "fabf563a7c" + "0" * 30
OTHER = "1234567890" + "0" * 30


@pytest.fixture
def guard(real_run, tmp_path):
    def run(command, cwd, tool="Bash", raw=None, store=None):
        env = {k: v for k, v in os.environ.items() if k not in ("LAKE_STORE", "LAKE_STORE_SCRIPT")}
        if store is not None:
            env["LAKE_STORE"] = str(store)
        event = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(cwd),
                 "tool_input": {"command": command}}
        r = real_run([sys.executable, str(SCRIPT)], input=raw if raw is not None else json.dumps(event),
                     text=True, capture_output=True, env=env, timeout=30)
        assert r.returncode == 0 and r.stderr == ""
        if not r.stdout.strip():
            return None
        out = json.loads(r.stdout)["hookSpecificOutput"]
        assert out["hookEventName"] == "PreToolUse" and out["permissionDecision"] == "deny"
        return out["permissionDecisionReason"]
    return run


def project(root, *, mathlib=True, checkout=True, olean=True, head=None, extra=()):
    """A Lean project under `root`: lakefile, manifest pinning mathlib at REV, and its packages."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "lakefile.lean").write_text("import Lake\n", encoding="utf-8")
    pkgs = [{"name": "mathlib", "type": "git", "rev": REV}] if mathlib else []
    pkgs += [{"name": n, "type": "git", "rev": REV} for n in extra]
    (root / "lake-manifest.json").write_text(json.dumps({"packages": pkgs}), encoding="utf-8")
    ml = root / ".lake" / "packages" / "mathlib"
    if checkout:
        ml.mkdir(parents=True)
        if olean:
            lib = ml / ".lake" / "build" / "lib" / "lean"
            lib.mkdir(parents=True)
            (lib / "Mathlib.olean").write_bytes(b"")
        if head:
            (ml / ".git").mkdir()
            (ml / ".git" / "HEAD").write_text(head + "\n", encoding="utf-8")
    return root


def store_with(store, *names, built=True):
    for n in names:
        e = store / f"{n}-{REV[:10]}"
        e.mkdir(parents=True)
        if n == "mathlib" and built:
            (e / ".lake" / "build" / "lib" / "lean").mkdir(parents=True)
            (e / ".lake" / "build" / "lib" / "lean" / "Mathlib.olean").write_bytes(b"")
    return store


def test_the_hooks_file_runs_the_guard_before_shell_commands():
    doc = json.loads(HOOKS.read_text(encoding="utf-8"))
    (group,) = doc["hooks"]["PreToolUse"]
    assert set(group["matcher"].split("|")) == {"Bash", "PowerShell"}
    (hook,) = group["hooks"]
    assert hook["type"] == "command" and not hook.get("async")    # it must decide before the run
    assert "${CLAUDE_PLUGIN_ROOT}/hooks/lean_guard.py" in hook["command"]
    assert hook["command"].endswith("|| true") and hook["timeout"] <= 30
    assert SCRIPT.is_file()


def test_a_built_project_and_other_commands_pass_in_silence(guard, tmp_path):
    p = project(tmp_path / "dev" / "repo")
    assert guard("lake build", p) is None
    assert guard("git status && ls", p) is None
    assert guard("lake build", tmp_path) is None           # no lakefile: not a Lean project


def test_an_unbuilt_mathlib_is_denied_with_the_cache_download(guard, tmp_path):
    p = project(tmp_path / "dev" / "repo", olean=False)
    reason = guard("lake build Foo", p)
    assert reason and "no built `Mathlib.olean`" in reason
    assert "lake exe cache get" in reason and "LEAN_GUARD=off" in reason


def test_a_missing_checkout_and_a_wrong_revision_are_denied(guard, tmp_path):
    assert "no Mathlib checkout" in guard("lake env lean X.lean", project(tmp_path / "a", checkout=False))
    reason = guard("lake build", project(tmp_path / "b", head=OTHER))
    assert reason and "1234567890" in reason and "fabf563a7c" in reason
    assert guard("lake build", project(tmp_path / "c", head=REV)) is None


def test_the_store_is_named_when_it_holds_a_built_mathlib(guard, tmp_path):
    dev = tmp_path / "dev"
    p = project(dev / "repo" / "Formalization", checkout=False, extra=("batteries",))
    store_with(dev / ".lake-store", "mathlib", "batteries")
    reason = guard("lake build", p)
    assert reason and "lake-store.py link repo" in reason and "--yes" in reason
    assert str(dev / ".lake-store") in reason and "lacks" not in reason


def test_a_small_package_missing_from_the_store_still_means_link(guard, tmp_path):
    dev = tmp_path / "dev"
    p = project(dev / "repo", checkout=False, extra=("ScaleSpaceCore",))
    store_with(dev / ".lake-store", "mathlib")
    reason = guard("lake build", p)
    assert reason and "lake-store.py link repo" in reason and "lacks ScaleSpaceCore" in reason


def test_a_store_without_a_built_mathlib_falls_back_to_the_download(guard, tmp_path):
    dev = tmp_path / "dev"
    p = project(dev / "repo", checkout=False)
    store_with(dev / ".lake-store", "mathlib", built=False)
    reason = guard("lake build", p)
    assert reason and "no built Mathlib" in reason and "lake exe cache get" in reason
    elsewhere = store_with(tmp_path / "elsewhere", "batteries")
    reason = guard("lake build", p, store=elsewhere)      # $LAKE_STORE wins over the walk
    assert reason and str(elsewhere) in reason and "lake exe cache get" in reason


def test_the_hooks_files_own_command_denies_when_run_by_a_shell(real_run, tmp_path):
    """The command string itself, as Claude Code runs it, not only the script."""
    import shutil
    sh = shutil.which("sh") or shutil.which("bash")
    if sh is None:
        pytest.skip("no POSIX shell")
    (group,) = json.loads(HOOKS.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    p = project(tmp_path / "repo", olean=False)
    event = {"tool_name": "Bash", "cwd": str(p), "tool_input": {"command": "lake build"}}
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(REPO).replace("\\", "/"))
    r = real_run([sh, "-c", group["hooks"][0]["command"]], input=json.dumps(event), text=True,
                 capture_output=True, env=env, timeout=60)
    assert r.returncode == 0
    out = json.loads(r.stdout.strip().splitlines()[0])["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"


def test_the_directory_follows_cd_and_lakes_own_dir_option(guard, tmp_path):
    p = project(tmp_path / "dev" / "repo" / "Formalization", olean=False)
    for cmd in (f'cd "{p}" && lake build', f"cd {p.parent} && cd Formalization && lake build",
                f"lake -d {p} build", f"lake --dir={p} build", f"Set-Location '{p}'; lake build"):
        assert guard(cmd, tmp_path, tool="PowerShell" if "Set-Location" in cmd else "Bash"), cmd
    assert guard("lake build", p / "Sub" / "Dir")          # the nearest lakefile above


def test_the_fix_and_an_intended_source_build_are_let_through(guard, tmp_path):
    p = project(tmp_path / "repo", olean=False)
    assert guard("lake exe cache get", p) is None
    assert guard("lake exe cache get && lake build", p)  # the second call is still guarded
    assert guard("LEAN_GUARD=off lake build", p) is None
    assert guard("lake update", p) is None              # not a build: other rules cover it
    assert guard('git commit -m "lake build fixed"', p) is None


def test_a_project_without_mathlib_or_manifest_is_not_judged(guard, tmp_path):
    assert guard("lake build", project(tmp_path / "a", mathlib=False, checkout=False)) is None
    bare = tmp_path / "b"
    bare.mkdir()
    (bare / "lakefile.toml").write_text("", encoding="utf-8")
    assert guard("lake build", bare) is None


@pytest.mark.parametrize("raw", ["", "not json", "[]", '{"tool_name": "Bash"}',
                                 '{"tool_name": "Bash", "tool_input": {"command": 5}}'])
def test_it_never_fails_whatever_it_is_fed(guard, tmp_path, raw):
    assert guard("", tmp_path, raw=raw) is None
