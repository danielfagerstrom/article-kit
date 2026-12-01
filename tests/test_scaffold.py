"""Scaffolding a new article, and the drift detection that keeps the copies honest.

Plus the integration test the proposal asks for: a *freshly scaffolded* article, filled
in with the smallest article's half that has one edge of every kind, passes
`linkage check`. CI runs the same fixture through the installed console script.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from conftest import run_cli
from linkage import scaffold
from scaffold_smoke import build


@pytest.fixture
def fresh(tmp_path):
    """A scaffolded article, with nothing else written into it."""
    root = tmp_path / "new-article"
    root.mkdir()
    scaffold.init(root, slug="fresh")
    return root


def test_init_writes_the_framework_owned_files_and_the_templates(fresh):
    for rel in scaffold.FRAMEWORK_OWNED.values():
        assert (fresh / rel).is_file(), rel
    for rel in scaffold.SEEDED.values():
        assert (fresh / rel).is_file(), rel
    for rel in scaffold.TEMPLATES.values():
        assert (fresh / rel).is_file(), rel


def test_the_swallowed_prose_gate_and_control_char_check_are_delivered(fresh):
    """Both scripts are framework-owned, so `init` writes them, `--sync` refreshes them and
    `linkage check` reports an edited copy (the gate once existed only in the scaffold)."""
    for name in ("check-swallowed-prose.py", "check-control-chars.py"):
        assert scaffold.FRAMEWORK_OWNED[f"scripts/{name}"] == f"scripts/{name}"
        assert (fresh / "scripts" / name).is_file(), name


def test_the_templates_are_substituted(fresh):
    toml = (fresh / "linkage.toml").read_text(encoding="utf-8")
    assert 'slug = "fresh"' in toml
    assert "@@" not in toml


def test_the_stamp_records_the_framework_owned_hashes(fresh):
    stamp = json.loads((fresh / "blueprint" / scaffold.STAMP).read_text(encoding="utf-8"))
    assert set(stamp["framework_owned"]) == set(scaffold.FRAMEWORK_OWNED.values())
    assert all(len(h) == 12 for h in stamp["framework_owned"].values())


def test_a_second_init_leaves_the_articles_own_files_alone(fresh):
    own = fresh / "blueprint" / "src" / "macros.tex"
    own.write_text("% my notation\n", encoding="utf-8")
    scaffold.init(fresh, slug="fresh")
    assert own.read_text(encoding="utf-8") == "% my notation\n"


def test_sync_refreshes_a_framework_file_but_writes_no_templates(fresh):
    owned = fresh / "blueprint" / "src" / "linkage-macros.tex"
    owned.write_text("% edited by hand\n", encoding="utf-8")
    (fresh / "linkage.toml").unlink()

    assert scaffold.drift(fresh) == ["blueprint/src/linkage-macros.tex"]
    scaffold.init(fresh, slug="fresh", sync=True)
    assert scaffold.drift(fresh) == []
    assert not (fresh / "linkage.toml").exists()   # templates are the article's


def test_drift_is_silent_on_an_untouched_scaffold(fresh):
    assert scaffold.drift(fresh) == []


def test_a_missing_framework_file_is_not_drift(fresh):
    """Only a *divergent* copy is reported; an absent one is `init`'s job to restore."""
    (fresh / "blueprint" / "src" / "latexmkrc").unlink()
    assert scaffold.drift(fresh) == []


# --- the integration test -------------------------------------------------------------


def test_a_freshly_scaffolded_article_passes_linkage_check(tmp_path):
    root = build(tmp_path / "smoke")
    rc, out, err = run_cli("--root", str(root), "check")
    assert rc == 0, out + err
    assert "LINKAGE CHECK OK" in out
    assert "3 statement nodes (1 \\leanok, 1 with a \\leanok proof)" in out
    assert "1 verbatim" in out


def test_the_scaffolded_article_declares_a_grounded_trust_boundary(tmp_path):
    root = build(tmp_path / "smoke")
    rc, _, err = run_cli("--root", str(root), "axioms", "--check")
    assert rc == 0, err
    assert "1 interface axiom(s)" in err


def test_an_edited_framework_file_shows_up_in_the_check(tmp_path):
    root = build(tmp_path / "smoke")
    (root / "blueprint" / "src" / "blueprint.sty").write_text("% mine now\n", encoding="utf-8")
    rc, out, _ = run_cli("--root", str(root), "check")
    assert rc == 0
    assert "advisory [scaffold] blueprint/src/blueprint.sty differs" in out


# --- --sync in a paper-only repository -------------------------------------------------


def test_sync_works_in_a_paper_only_repository(tmp_path):
    root = tmp_path / "paper-only"
    (root / "paper").mkdir(parents=True)
    (root / "linkage.toml").write_text('slug = "ppr"\n', encoding="utf-8")
    stale = root / ".claude" / "rules" / "article-kit" / "core.md"
    stale.parent.mkdir(parents=True)
    stale.write_text("% stale\n", encoding="utf-8")

    rc, out, err = run_cli("--root", str(root), "init", "--sync")
    assert rc == 0, out + err
    assert stale.read_text(encoding="utf-8") != "% stale\n"
    assert (stale.parent / "writing.md").is_file()
    for skipped in ("blueprint.md", "ledger.md", "lean.md"):
        assert not (stale.parent / skipped).exists()
    assert not (root / "blueprint").exists()
    # the two source checks read the paper directories, so a paper-only repository gets them
    assert sorted(p.name for p in (root / "scripts").iterdir()) == [
        "check-control-chars.py", "check-swallowed-prose.py"]
    assert scaffold.drift(root) == []


def test_sync_seeds_mcp_json_once_the_lean_project_exists(fresh):
    """`.mcp.json` is the scaffold's, not a session's: an unattended session cannot write it
    (Claude Code's sensitive files), so `--sync` writes it when `Formalization/` appears."""
    mcp = fresh / ".mcp.json"
    assert "lean-lsp-mcp" in mcp.read_text(encoding="utf-8")
    mcp.unlink()
    rc, out, err = run_cli("--root", str(fresh), "init", "--sync")
    assert rc == 0, out + err
    assert not mcp.exists()
    (fresh / "Formalization").mkdir()
    rc, out, err = run_cli("--root", str(fresh), "init", "--sync")
    assert rc == 0, out + err
    args = json.loads(mcp.read_text(encoding="utf-8"))["mcpServers"]["lean-lsp"]["args"]
    assert args == ["lean-lsp-mcp", "--lean-project-path", "Formalization"]


def test_a_scaffolded_tree_is_clean_after_a_build(fresh, real_run):
    """Every file `scripts/build-blueprint.sh` writes is ignored (Q-0951: Paper II committed nine)."""
    def _git(root, *argv):
        return real_run(["git", "-C", str(root), *argv], capture_output=True, text=True)

    _git(fresh, "init", "-q")
    exts = ("aux", "fdb_latexmk", "fls", "log", "out", "toc", "pdf", "synctex.gz")
    written = [".manifest-preview.json", "blueprint/web/index.html"]
    written += [f"blueprint/src/print.{e}" for e in exts]
    for rel in written:
        (fresh / rel).parent.mkdir(parents=True, exist_ok=True)
        (fresh / rel).write_text("x", encoding="utf-8")
    assert sorted(_git(fresh, "check-ignore", *written).stdout.split()) == sorted(written)
    tracked_or_new = _git(fresh, "status", "--porcelain", "-uall").stdout
    assert not any(w in tracked_or_new for w in written), tracked_or_new


def test_sync_adds_missing_ignore_lines_and_keeps_the_articles_own(fresh):
    (fresh / "blueprint" / "src" / "content.tex").write_text("", encoding="utf-8")   # a blueprint exists
    gi = fresh / ".gitignore"
    gi.write_text("my-own/\n.manifest-preview.json", encoding="utf-8")   # no final newline
    rc, out, err = run_cli("--root", str(fresh), "init", "--sync")
    assert rc == 0, out + err
    lines = gi.read_text(encoding="utf-8").splitlines()
    assert "my-own/" in lines
    assert lines.count(".manifest-preview.json") == 1
    assert "blueprint/src/print.pdf" in lines and "blueprint/web/" in lines
    before = gi.read_text(encoding="utf-8")
    rc, out, err = run_cli("--root", str(fresh), "init", "--sync")
    assert gi.read_text(encoding="utf-8") == before   # idempotent


def _paper_only(tmp_path):
    root = tmp_path / "paper-only"
    (root / "paper").mkdir(parents=True)
    (root / "linkage.toml").write_text('slug = "ppr"\n', encoding="utf-8")
    rc, out, err = run_cli("--root", str(root), "init", "--sync")
    assert rc == 0, out + err
    return root


def test_sync_stamps_a_paper_only_repository_at_the_root(tmp_path):
    root = _paper_only(tmp_path)
    stamp = json.loads((root / scaffold.STAMP).read_text(encoding="utf-8"))
    assert "scripts/check-control-chars.py" in stamp["framework_owned"]
    assert not (root / "blueprint").exists()
    rc, out, err = _check(root)
    assert rc == 0, out + err


def test_check_tells_a_scaffold_change_from_a_local_edit_without_a_blueprint(tmp_path):
    root = _paper_only(tmp_path)
    older = "# an older scaffold copy\n"
    rel = "scripts/check-control-chars.py"
    path = root / scaffold.STAMP
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["framework_owned"][rel] = scaffold.sha(older)
    path.write_text(json.dumps(doc), encoding="utf-8")
    (root / rel).write_text(older, encoding="utf-8")
    assert scaffold.drift_directions(root) == [(rel, "scaffold")]
    rc, out, _ = _check(root)
    assert rc == 1
    assert rel + ": scaffold" in out
    (root / rel).write_text("# mine\n", encoding="utf-8")
    assert scaffold.drift_directions(root) == [(rel, "both")]


def test_the_build_script_is_delivered_with_the_utf8_fix_and_lf_endings(fresh):
    data = (fresh / "scripts" / "build-blueprint.sh").read_bytes()
    assert b"\r" not in data
    assert b"PYTHONUTF8=1 plastex" in data


def test_init_writes_the_two_licence_texts_and_sync_does_not(fresh, tmp_path):
    for name in ("Apache-2.0.txt", "CC-BY-4.0.txt"):
        assert (fresh / "LICENSES" / name).stat().st_size > 1000, name
    # An existing text is left alone; `--sync` does not add a LICENSES/ to a repository without.
    (fresh / "LICENSES" / "Apache-2.0.txt").write_text("mine", encoding="utf-8")
    scaffold.init(fresh, slug="fresh")
    assert (fresh / "LICENSES" / "Apache-2.0.txt").read_text(encoding="utf-8") == "mine"
    old = tmp_path / "old"
    old.mkdir()
    scaffold.init(old, slug="old", sync=True)
    assert not (old / "LICENSES").exists()


# --- init --sync --check -------------------------------------------------------------

CORE = ".claude/rules/article-kit/core.md"


def _check(root):
    return run_cli("--root", str(root), "init", "--sync", "--check")


def _stamp_hash(root, dest_rel, text):
    path = root / "blueprint" / scaffold.STAMP
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["framework_owned"][dest_rel] = scaffold.sha(text)
    path.write_text(json.dumps(doc), encoding="utf-8")


def test_check_is_clean_and_exits_0_on_a_fresh_scaffold(fresh):
    rc, out, err = _check(fresh)
    assert rc == 0, out + err
    assert "matches" in out


def test_check_names_a_local_edit_as_the_articles(fresh):
    owned = fresh / CORE
    owned.write_text("% mine\n", encoding="utf-8")
    rc, out, _ = _check(fresh)
    assert rc == 1
    assert CORE + ": article" in out
    assert owned.read_text(encoding="utf-8") == "% mine\n"   # writes nothing


def test_check_names_a_scaffold_change_as_the_scaffolds(fresh):
    """The article's copy is what it last received; the framework's has since moved."""
    _stamp_hash(fresh, CORE, "an older scaffold copy\n")
    (fresh / CORE).write_text("an older scaffold copy\n", encoding="utf-8")
    rc, out, _ = _check(fresh)
    assert rc == 1
    assert CORE + ": scaffold" in out
    assert scaffold.drift_directions(fresh) == [(CORE, "scaffold")]


def test_check_names_both_when_each_side_moved(fresh):
    _stamp_hash(fresh, CORE, "an older scaffold copy\n")
    (fresh / CORE).write_text("% mine\n", encoding="utf-8")
    assert scaffold.drift_directions(fresh) == [(CORE, "both")]


def test_check_says_unrecorded_without_a_stamp(fresh):
    (fresh / "blueprint" / scaffold.STAMP).unlink()
    (fresh / "blueprint" / "src" / "latexmkrc").write_text("% x\n", encoding="utf-8")
    rc, out, _ = _check(fresh)
    assert rc == 1
    assert "blueprint/src/latexmkrc: unrecorded" in out


def test_check_runs_where_linkage_toml_is_broken(fresh):
    (fresh / "linkage.toml").write_text("this is [not toml\n", encoding="utf-8")
    (fresh / "scripts" / "build-blueprint.sh").write_text("# x\n", encoding="utf-8")
    rc, out, err = _check(fresh)
    assert rc == 1, out + err
    assert "scripts/build-blueprint.sh" in out


def test_check_needs_sync(fresh):
    rc, _, _ = run_cli("--root", str(fresh), "init", "--check")
    assert rc == 2


# --- init --sync --check --rev -------------------------------------------------------


@pytest.fixture
def real_git(monkeypatch, real_run):
    monkeypatch.setattr(subprocess, "run", real_run)


def _git(root, *argv):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t",
                    "-c", "commit.gpgsign=false", *argv], check=True, capture_output=True)


def _commit_all(root, msg):
    _git(root, "add", "-A")
    _git(root, "commit", "-m", msg)


def _check_rev(root, rev):
    return run_cli("--root", str(root), "init", "--sync", "--check", "--rev", rev)


@pytest.fixture
def repo(fresh, real_git):
    _git(fresh, "init", "-q")
    _commit_all(fresh, "scaffold")
    return fresh


def test_rev_reads_the_commit_not_the_working_tree(repo):
    (repo / CORE).write_text("% unpulled edit\n", encoding="utf-8")
    assert _check(repo)[0] == 1
    rc, out, err = _check_rev(repo, "HEAD")
    assert rc == 0, out + err
    assert "matches" in out


def test_rev_reports_what_the_commit_has_though_the_tree_is_clean(repo):
    (repo / CORE).write_text("% mine\n", encoding="utf-8")
    _commit_all(repo, "edit")
    src = next(rel for rel, dest in scaffold.FRAMEWORK_OWNED.items() if dest == CORE)
    (repo / CORE).write_text(
        (scaffold.scaffold_dir() / src).read_text(encoding="utf-8"), encoding="utf-8")
    assert _check(repo)[0] == 0
    rc, out, _ = _check_rev(repo, "HEAD")
    assert rc == 1
    assert CORE + ": article" in out


def test_rev_reads_a_stamp_present_only_at_the_ref(repo):
    older = "an older scaffold copy\n"
    _stamp_hash(repo, CORE, older)
    (repo / CORE).write_text(older, encoding="utf-8")
    _commit_all(repo, "old sync")
    (repo / "blueprint" / scaffold.STAMP).unlink()   # the working tree has no stamp
    assert CORE + ": unrecorded" in _check(repo)[1]
    rc, out, _ = _check_rev(repo, "HEAD")
    assert rc == 1
    assert CORE + ": scaffold" in out


def test_rev_unknown_ref_exits_2_with_one_line(repo):
    rc, out, err = _check_rev(repo, "no-such-ref")
    assert rc == 2
    assert out == ""
    assert len(err.strip().splitlines()) == 1


def test_rev_outside_a_git_repository_exits_2(fresh, real_git):
    rc, _, err = _check_rev(fresh, "HEAD")
    assert rc == 2 and err.strip()


def test_rev_needs_check(repo):
    rc, _, err = run_cli("--root", str(repo), "init", "--sync", "--rev", "HEAD")
    assert rc == 2 and "--rev needs --check" in err
