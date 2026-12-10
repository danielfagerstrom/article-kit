"""The release commands: the gate a build must pass, and the export it then writes.

The gate tests mirror `spatial-hemigroup-scale-space`'s `scripts/tests/test_export_release.py`,
which this port replaces: rule 6 of `docs/RELEASE.md` — a release after a module's first names
that first release in the date line and closes with a version-history entry for the version
being exported; a first release is exempt from both.

The export tests are about the *parameterization*: every constant that was a module-specific
literal in that repository's script (chapters, paper directory, tag, roots, headline, records,
title, repository URL, the Lake libraries) must now come from `linkage.toml`'s `[[modules]]`.
They run the CLI end to end over a synthetic article, since that is where a mis-read parameter
would show.

The suite blocks `subprocess.run` (conftest), and both the gate and the export shell out to git;
the tests that need it restore the real one through the `real_run` fixture, over a tmp tree that
is either a real repository or no repository at all.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import types
from pathlib import Path

import pytest

from conftest import run_cli
from linkage import config, release, zenodo
from linkage.prose import register


@pytest.fixture
def unblocked(monkeypatch, real_run):
    """The real `subprocess.run`, for the git the release gate reads tags with."""
    monkeypatch.setattr(subprocess, "run", real_run)
    return real_run


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


def commit(root: Path, message: str, date_iso: str) -> None:
    """A commit dated `date_iso`, so a tag on it has a deterministic `git log` date."""
    stamp = f"{date_iso}T12:00:00"
    env = {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True, text=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", message], cwd=root, check=True,
                   capture_output=True, text=True, env=env)


@pytest.fixture
def repo(tmp_path: Path, unblocked) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "CHANGELOG.md").write_text("# Changelog\n\n", encoding="utf-8")
    commit(root, "init", "2026-01-01")
    return root


def write_paper(root: Path, date_line: str, version_history: str | None = None,
                name: str = "paper") -> Path:
    paper = root / name
    paper.mkdir(exist_ok=True)
    vh = f"\n\\section*{{Version history}}\n{version_history}\n" if version_history else ""
    (paper / "main.tex").write_text(
        "\\documentclass{article}\n"
        f"\\date{{{date_line}}}\n"
        "\\begin{document}\n"
        "Body.\n"
        f"{vh}"
        "\\end{document}\n",
        encoding="utf-8")
    return paper


def faults_about(faults: list[str], *needles: str) -> list[str]:
    return [f for f in faults if any(n in f for n in needles)]


# ---- earlier_release_tag, first_release_line -------------------------------------------------

def test_earlier_release_tag_none_for_first_release(repo: Path) -> None:
    assert release.earlier_release_tag("v0.1", repo) is None


def test_earlier_release_tag_finds_lower_version_of_same_module(repo: Path) -> None:
    commit(repo, "cone-v0.1", "2026-09-20")
    git(repo, "tag", "cone-v0.1")
    commit(repo, "unrelated v9.9 of another module", "2026-09-21")
    git(repo, "tag", "v9.9")  # a *different* module's tag (no "cone-" prefix): must not match
    assert release.earlier_release_tag("cone-v0.2", repo) == "cone-v0.1"


def test_earlier_release_tag_reads_three_part_tags(repo: Path) -> None:
    """Paper I tags `v1.0.0`: a later `v1.1.0` must find it, or the rule 6 gate is skipped."""
    commit(repo, "v1.0.0", "2026-09-02")
    git(repo, "tag", "v1.0.0")
    assert release.earlier_release_tag("v1.1.0", repo) == "v1.0.0"
    assert release.earlier_release_tag("v1.1", repo) == "v1.0.0"
    assert release.earlier_release_tag("v1.0.0", repo) is None


def test_a_primed_declaration_is_found_and_not_confused_with_its_unprimed_twin() -> None:
    mods = {"Lib.A": "theorem foo' : True := trivial\n",
            "Lib.B": "theorem foo : True := trivial\n"}
    assert release.find_modules("Lib.foo'", mods) == ["Lib.A"]
    assert release.find_modules("Lib.foo", mods) == ["Lib.B"]


def test_first_release_line_reads_changelog_entry(repo: Path) -> None:
    (repo / "CHANGELOG.md").write_text(
        "# Changelog\n\n## cone-v0.1 — 2026-09-20 — first release of module B\n\ntext\n",
        encoding="utf-8")
    commit(repo, "cone-v0.1", "2026-09-20")
    git(repo, "tag", "cone-v0.1")
    assert release.first_release_line("cone-v0.1", repo) == ("v0.1", "September 20, 2026")


def test_first_release_line_falls_back_to_tag_date(repo: Path) -> None:
    # No changelog entry names cone-v0.1: the date must come from the tag's own commit date.
    commit(repo, "cone-v0.1", "2026-09-20")
    git(repo, "tag", "cone-v0.1")
    assert release.first_release_line("cone-v0.1", repo) == ("v0.1", "September 20, 2026")


# ---- the rule 6 gate: a first release is exempt ------------------------------------------------

def test_first_release_passes_without_first_release_naming_or_version_history(repo: Path) -> None:
    paper = write_paper(repo, "September 20, 2026 (v0.1)")
    faults = release.release_gate(paper, "v0.1", repo)
    assert not faults_about(faults, "first release", "Version history")


# ---- the rule 6 gate: a later release ----------------------------------------------------------

@pytest.fixture
def cone_first_release(repo: Path) -> Path:
    """cone-v0.1 exists as a changelog entry and a git tag; cone-v0.2 is being gated."""
    (repo / "CHANGELOG.md").write_text(
        "# Changelog\n\n## cone-v0.1 — 2026-09-20 — first release of module B\n\ntext\n",
        encoding="utf-8")
    commit(repo, "cone-v0.1", "2026-09-20")
    git(repo, "tag", "cone-v0.1")
    return repo


def test_later_version_fails_without_first_release_naming(cone_first_release: Path) -> None:
    root = cone_first_release
    paper = write_paper(root, "September 25, 2026 (v0.2)",
                        version_history="\\paragraph{v0.2 (2026-09-25).} Changes.")
    faults = release.release_gate(paper, "cone-v0.2", root)
    assert faults_about(faults, "first release's version")
    assert faults_about(faults, "first release's date")
    assert not faults_about(faults, "Version history")


def test_later_version_fails_without_version_history(cone_first_release: Path) -> None:
    root = cone_first_release
    paper = write_paper(
        root, "September 25, 2026 (v0.2), first released as v0.1, September 20, 2026")
    faults = release.release_gate(paper, "cone-v0.2", root)
    assert not faults_about(faults, "first release's version", "first release's date")
    assert faults_about(faults, "Version history")


def test_later_version_fails_when_version_history_has_no_entry_for_this_version(
        cone_first_release: Path) -> None:
    root = cone_first_release
    paper = write_paper(
        root, "September 25, 2026 (v0.2), first released as v0.1, September 20, 2026",
        version_history="\\paragraph{v0.1 (2026-09-20).} The first release.")
    assert faults_about(release.release_gate(paper, "cone-v0.2", root), "Version history")


def test_later_version_passes_with_both(cone_first_release: Path) -> None:
    root = cone_first_release
    paper = write_paper(
        root, "September 25, 2026 (v0.2), first released as v0.1, September 20, 2026",
        version_history="\\paragraph{v0.2 (2026-09-25).} Changes since v0.1.")
    faults = release.release_gate(paper, "cone-v0.2", root)
    assert not faults_about(faults, "first release", "Version history")


def test_commented_version_history_example_does_not_count(cone_first_release: Path) -> None:
    """The template's worked example is commented out; a real entry must be live text."""
    root = cone_first_release
    paper = write_paper(
        root, "September 25, 2026 (v0.2), first released as v0.1, September 20, 2026",
        version_history="% \\paragraph{v0.2 (2026-09-25).} Delete before filling in.")
    assert faults_about(release.release_gate(paper, "cone-v0.2", root), "Version history")


def test_draft_marked_date_skips_the_later_release_checks(cone_first_release: Path) -> None:
    """A still-draft date line is faulted on its own terms; the later-release checks would be
    noise on top of a date that has not been frozen at all yet."""
    root = cone_first_release
    paper = write_paper(root, "Working draft --- not yet released")
    faults = release.release_gate(paper, "cone-v0.2", root)
    assert faults_about(faults, "still reads")
    assert not faults_about(faults, "first release", "Version history")


def test_the_doi_must_be_printed_by_the_paper(cone_first_release: Path) -> None:
    root = cone_first_release
    paper = write_paper(root, "September 20, 2026 (v0.1)")
    assert faults_about(release.release_gate(paper, "v0.1", root, "10.5281/zenodo.1"),
                        "is not printed by")


# ---- the deposit sentence gate -----------------------------------------------------------------

DEPOSIT_SENTENCES = {"draft": "will be deposited as a verification export",
                     "release": "deposited with this version of the paper under the doi"}


def write_paper_with_body(root: Path, date_line: str, body: str, name: str = "paper") -> Path:
    paper = root / name
    paper.mkdir(exist_ok=True)
    (paper / "main.tex").write_text(
        "\\documentclass{article}\n"
        f"\\date{{{date_line}}}\n"
        "\\begin{document}\n"
        f"{body}\n"
        "\\end{document}\n",
        encoding="utf-8")
    return paper


def test_deposit_sentence_draft_phrase_faults_when_the_release_form_is_due(repo: Path) -> None:
    paper = write_paper_with_body(
        repo, "September 20, 2026 (v0.1)",
        "The export " + DEPOSIT_SENTENCES["draft"] + ", named on the first page.")
    faults = release.release_gate(paper, "v0.1", repo, deposit_sentences=DEPOSIT_SENTENCES)
    assert faults_about(faults, "draft deposit sentence")


def test_deposit_sentence_release_phrase_with_the_doi_is_clean(repo: Path) -> None:
    paper = write_paper_with_body(
        repo, "September 20, 2026 (v0.1)",
        "The verification export is " + DEPOSIT_SENTENCES["release"]
        + " 10.5281/zenodo.1 printed on the first page.")
    faults = release.release_gate(paper, "v0.1", repo, deposit_sentences=DEPOSIT_SENTENCES)
    assert not faults_about(faults, "deposit sentence")


def test_deposit_sentence_faults_when_neither_phrase_is_present(repo: Path) -> None:
    paper = write_paper_with_body(repo, "September 20, 2026 (v0.1)", "Nothing about a deposit.")
    faults = release.release_gate(paper, "v0.1", repo, deposit_sentences=DEPOSIT_SENTENCES)
    assert faults_about(faults, "release deposit sentence")


def test_a_module_without_deposit_sentences_is_unaffected(repo: Path) -> None:
    paper = write_paper_with_body(repo, "September 20, 2026 (v0.1)", "Nothing about a deposit.")
    assert not faults_about(release.release_gate(paper, "v0.1", repo), "deposit sentence")


# ---- the module table -------------------------------------------------------------------------

TOML = """\
slug = "test"

[paths]
blueprint = "blueprint/src/content.tex"
axioms    = "blueprint/AXIOMS.md"
macros    = "blueprint/src/macros.tex"
allowlist = "blueprint/render-allowlist.txt"
lean      = "Formalization"
paper     = ["paper", "paper-b"]
lean_packages = ["Shared"]

[release]
creators = [{ name = "Author, An", orcid = "0000-0000-0000-0000" }]
copyright = "2026 An Author"
keywords = []

[[modules]]
name     = "line"
chapters = ["02"]
paper    = "paper"
tag      = "v0.1"
roots    = ["Lib.Interfaces"]
headline = "Lib.main_theorem"
stem     = "an-article"
title    = "An article"
repo_url = "https://example.invalid/an-article"
records  = "records/line"
keywords = ["scale space"]
related  = ["10.5281/zenodo.1:continues"]

[[modules]]
name     = "cone"
chapters = ["03"]
paper    = "paper-b"
tag      = "cone-v0.1"
roots    = ["Lib.Interfaces"]
title    = "An article: module B"
repo_url = "https://example.invalid/an-article-cone"
records  = "records/cone"
"""


def build_article(root: Path) -> Path:
    """The smallest tree the export reads: two blueprint chapters, a Lean library with a
    tagged declaration and one it imports, two papers, a guard, a ledger, records."""
    (root / "blueprint" / "src" / "parts").mkdir(parents=True)
    (root / "linkage.toml").write_text(TOML, encoding="utf-8")
    (root / "blueprint" / "src" / "content.tex").write_text(
        "\\input{parts/02-first.tex}\n", encoding="utf-8")
    (root / "blueprint" / "src" / "macros.tex").write_text("", encoding="utf-8")
    (root / "blueprint" / "src" / "web.tex").write_text(
        "\\home{https://dev.invalid}\n\\github{https://dev.invalid/repo}\n"
        "\\dochome{https://dev.invalid/docs}\n", encoding="utf-8")
    (root / "blueprint" / "src" / "print.tex").write_text("", encoding="utf-8")
    (root / "blueprint" / "AXIOMS.md").write_text("# Ledger\n", encoding="utf-8")
    (root / "blueprint" / "render-allowlist.txt").write_text("emph\n", encoding="utf-8")
    (root / "blueprint" / "trust-boundary.txt").write_text("# names\nLib.iface\n",
                                                           encoding="utf-8")
    (root / "blueprint" / "src" / "parts" / "02-first.tex").write_text(
        "\\begin{theorem}\n  \\label{thm:main}\n  \\lean{Lib.main_theorem}\n  It holds.\n"
        "\\end{theorem}\n", encoding="utf-8")
    (root / "blueprint" / "src" / "parts" / "03-second.tex").write_text(
        "\\begin{theorem}\n  \\label{thm:later}\n  \\lean{Lib.later_theorem, Shared.elsewhere}\n"
        "  It also holds.\n\\end{theorem}\n", encoding="utf-8")
    form = root / "Formalization"
    (form / "Lib").mkdir(parents=True)
    (form / "Lib" / "Main.lean").write_text(
        "import Lib.Interfaces\ntheorem main_theorem : True := trivial\n", encoding="utf-8")
    (form / "Lib" / "Interfaces.lean").write_text("axiom iface : True\n", encoding="utf-8")
    (form / "Lib" / "Later.lean").write_text("theorem later_theorem : True := trivial\n",
                                             encoding="utf-8")
    (form / "Lib.lean").write_text(
        "import Lib.Main\nimport Lib.Interfaces\nimport Lib.Later\n", encoding="utf-8")
    (form / "lakefile.toml").write_text("name = \"lib\"\n", encoding="utf-8")
    (form / "lean-toolchain").write_text("leanprover/lean4:v4.21.0\n", encoding="utf-8")
    (form / "CIAxiomGuard.lean").write_text(
        "import Lib\n#print axioms Lib.main_theorem\n#print axioms Lib.later_theorem\n",
        encoding="utf-8")
    for name, title in (("paper", "An article"), ("paper-b", "Module B")):
        p = root / name
        p.mkdir()
        (p / "main.tex").write_text(
            "\\documentclass{article}\n\\date{Working draft --- not yet released}\n"
            "\\begin{document}\n\\begin{abstract}\nThe \\Matern{} kernel, in $L^2$.\n"
            "\\end{abstract}\n" + f"{title}.\n" + "\\end{document}\n", encoding="utf-8")
    (root / "records" / "line").mkdir(parents=True)
    (root / "records" / "line" / "PROCESS.md").write_text("# Process\n", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(
        "# Changelog\n\n## v0.1 — 2026-09-20 — the first release\n\nwhat changed\n",
        encoding="utf-8")
    return root


@pytest.fixture
def article_repo(tmp_path: Path) -> Path:
    return build_article(tmp_path / "art")


def test_a_module_is_read_from_the_config(article_repo: Path) -> None:
    cfg = config.load(article_repo)
    mod = cfg.module("cone")
    assert (mod.chapters, mod.paper, mod.tag) == (("03",), "paper-b", "cone-v0.1")
    assert mod.process_file() == "records/cone/PROCESS.md"
    assert mod.reviews_dir() == "records/cone/reviews"


def test_naming_no_module_where_there_are_several_is_an_error(article_repo: Path) -> None:
    cfg = config.load(article_repo)
    with pytest.raises(config.ConfigError) as e:
        cfg.module()
    assert "--module" in str(e.value)


def test_a_cited_tag_resolves_to_the_module_that_carries_its_prefix(article_repo: Path) -> None:
    cfg = config.load(article_repo)
    assert cfg.module_of_tag("cone-v0.2").name == "cone"
    assert cfg.module_of_tag("v0.3").name == "line"


def test_a_releases_table_holds_a_tags_own_parameters(tmp_path: Path) -> None:
    root = build_article(tmp_path / "art")
    root.joinpath("linkage.toml").write_text(
        TOML + "\n[modules.releases.\"cone-v0.1\"]\nchapters = [\"02\"]\n", encoding="utf-8")
    mod = config.load(root).module("cone")
    assert mod.parameters_at("cone-v0.1") == (("02",), "paper-b", ("Lib.Interfaces",))
    assert mod.parameters_at("cone-v0.2") == (("03",), "paper-b", ("Lib.Interfaces",))


def test_deposit_sentences_is_read_from_the_module_table(tmp_path: Path) -> None:
    root = build_article(tmp_path / "art")
    root.joinpath("linkage.toml").write_text(
        TOML + "\n[modules.deposit_sentences]\ndraft = \"will be\"\nrelease = \"was\"\n",
        encoding="utf-8")
    cfg = config.load(root)
    assert cfg.module("cone").deposit_sentences == {"draft": "will be", "release": "was"}
    assert cfg.module("line").deposit_sentences == {}


def test_deposit_sentences_must_set_both_phrases(tmp_path: Path) -> None:
    root = build_article(tmp_path / "art")
    root.joinpath("linkage.toml").write_text(
        TOML + "\n[modules.deposit_sentences]\ndraft = \"will be\"\n", encoding="utf-8")
    with pytest.raises(config.ConfigError) as e:
        config.load(root)
    assert "deposit_sentences" in str(e.value)


# ---- the export ---------------------------------------------------------------------------------

def test_dry_run_reports_the_closure_and_writes_the_index(article_repo: Path, unblocked) -> None:
    rc, out, _ = run_cli("--root", str(article_repo), "release", "export",
                         "--module", "line", "--dry-run")
    assert rc == 0
    assert "chapters 02, paper paper:" in out
    # `Lib.Main` holds the tagged declaration; `Lib.Interfaces` is a root and an import.
    assert "closure 2 of 3 modules" in out
    index = (article_repo / "Formalization" / "INDEX.md").read_text(encoding="utf-8")
    assert "| `thm:main` | `Lib.main_theorem` | `Lib.Main` |" in index
    # A declaration of a shared package is not in this tree, and is not reported as lost.
    assert "Shared.elsewhere" in index


def test_dry_run_leaves_a_crlf_index_byte_identical(article_repo: Path, unblocked) -> None:
    args = ("--root", str(article_repo), "release", "export", "--module", "line", "--dry-run")
    path = article_repo / "Formalization" / "INDEX.md"
    assert run_cli(*args)[0] == 0
    lf = path.read_bytes()
    assert b"\r" not in lf
    # a Windows checkout under core.autocrlf holds the same text with CRLF endings
    crlf = lf.replace(b"\n", b"\r\n")
    path.write_bytes(crlf)
    assert run_cli(*args)[0] == 0
    assert path.read_bytes() == crlf
    # an LF file stays LF
    path.write_bytes(lf)
    assert run_cli(*args)[0] == 0
    assert path.read_bytes() == lf


def test_dry_run_does_not_rewrite_a_crlf_index(article_repo: Path, unblocked) -> None:
    args = ("--root", str(article_repo), "release", "export", "--module", "line", "--dry-run")
    path = article_repo / "Formalization" / "INDEX.md"
    assert run_cli(*args)[0] == 0
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    os.utime(path, ns=(10**18, 10**18))
    assert run_cli(*args)[0] == 0
    assert path.stat().st_mtime_ns == 10**18


def test_a_real_export_ships_the_same_index_from_a_crlf_checkout(article_repo: Path, unblocked,
                                                                 tmp_path) -> None:
    def shipped(name: str, crlf: bool) -> bytes | None:
        src = article_repo / "Formalization" / "INDEX.md"
        if crlf and src.exists():
            src.write_bytes(src.read_bytes().replace(b"\n", b"\r\n"))
        out_dir = tmp_path / name
        rc, *_ = run_cli("--root", str(article_repo), "release", "export",
                         "--module", "line", "--draft", "--out", str(out_dir))
        assert rc == 0
        f = out_dir / "Formalization" / "INDEX.md"
        return f.read_bytes() if f.exists() else None

    lf = shipped("lf", False)
    crlf = shipped("crlf", True)
    assert crlf == lf
    assert crlf is None or b"\r" not in crlf


def test_a_build_that_is_not_a_release_is_refused_without_draft(article_repo: Path,
                                                                unblocked, tmp_path) -> None:
    rc, out, _ = run_cli("--root", str(article_repo), "release", "export",
                         "--module", "line", "--out", str(tmp_path / "export"))
    assert rc == 1
    assert "still reads" in out
    assert "nothing exported" in out
    assert not (tmp_path / "export").exists()


def test_the_export_is_written_from_the_module_table(article_repo: Path, unblocked,
                                                     tmp_path) -> None:
    out_dir = tmp_path / "export"
    rc, out, _ = run_cli("--root", str(article_repo), "release", "export",
                         "--module", "line", "--draft", "--out", str(out_dir))
    assert rc == 0
    assert (out_dir / "DRAFT").exists()                      # --draft, and the date is a draft
    # The module's chapters, and only those.
    assert (out_dir / "blueprint" / "src" / "parts" / "02-first.tex").exists()
    assert not (out_dir / "blueprint" / "src" / "parts" / "03-second.tex").exists()
    content = (out_dir / "blueprint" / "src" / "content.tex").read_text(encoding="utf-8")
    assert "\\setcounter{chapter}{1}" in content and "\\input{parts/02-first.tex}" in content
    # The module's repository URL, not the development's, in the generated web.tex.
    web = (out_dir / "blueprint" / "src" / "web.tex").read_text(encoding="utf-8")
    assert "https://example.invalid/an-article" in web and "dev.invalid" not in web
    # The closure, the library root restricted to it, and the guard.
    assert (out_dir / "Formalization" / "Lib" / "Main.lean").exists()
    assert not (out_dir / "Formalization" / "Lib" / "Later.lean").exists()
    root_lean = (out_dir / "Formalization" / "Lib.lean").read_text(encoding="utf-8")
    assert "import Lib.Main" in root_lean and "import Lib.Later" not in root_lean
    guard = (out_dir / "Formalization" / "CIAxiomGuard.lean").read_text(encoding="utf-8")
    assert "#print axioms Lib.main_theorem" in guard
    assert "#print axioms Lib.later_theorem" not in guard   # its module is not exported
    assert "2026 An Author" in guard
    # The records the module names, and the changelog entry for its tag.
    assert (out_dir / "notes" / "PROCESS.md").exists()
    assert "## v0.1" in (out_dir / "CHANGELOG.md").read_text(encoding="utf-8")
    assert (out_dir / "README.md").read_text(encoding="utf-8").startswith(
        "# An article — release v0.1")
    # `reserve` writes the state file at the export's root and `upload` a zip there; neither
    # belongs in the tagged tree or the public zip it makes (#31: both went in by hand once).
    gitignore = (out_dir / ".gitignore").read_text(encoding="utf-8")
    assert ".zenodo-deposition.json" in gitignore.splitlines()
    assert "*.zip" in gitignore.splitlines()


def test_the_deposit_metadata_comes_from_the_config(article_repo: Path, unblocked,
                                                    tmp_path) -> None:
    out_dir = tmp_path / "export"
    run_cli("--root", str(article_repo), "release", "export", "--module", "line", "--draft",
            "--out", str(out_dir))
    zen = json.loads((out_dir / ".zenodo.json").read_text(encoding="utf-8"))
    assert zen["title"] == "An article"
    assert zen["version"] == "0.1"
    assert zen["creators"] == [{"name": "Author, An", "orcid": "0000-0000-0000-0000"}]
    assert zen["keywords"] == ["scale space"]
    assert {"identifier": "10.5281/zenodo.1", "relation": "continues",
            "scheme": "doi"} in zen["related_identifiers"]
    assert {"identifier": "https://example.invalid/an-article", "relation": "isSupplementedBy",
            "scheme": "url"} in zen["related_identifiers"]
    cff = (out_dir / "CITATION.cff").read_text(encoding="utf-8")
    assert "family-names: Author" in cff and "given-names: An" in cff
    assert "repository-code: \"https://example.invalid/an-article\"" in cff


def test_a_module_specific_macro_is_expanded_in_the_abstract(article_repo: Path) -> None:
    cfg = config.load(article_repo)
    plain = release.plain_abstract(article_repo / "paper", {"Matern": "Matérn"})
    assert plain == "The Matérn kernel, in L^2."
    assert cfg.module("line").abstract_macros == {}     # not configured here: the macro drops
    assert release.plain_abstract(article_repo / "paper") == "The kernel, in L^2."


def test_the_export_needs_a_module_table(tmp_path: Path, unblocked) -> None:
    root = build_article(tmp_path / "art")
    root.joinpath("linkage.toml").write_text(
        root.joinpath("linkage.toml").read_text(encoding="utf-8").split("[[modules]]")[0],
        encoding="utf-8")
    rc, _, err = run_cli("--root", str(root), "release", "export", "--dry-run")
    assert rc == 2
    assert "no `[[modules]]` table" in err


# ---- the axiom check: a block holding several declarations ------------------------------------

MULTI_AXIOM_TEX = """\
\\documentclass{article}
\\date{September 20, 2026 (v0.1)}
\\begin{document}
\\begin{verbatim}
'Lib.main_theorem' depends on axioms: [propext, Classical.choice]
'Lib.second_theorem' depends on axioms: [propext]
'Lib.third_theorem' depends on axioms: [propext, Quot.sound]
\\end{verbatim}
\\end{document}
"""


def test_paper_axiom_lines_reads_every_declaration_of_a_shared_verbatim_block(
        tmp_path: Path) -> None:
    paper = tmp_path / "paper"
    paper.mkdir()
    (paper / "main.tex").write_text(MULTI_AXIOM_TEX, encoding="utf-8")
    lines = release.paper_axiom_lines(paper)
    assert set(lines) == {"Lib.main_theorem", "Lib.second_theorem", "Lib.third_theorem"}
    assert lines["Lib.main_theorem"] == \
        "'Lib.main_theorem' depends on axioms: [propext, Classical.choice]"


def test_axiom_mismatches_is_empty_when_every_line_of_a_multi_declaration_block_matches() -> None:
    """The bug this replaces: a whole-block comparison reported MISMATCH for every line in a
    block of four, even though each individually matched the guard."""
    want = {
        "Lib.main_theorem": "'Lib.main_theorem' depends on axioms: [propext, Classical.choice]",
        "Lib.second_theorem": "'Lib.second_theorem' depends on axioms: [propext]",
        "Lib.third_theorem": "'Lib.third_theorem' depends on axioms: [propext, Quot.sound]",
    }
    got = dict(want)  # the guard's stdout agrees with every line
    assert release.axiom_mismatches(want, got) == []


def test_axiom_mismatches_reports_only_the_names_that_actually_differ() -> None:
    want = {"Lib.a": "'Lib.a' depends on axioms: [propext]",
           "Lib.b": "'Lib.b' depends on axioms: [propext]"}
    got = {"Lib.a": "'Lib.a' depends on axioms: [propext]",
          "Lib.b": "'Lib.b' depends on axioms: [propext, Classical.choice]"}
    mismatches = release.axiom_mismatches(want, got)
    assert len(mismatches) == 1 and "Lib.b" in mismatches[0]


def test_axiom_mismatches_reports_a_name_the_guard_does_not_print() -> None:
    """A real failure, not weakened by the fix: a printed name the guard's output lacks."""
    want = {"Lib.a": "'Lib.a' depends on axioms: [propext]"}
    assert release.axiom_mismatches(want, {}) == \
        [" Lib.a: printed by the paper, not by the guard"]


# ---- guard-check: an axioms.txt made elsewhere ------------------------------------------------

def guard_export(tmp_path: Path, axioms: str, boundary: str = "# names\nLib.iface\n") -> Path:
    exp = tmp_path / "export"
    (exp / "paper").mkdir(parents=True)
    (exp / "blueprint").mkdir()
    (exp / "paper" / "main.tex").write_text(MULTI_AXIOM_TEX, encoding="utf-8")
    (exp / "blueprint" / "trust-boundary.txt").write_text(boundary, encoding="utf-8")
    (exp / "axioms.txt").write_text(axioms, encoding="utf-8")
    return exp


def guard_text(paper: Path) -> str:
    return "\n".join(release.paper_axiom_lines(paper).values()) + "\n"


def test_guard_check_passes_when_the_guard_matches_the_paper(tmp_path: Path, capsys) -> None:
    paper = tmp_path / "p"
    paper.mkdir()
    (paper / "main.tex").write_text(MULTI_AXIOM_TEX, encoding="utf-8")
    exp = guard_export(tmp_path, guard_text(paper))
    assert release.guard_check(exp) == 0
    assert "paper block matches the guard" in capsys.readouterr().out


def test_guard_check_names_the_declaration_that_differs(tmp_path: Path, capsys) -> None:
    paper = tmp_path / "p"
    paper.mkdir()
    (paper / "main.tex").write_text(MULTI_AXIOM_TEX, encoding="utf-8")
    text = guard_text(paper).replace(
        "'Lib.second_theorem' depends on axioms: [propext]",
        "'Lib.second_theorem' depends on axioms: [propext, Classical.choice]")
    assert text != guard_text(paper)
    assert release.guard_check(guard_export(tmp_path, text)) == 1
    out = capsys.readouterr().out
    assert "MISMATCH" in out and "Lib.second_theorem" in out and "Lib.main_theorem" not in out


def test_guard_check_reports_a_declaration_missing_from_the_guard(tmp_path: Path, capsys) -> None:
    paper = tmp_path / "p"
    paper.mkdir()
    (paper / "main.tex").write_text(MULTI_AXIOM_TEX, encoding="utf-8")
    text = "\n".join(ln for ln in guard_text(paper).splitlines()
                     if "third_theorem" not in ln) + "\n"
    assert release.guard_check(guard_export(tmp_path, text)) == 1
    assert "Lib.third_theorem: printed by the paper, not by the guard" in capsys.readouterr().out


def test_guard_check_refuses_an_axiom_outside_the_trust_boundary(tmp_path: Path, capsys) -> None:
    text = "'Lib.a' depends on axioms: [propext, Lib.iface, Lib.sneaky]\n"
    assert release.guard_check(guard_export(tmp_path, text)) == 1
    out = capsys.readouterr().out
    assert "Lib.a" in out and "Lib.sneaky" in out and "Lib.iface," not in out


def test_guard_check_needs_an_axioms_file_with_lines(tmp_path: Path, capsys) -> None:
    assert release.guard_check(guard_export(tmp_path, "error: nothing\n")) == 2


def test_guard_check_fails_when_the_paper_prints_no_axioms_block(tmp_path: Path, capsys) -> None:
    exp = guard_export(tmp_path, "'Lib.a' depends on axioms: [propext]\n")
    (exp / "paper" / "main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    assert release.guard_check(exp) == 2
    assert "the paper prints no #print axioms block" in capsys.readouterr().out


# ---- the deposit date: the changelog entry, not the export's run date -------------------------

def test_deposit_date_is_read_from_the_changelog_entry(tmp_path: Path) -> None:
    root = tmp_path / "art"
    root.mkdir()
    (root / "CHANGELOG.md").write_text(
        "# Changelog\n\n## v0.1 — 2026-09-29 — first release\n\ntext\n", encoding="utf-8")
    assert release.changelog_date(root / "CHANGELOG.md", "v0.1") == "2026-09-29"


def test_deposit_date_is_none_without_a_matching_changelog_heading(tmp_path: Path) -> None:
    root = tmp_path / "art"
    root.mkdir()
    (root / "CHANGELOG.md").write_text("# Changelog\n\nno heading here\n", encoding="utf-8")
    assert release.changelog_date(root / "CHANGELOG.md", "v0.1") is None


def test_citation_files_date_comes_from_the_changelog_not_run_date(article_repo: Path, unblocked,
                                                                   tmp_path) -> None:
    """Module C's gap: the export's run date and the changelog's release date can differ when a
    release is exported the evening before its date line."""
    (article_repo / "CHANGELOG.md").write_text(
        "# Changelog\n\n## v0.1 — 2026-09-29 — the first release\n\nwhat changed\n",
        encoding="utf-8")
    out_dir = tmp_path / "export"
    run_cli("--root", str(article_repo), "release", "export", "--module", "line", "--draft",
            "--out", str(out_dir))
    zen = json.loads((out_dir / ".zenodo.json").read_text(encoding="utf-8"))
    assert zen["publication_date"] == "2026-09-29"
    cff = (out_dir / "CITATION.cff").read_text(encoding="utf-8")
    assert "date-released: 2026-09-29" in cff


def test_citation_files_date_flag_overrides_the_changelog(article_repo: Path, unblocked,
                                                           tmp_path) -> None:
    out_dir = tmp_path / "export"
    run_cli("--root", str(article_repo), "release", "export", "--module", "line", "--draft",
            "--date", "2026-10-01", "--out", str(out_dir))
    zen = json.loads((out_dir / ".zenodo.json").read_text(encoding="utf-8"))
    assert zen["publication_date"] == "2026-10-01"


# ---- the exported reviews: recursive, and an extra-notes route for non-round-plan files -------

def test_reviews_are_exported_recursively(article_repo: Path, unblocked, tmp_path) -> None:
    reviews = article_repo / "records" / "line" / "reviews"
    (reviews / "repro").mkdir(parents=True)
    (reviews / "round1.md").write_text("A review.\n", encoding="utf-8")
    (reviews / "repro" / "check.py").write_text("print('ok')\n", encoding="utf-8")
    out_dir = tmp_path / "export"
    run_cli("--root", str(article_repo), "release", "export", "--module", "line", "--draft",
            "--out", str(out_dir))
    assert (out_dir / "notes" / "reviews" / "round1.md").exists()
    assert (out_dir / "notes" / "reviews" / "repro" / "check.py").read_text(
        encoding="utf-8") == "print('ok')\n"


def test_reviews_redact_local_paths_wherever_they_are_in_the_tree(article_repo: Path, unblocked,
                                                                   tmp_path) -> None:
    reviews = article_repo / "records" / "line" / "reviews"
    (reviews / "sub").mkdir(parents=True)
    (reviews / "sub" / "note.md").write_text(
        "See `C:\\Users\\author\\dev\\article-kit\\paper`.\n", encoding="utf-8")
    out_dir = tmp_path / "export"
    rc, out, _ = run_cli("--root", str(article_repo), "release", "export", "--module", "line",
                         "--draft", "--out", str(out_dir))
    assert rc == 0
    text = (out_dir / "notes" / "reviews" / "sub" / "note.md").read_text(encoding="utf-8")
    assert "<local path>" in text and "C:\\Users" not in text
    assert "reviews: 1 local path(s) replaced" in out


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   cwd=cwd, check=True, capture_output=True)


def test_copy_notes_tree_leaves_out_an_untracked_file_and_names_it(tmp_path: Path, monkeypatch,
                                                                   real_run) -> None:
    monkeypatch.setattr(subprocess, "run", real_run)
    src = tmp_path / "repo" / "reviews"
    src.mkdir(parents=True)
    (src / "round1.md").write_text("Tracked.\n", encoding="utf-8")
    (src / "paper.pdf").write_bytes(b"%PDF")
    _git(src.parent, "init", "-q")
    _git(src.parent, "add", "-f", "reviews/round1.md", "reviews/paper.pdf")
    _git(src.parent, "commit", "-q", "-m", "x")
    (src / "paste.txt").write_text("raw output\n", encoding="utf-8")
    (src / "build-source.zip").write_bytes(b"PK")
    warned: list[str] = []
    dst = tmp_path / "out"
    release.copy_notes_tree(src, dst, warn=warned.append)
    assert sorted(p.name for p in dst.iterdir()) == ["round1.md"]   # no paste, no zip, no PDF
    assert (dst / "round1.md").read_text(encoding="utf-8") == "Tracked.\n"
    assert len(warned) == 2
    assert any("paste.txt" in w for w in warned) and any("build-source.zip" in w for w in warned)


def test_copy_notes_tree_outside_a_git_checkout_copies_every_file(tmp_path: Path, monkeypatch,
                                                                  real_run) -> None:
    monkeypatch.setattr(subprocess, "run", real_run)
    src = tmp_path / "plain"
    src.mkdir()
    (src / "a.md").write_text("A.\n", encoding="utf-8")
    (src / "b.pdf").write_bytes(b"%PDF")
    warned: list[str] = []
    release.copy_notes_tree(src, tmp_path / "out", warn=warned.append)
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["a.md"] and not warned


def test_extra_notes_are_exported_from_the_cli_flag(article_repo: Path, unblocked,
                                                     tmp_path) -> None:
    triage = article_repo / "records" / "line" / "TRIAGE.md"
    triage.write_text("A triage note.\n", encoding="utf-8")
    out_dir = tmp_path / "export"
    run_cli("--root", str(article_repo), "release", "export", "--module", "line", "--draft",
            "--extra-notes", "records/line/TRIAGE.md", "--out", str(out_dir))
    assert (out_dir / "notes" / "TRIAGE.md").read_text(encoding="utf-8") == "A triage note.\n"


def test_extra_notes_are_read_from_the_module_table(tmp_path: Path, unblocked) -> None:
    root = build_article(tmp_path / "art")
    (root / "records" / "line" / "TRIAGE.md").write_text("A triage note.\n", encoding="utf-8")
    # extra_notes is a module field, not a repository-wide one: add it to the `line` table.
    toml_text = TOML.replace(
        'records  = "records/line"\n',
        'records  = "records/line"\nextra_notes = ["records/line/TRIAGE.md"]\n')
    (root / "linkage.toml").write_text(toml_text, encoding="utf-8")
    mod = config.load(root).module("line")
    assert mod.extra_notes == ("records/line/TRIAGE.md",)
    out_dir = tmp_path / "export"
    run_cli("--root", str(root), "release", "export", "--module", "line", "--draft",
            "--out", str(out_dir))
    assert (out_dir / "notes" / "TRIAGE.md").read_text(encoding="utf-8") == "A triage note.\n"


# ---- the register counts -------------------------------------------------------------------

REGISTER_TEX = """\
Some prose --- with an em-dash; and a semicolon.

% shared with blueprint thm:main
\\begin{theorem}
  A shared statement --- not ours to edit; really.
\\end{theorem}

\\begin{proof}
  A proof --- of record; here.
\\end{proof}

More prose $a; b$ and \\cite{key; other}.
"""


def test_the_zones_are_counted_apart(tmp_path: Path) -> None:
    f = tmp_path / "01-intro.tex"
    f.write_text(REGISTER_TEX, encoding="utf-8")
    counts, _ = register.analyse(f)
    assert counts["prose"][:2] == (1, 1)         # math and cite keys are stripped first
    assert counts["statement"][:2] == (1, 1)
    assert counts["proof"][:2] == (1, 1)


@pytest.mark.parametrize("text", [
    "Burt and Adelson ask it to be separable.",
    "The paper asks it to be separable.",
    "Covariance under every dilation asks more than a pyramid needs.",
    "Axiom (A8), asked at one dilation, suffices.",
    "Burt and Adelson ask $w$ to be symmetric.",
    "The definition asks\nthat the mask be normalized.",
    "optional property, and asks (I4) at one dilation.",
    "It asks (A8) at one dilation.",
    # the four requirements among the genre baseline's fifteen (prose-baseline.json)
    "Thus this multilocal method asks for rather sophisticated geometrical",
    "Now we have seen that the properties asked to the scale-",
    "then some images ask for a reverse heat equation.",
    "Then, we shall ask that the\nanalysis commutes with such a rescaling",
])
def test_an_ask_of_a_requirement_is_counted(text: str) -> None:
    assert len(register.asks(text.splitlines())) == 1, text


@pytest.mark.parametrize("text", [
    "This section asks which stencils give a pyramid.",
    "It asks whether the ladder closes.",
    "One then asks how fast the error decays.",
    "The paper asks two questions.",
    "This is the question it asks.",
    "The reader may ask about the boundary.",
    # the eleven questions and requests among the genre baseline's fifteen
    "Most persons experience no difficulties when asked\nto point out \"the same\" features",
    "Therefore one may ask: Is there a way to deter-",
    "it may also be highly relevant to ask if, for ex-",
    "and to ask\nwhen do we have",
    "We ask all observers\nto report the time of occurrence",
    "One might ask oneself whether they are really",
    "we ask ourselves which principle",
    "The authors ask themselves\nwhether this connection can be made",
    "The authors ask themselves in relation to these ap-",
    "The authors ask themselves\nwhether such a remapping is really necessary",
    "Again the authors ask why one should",
])
def test_the_question_sense_of_ask_is_not_counted(text: str) -> None:
    assert register.asks(text.splitlines()) == [], text


def test_asks_are_counted_by_zone_and_located(tmp_path: Path) -> None:
    f = tmp_path / "01-intro.tex"
    f.write_text("Burt and Adelson ask it to be separable.\n\n"
                 "This section asks which stencils give a pyramid.\n\n"
                 "\\begin{proof}\n  (A8), asked at one dilation, gives it.\n\\end{proof}\n",
                 encoding="utf-8")
    counts, _ = register.analyse(f)
    assert counts["prose"][3] == 1 and counts["proof"][3] == 1
    out = "\n".join(register.report([f], show_asks=True))
    assert "ask at 01-intro.tex:1 (prose)" in out and "ask at 01-intro.tex:6 (proof)" in out


@pytest.mark.parametrize("text, form", [
    # the pyramid paper's introduction and its first theory section (Paper VI, pass 6)
    ("covariance at the one ratio $q$. It asks two questions. What does covariance under one ratio "
     "allow\nin $\\RR^d$, and what singles out a member? And which masks on a grid are the steps?",
     "questions"),
    ("This section says what that axiom gives. Three\nresults carry it. The dilations form a group.",
     "count"),
    ("Two questions remain: what does the mask allow, and why?", "questions"),
    ("The paper raises three points.\nIs the ladder closed?", "questions"),
    ("Four results carry the section.", "count"),
    ("There are two facts.", "count"),
    ("Three steps follow:\n\nThe first is the grid.", "count"),       # no list after it
])
def test_an_announced_enumeration_is_located_with_its_form(text: str, form: str) -> None:
    assert [h[3] for h in register.enumerations(text.splitlines())] == [form], text


@pytest.mark.parametrize("text", [
    "The answers come in that order. The families form three nested strata.",
    "The three senses answer different questions. Sense (i) is a property.",
    "It answers the two questions of Section 1. The first is about grids.",
    "Two examples show the strata apart. The first is strictly in stratum 1.",
    "These three results carry the proof of Theorem 2.",
    "The paper asks two questions.\n\nWhat does it find?",          # a new paragraph
    "Is the ladder closed? Two questions follow from it, and both are answered here.",
    "Three steps follow:\n\\begin{enumerate}\n\\item First.\n\\end{enumerate}",   # a list
    "Three steps follow:\n\n\\begin{itemize}\n\\item First.\n\\end{itemize}",
])
def test_a_motivated_count_is_not_an_enumeration(text: str) -> None:
    assert register.enumerations(text.splitlines()) == [], text


def test_enumerations_are_counted_by_zone_and_located(tmp_path: Path) -> None:
    f = tmp_path / "03-pyramid.tex"
    f.write_text("\\section{A pyramid}\n\nThis section says what the axiom gives. Four results\n"
                 "carry it.\n\n\\begin{proof}\n  Three consequences follow. First, it is.\n"
                 "\\end{proof}\n", encoding="utf-8")
    counts, _ = register.analyse(f)
    assert counts["prose"][4] == 1 and counts["proof"][4] == 1
    out = "\n".join(register.report([f], show_enumerations=True))
    assert "enumeration at 03-pyramid.tex:3 (prose, count)  Four results carry it." in out
    assert "enumeration at 03-pyramid.tex:7 (proof, count)" in out
    assert "recurring counts in 03-pyramid.tex: 2 (TALLY: density)" in out


def test_one_bare_count_is_not_a_recurrence_and_questions_do_not_add_to_one(
        tmp_path: Path) -> None:
    """A count is not wrong in itself (WRITING.md § 5): one bare count in a section is located,
    not reported as a pattern, and the question form, flagged on its own, is not added in."""
    f = tmp_path / "01-introduction.tex"
    f.write_text("It asks two questions. What does it allow? And why?\n\n"
                 "Three results carry it.\n", encoding="utf-8")
    hits = register.enumerations(f.read_text(encoding="utf-8").splitlines())
    assert [h[3] for h in hits] == ["questions", "count"] and not register.recurring(hits)
    assert "recurring counts" not in "\n".join(register.report([f], show_enumerations=True))


STRATA_IN_PROSE = """\
Covariance sorts the families into three nested \\emph{strata}. A family is in
\\emph{stratum~3} if it is covariant under every dilation, and it is \\emph{not} isotropic.

% shared with blueprint thm:lattice-strata
\\begin{theorem}[the three strata]
\\label{thm:lattice-strata}
  Each stratum is described by its exponent.
\\end{theorem}

\\begin{proposition}[a family strictly in stratum 1]
\\label{prop:one}
  It is not isotropic.
\\end{proposition}
"""

STRATA_LATER = """\
\\begin{lemma}[the reduction keeps the stratum]
\\label{lem:reduction}
  The marginal is not isotropic.
\\end{lemma}
"""


def test_a_class_defined_in_prose_and_used_by_three_statements_is_located(tmp_path: Path) -> None:
    a, b = tmp_path / "03-pyramid.tex", tmp_path / "04-line.tex"
    a.write_text(STRATA_IN_PROSE, encoding="utf-8")
    b.write_text(STRATA_LATER, encoding="utf-8")
    hits = register.prose_terms([a, b])
    # "strata" and "stratum~3" are one term; "\emph{not}" is emphasis, not a term
    assert [(f.name, i, t, uses) for f, i, t, uses in hits] == [
        ("03-pyramid.tex", 1, "strata", ["thm:lattice-strata", "prop:one", "lem:reduction"])]
    out = "\n".join(register.report([a, b], show_terms=True))
    assert "term in prose at 03-pyramid.tex:1  'strata', used in 3 later statements" in out


def test_a_term_with_a_numbered_definition_or_few_uses_is_not_located(tmp_path: Path) -> None:
    a, b = tmp_path / "03-pyramid.tex", tmp_path / "04-line.tex"
    a.write_text(STRATA_IN_PROSE, encoding="utf-8")
    b.write_text(STRATA_LATER, encoding="utf-8")
    assert register.prose_terms([a]) == []                 # two later statements only
    # three lemmas before the term and two statements after it: the earlier ones do not count
    assert register.prose_terms([b, b, b, a]) == []
    d = tmp_path / "02-defs.tex"
    d.write_text("\\begin{definition}\\label{def:strata}\n  The \\emph{strata} are the classes."
                 "\n\\end{definition}\n", encoding="utf-8")
    assert register.prose_terms([d, a, b]) == []           # a numbered definition has it
    c = tmp_path / "01-intro.tex"
    c.write_text("\\begin{itemize}\n\\item \\emph{The strata} (Section 3).\n\\end{itemize}\n",
                 encoding="utf-8")
    assert register.prose_terms([c, b, b, b]) == []        # a list heading defines nothing


def test_register_counts_the_modules_paper_by_default(article_repo: Path) -> None:
    (article_repo / "paper" / "01-intro.tex").write_text(REGISTER_TEX, encoding="utf-8")
    rc, out, _ = run_cli("--root", str(article_repo), "prose", "register", "--module", "line")
    assert rc == 0
    assert "01-intro.tex" in out and "main.tex" not in out    # main.tex is preamble, not prose
    assert "TOTAL" in out


def test_a_shared_namespace_is_not_looked_for_in_this_tree(article_repo: Path) -> None:
    """`ScaleSpaceCore` declares `ScaleSpace.*`: the package's name and its namespace need not
    agree, so a tag naming a shared declaration must not be resolved to a local module that
    happens to define the same short name."""
    mods = {"Lib.Later": "theorem elsewhere : True := trivial\n"}
    assert release.find_modules("Shared.elsewhere", mods, ("Lib",), ("Shared",)) == []
    assert release.find_modules("Lib.elsewhere", mods, ("Lib",), ("Shared",)) == ["Lib.Later"]
    # The default is the package list, and `paths.shared_namespaces` overrides it.
    assert config.load(article_repo).shared_namespaces == ("Shared",)


# ---- the Zenodo steps (no network: the state file and the gate) ---------------------------------

def test_a_step_without_a_reserved_draft_says_to_reserve_first(tmp_path: Path) -> None:
    rc, _, err = run_cli("release", "zenodo", "status", "--export", str(tmp_path))
    assert rc == 2
    assert "reserve" in err


def test_the_deposit_gate_refuses_a_draft_export(tmp_path: Path) -> None:
    (tmp_path / "DRAFT").write_text("not a release\n", encoding="utf-8")
    faults = zenodo.deposit_gate(tmp_path, {"doi": "10.5281/zenodo.1", "sandbox": False}, [])
    assert faults and "DRAFT file" in faults[0]


def test_the_deposit_gate_passes_an_export_with_no_pdf_to_read(tmp_path: Path) -> None:
    assert zenodo.deposit_gate(tmp_path, {"doi": "10.5281/zenodo.1", "sandbox": False}, []) == []


# ---- zenodo: the draft page and the default preview -------------------------------------------

def test_the_draft_page_is_the_uploads_page() -> None:
    assert zenodo.draft_page({"sandbox": True, "id": 7}) == "https://sandbox.zenodo.org/uploads/7"
    assert zenodo.draft_page({"sandbox": False, "id": 7}) == "https://zenodo.org/uploads/7"


def test_the_default_preview_writes_the_draft_back_whole(monkeypatch) -> None:
    """Only `files` changes: `pids` (the reserved DOI) and the metadata go back as read."""
    draft = {"id": "7", "links": {}, "access": {"record": "public"}, "metadata": {"title": "T"},
             "pids": {"doi": {"identifier": "10.5281/zenodo.7"}},
             "files": {"enabled": True, "entries": {}}}
    draft["metadata"] = {"title": "T", "creators": [{"person_or_org": {"name": "F, D"}}],
                         "resource_type": {"id": "publication-preprint"}}
    calls = []

    def fake(method, url, tok, data=None, **kw):
        calls.append((method, url, data, kw))
        return draft if method == "GET" else {}

    monkeypatch.setattr(zenodo, "call", fake)
    zenodo.set_default_preview({"sandbox": True, "id": 7}, "tok", "paper-v1.1.0.pdf")
    (m1, u1, _, k1), (m2, u2, body, k2) = calls
    assert (m1, m2) == ("GET", "PUT")
    # Plain JSON gets the legacy serialization, whose fields RDM drops on the way back in.
    assert k1["accept"] == zenodo.RDM
    # ...but the write is labelled plain JSON: the endpoint answers 415 to its own media type.
    assert k2.get("ctype", "application/json") == "application/json"
    assert u1 == u2 == "https://sandbox.zenodo.org/api/records/7/draft"
    assert body["files"] == {"enabled": True, "default_preview": "paper-v1.1.0.pdf"}
    assert body["pids"] == draft["pids"] and body["metadata"] == draft["metadata"]
    assert "links" not in body and "id" not in body


# ---- the export's lakefile and the source zip's name -------------------------------------------

def test_default_targets_keep_only_the_exported_libraries() -> None:
    """Paper I's export carries no skeleton module; a `Skeleton` default target failed its build."""
    lf = '# c\ndefaultTargets = ["Hemigroup", "Skeleton"]\n\n[[lean_lib]]\nname = "Skeleton"\n'
    out = release.trim_default_targets(lf, {"Hemigroup"})
    assert 'defaultTargets = ["Hemigroup"]' in out
    assert '[[lean_lib]]\nname = "Skeleton"' in out           # the table stays
    both = release.trim_default_targets(lf, {"Hemigroup", "Skeleton"})
    assert 'defaultTargets = ["Hemigroup", "Skeleton"]' in both


def test_the_source_zip_is_named_after_the_pdf(tmp_path: Path) -> None:
    export = tmp_path / "paper-export"
    pdf = export / "hemigroup-kernels-v1.1.0.pdf"
    assert zenodo.zip_stem(pdf, "v1.1.0", export) == "hemigroup-kernels-v1.1.0"
    assert zenodo.zip_stem(export / "main.pdf", "v1.1.0", export) == "paper-export-v1.1.0"


def test_a_draft_read_without_creators_is_not_written_back(monkeypatch) -> None:
    """Paper I's v1.1.0 draft lost its DOI, type, creators and keywords to a write-back of a
    legacy-format read; a draft that reads without them must be refused, not written."""
    legacy = {"metadata": {"title": "T", "creators": [{"name": "F, D"}],
                           "upload_type": "publication"}, "doi": "10.5281/zenodo.7"}
    puts = []

    def fake(method, url, tok, data=None, **kw):
        if method == "PUT":
            puts.append(data)
        return legacy

    monkeypatch.setattr(zenodo, "call", fake)
    with pytest.raises(zenodo.ZenodoError, match="not writing it back"):
        zenodo.set_default_preview({"sandbox": False, "id": 7}, "tok", "p.pdf")
    assert puts == []


def test_metadata_restores_a_pids_doi_the_legacy_put_left_empty(monkeypatch) -> None:
    """#28's `metadata` step set `prereserve_doi` (legacy) but not `pids.doi` (records API), so
    `preview`'s guard still refused a draft the legacy write hadn't reached."""
    calls = []

    def fake(method, url, tok, data=None, **kw):
        calls.append((method, url, kw))
        if method == "GET":
            return {"pids": {}}
        return {"pids": {"doi": {"identifier": "10.5281/zenodo.7"}}}

    monkeypatch.setattr(zenodo, "call", fake)
    zenodo.restore_doi(Path("."), {"sandbox": True, "id": 7, "doi": "10.5281/zenodo.7"}, "tok")
    (m1, u1, k1), (m2, u2, k2) = calls
    assert (m1, u1) == ("GET", "https://sandbox.zenodo.org/api/records/7/draft")
    assert k1["accept"] == zenodo.RDM
    assert (m2, u2) == ("POST", "https://sandbox.zenodo.org/api/records/7/draft/pids/doi")


def test_metadata_leaves_a_present_pids_doi_alone(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(zenodo, "call", lambda method, *a, **kw: calls.append(method) or
                        {"pids": {"doi": {"identifier": "10.5281/zenodo.7"}}})
    zenodo.restore_doi(Path("."), {"sandbox": True, "id": 7, "doi": "10.5281/zenodo.7"}, "tok")
    assert calls == ["GET"]


def test_metadata_refuses_a_restored_doi_that_differs_from_the_state(monkeypatch) -> None:
    """The PDF already prints the reserved DOI; a different one from the API is not written."""
    def fake(method, url, tok, data=None, **kw):
        if method == "GET":
            return {"pids": {}}
        return {"pids": {"doi": {"identifier": "10.5281/zenodo.99"}}}

    monkeypatch.setattr(zenodo, "call", fake)
    with pytest.raises(zenodo.ZenodoError, match="not writing further"):
        zenodo.restore_doi(Path("."), {"sandbox": True, "id": 7, "doi": "10.5281/zenodo.7"}, "tok")


def test_metadata_refuses_a_present_doi_that_differs_from_the_state(monkeypatch) -> None:
    monkeypatch.setattr(zenodo, "call", lambda method, *a, **kw:
                        {"pids": {"doi": {"identifier": "10.5281/zenodo.99"}}})
    with pytest.raises(zenodo.ZenodoError, match="not writing further"):
        zenodo.restore_doi(Path("."), {"sandbox": True, "id": 7, "doi": "10.5281/zenodo.7"}, "tok")


def test_publish_refuses_a_draft_missing_what_a_deposit_carries() -> None:
    ok = {"metadata": {"title": "T", "creators": [{"name": "F, D"}], "upload_type": "publication",
                       "prereserve_doi": {"doi": "10.5281/zenodo.7"}}}
    assert zenodo.metadata_missing(ok, "10.5281/zenodo.7") == []
    emptied = {"metadata": {"title": "T"}}
    assert zenodo.metadata_missing(emptied, "10.5281/zenodo.7") == [
        "creators", "resource type", "reserved DOI 10.5281/zenodo.7"]


# ---- a supplement, and what Paper VII's first export found (Q-0451) ----------------------------

def test_a_supplement_is_read_from_the_module_table(tmp_path: Path) -> None:
    root = build_article(tmp_path / "art")
    assert config.load(root).module("line").supplement is None
    toml = (root / "linkage.toml").read_text(encoding="utf-8")
    (root / "linkage.toml").write_text(
        toml.replace('stem     = "an-article"', 'stem     = "an-article"\nsupplement = "supplement"'),
        encoding="utf-8")
    assert config.load(root).module("line").supplement == "supplement"


def test_the_gate_reads_the_supplement_as_it_reads_the_paper(repo: Path) -> None:
    paper = write_paper(repo, "\\date{September 30, 2026 (v0.1)}")
    quiet = release.release_gate(paper, "v0.1", repo)
    assert not faults_about(quiet, "supplement")              # no supplement named: not looked for
    faults = release.release_gate(paper, "v0.1", repo, supplement="supplement")
    assert faults_about(faults, "supplement.pdf does not exist")


def test_the_export_carries_the_supplement_beside_the_paper(tmp_path: Path, unblocked) -> None:
    root = build_article(tmp_path / "art")
    toml = (root / "linkage.toml").read_text(encoding="utf-8")
    (root / "linkage.toml").write_text(
        toml.replace('stem     = "an-article"', 'stem     = "an-article"\nsupplement = "supplement"'),
        encoding="utf-8")
    (root / "paper" / "supplement.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    (root / "paper" / "main.pdf").write_bytes(b"%PDF-1.4 paper")
    (root / "paper" / "supplement.pdf").write_bytes(b"%PDF-1.4 supplement")
    out_dir = tmp_path / "export"
    rc, out, _ = run_cli("--root", str(root), "release", "export", "--module", "line", "--draft",
                         "--out", str(out_dir))
    assert rc == 0
    assert (out_dir / "paper" / "supplement.tex").exists()
    assert (out_dir / "paper" / "supplement.pdf").read_bytes() == b"%PDF-1.4 supplement"
    assert (out_dir / "an-article-v0.1.pdf").read_bytes() == b"%PDF-1.4 paper"
    assert (out_dir / "an-article-v0.1.supplement.pdf").read_bytes() == b"%PDF-1.4 supplement"
    assert "with its supplement" in (out_dir / "README.md").read_text(encoding="utf-8")
    # The deposit takes the paper first: it names the source zip and is the default preview.
    assert [p.name for p in zenodo.release_pdfs(out_dir)] == [
        "an-article-v0.1.pdf", "an-article-v0.1.supplement.pdf"]


def test_the_papers_pdf_comes_before_a_pdf_named_after_it(tmp_path: Path) -> None:
    for name in ("paper-iso-v0.1-supplement.pdf", "paper-iso-v0.1.pdf"):
        (tmp_path / name).write_bytes(b"")
    assert sorted(p.name for p in tmp_path.glob("*.pdf"))[0].endswith("supplement.pdf")
    assert [p.name for p in zenodo.release_pdfs(tmp_path)] == [
        "paper-iso-v0.1.pdf", "paper-iso-v0.1-supplement.pdf"]


def test_the_abstract_is_found_in_a_file_of_its_own(tmp_path: Path) -> None:
    paper = tmp_path / "paper"
    paper.mkdir()
    (paper / "main.tex").write_text("\\begin{document}\n\\input{abstract}\n\\end{document}\n",
                                    encoding="utf-8")
    (paper / "abstract.tex").write_text(
        "\\begin{abstract}\nIn $\\RR^d$, when $c \\le \\infty$; see \\S\\ref{sec:trust}.\n"
        "\\end{abstract}\n", encoding="utf-8")
    macros = {"RR": "R", "le": "<=", "infty": "infinity", "S\\ref{sec:trust}": "section 1.1"}
    assert release.plain_abstract(paper, macros) == "In R^d, when c <= infinity; see section 1.1."


def test_the_description_is_escaped_as_html(article_repo: Path, unblocked, tmp_path) -> None:
    main = article_repo / "paper" / "main.tex"
    main.write_text(main.read_text(encoding="utf-8").replace("in $L^2$", "for $a < b$"),
                    encoding="utf-8")
    out_dir = tmp_path / "export"
    run_cli("--root", str(article_repo), "release", "export", "--module", "line", "--draft",
            "--out", str(out_dir))
    zen = json.loads((out_dir / ".zenodo.json").read_text(encoding="utf-8"))
    assert "for a &lt; b." in zen["description"]


def test_a_lemma_in_a_namespace_is_not_a_declaration_of_the_namespace() -> None:
    mods = {"Lib.Defs": "structure Datum where\n  a : Nat\n",
            "Lib.Far": "theorem Datum.a_nonneg (D : Datum) : 0 <= D.a := Nat.zero_le _\n"}
    assert release.find_modules("Lib.Datum", mods, ("Lib",)) == ["Lib.Defs"]


def test_a_qualified_tag_is_not_found_in_another_namespace_of_the_same_short_name() -> None:
    """`Lib.OriginDatum.exponentL` is declared in one module; a `def exponentL` under
    `namespace RadialProfile` in another made that module a root of the closure."""
    mods = {"Lib.Origin": "namespace Lib\nnamespace OriginDatum\ndef exponentL : Nat := 0\n"
                          "end OriginDatum\nend Lib\n",
            "Lib.Orbits": "namespace Lib\nnamespace RadialProfile\ndef exponentL : Nat := 1\n"
                          "end RadialProfile\nend Lib\n",
            "Lib.Flat": "theorem OriginDatum.bound : True := trivial\n",
            "Lib.Other": "namespace Elsewhere\ntheorem bound : True := trivial\nend Elsewhere\n"}
    assert release.find_modules("Lib.OriginDatum.exponentL", mods, ("Lib",)) == ["Lib.Origin"]
    assert release.find_modules("Lib.RadialProfile.exponentL", mods, ("Lib",)) == ["Lib.Orbits"]
    # a short name with one hit is found as before, whatever the namespace it stands in
    assert release.find_modules("Lib.OriginDatum.bound", mods, ("Lib",)) == ["Lib.Other"]
    # and when no hit can be told apart by its namespace, all of them stand
    assert release.find_modules("Lib.Unknown.exponentL", mods, ("Lib",)) == ["Lib.Origin",
                                                                             "Lib.Orbits"]


def test_an_import_of_the_library_root_brings_what_the_root_imports() -> None:
    mods = {"Lib.A": "theorem a : True := trivial\n", "Lib.B": "import Lib.A\n",
            "Lib.Witnesses": "import Lib\ntheorem w : True := a\n",
            "Lib.Probes": "import Lib.Witnesses\n", "Lib.Unused": ""}
    alone, _ = release.closure_of(["Lib.Witnesses"], mods)
    assert alone == {"Lib.Witnesses"}
    whole, parent = release.closure_of(["Lib.Probes"], mods, {"Lib": ["Lib.A", "Lib.B"]})
    assert whole == {"Lib.Probes", "Lib.Witnesses", "Lib.A", "Lib.B"}
    assert parent["Lib.B"] == "Lib.Witnesses"


def test_the_exported_root_does_not_import_what_imports_it(tmp_path: Path) -> None:
    mods = {"Lib.A": "", "Lib.Extra": "import Lib.A\n", "Lib.Witnesses": "import Lib\n",
            "Lib.Probes": "import Lib.Witnesses\n"}
    original = tmp_path / "Lib.lean"
    original.write_text("import Lib.A\n", encoding="utf-8")
    text = release.root_file(original, set(mods), "Lib", mods)
    assert text.splitlines() == ["import Lib.A", "import Lib.Extra"]
    # Without the sources it is as before: every exported module of the library.
    assert "import Lib.Witnesses" in release.root_file(original, set(mods), "Lib")


def test_the_exported_guard_imports_what_the_guard_imports(tmp_path: Path, unblocked) -> None:
    root = build_article(tmp_path / "art")
    form = root / "Formalization"
    (form / "Lib" / "Witnesses.lean").write_text(
        "import Lib\ntheorem witness_main : True := main_theorem\n", encoding="utf-8")
    (form / "CIAxiomGuard.lean").write_text(
        "import Lib\nimport Lib.Witnesses\n#print axioms Lib.main_theorem\n"
        "#print axioms Lib.witness_main\n", encoding="utf-8")
    toml = (root / "linkage.toml").read_text(encoding="utf-8")
    (root / "linkage.toml").write_text(
        toml.replace('roots    = ["Lib.Interfaces"]\nheadline',
                     'roots    = ["Lib.Witnesses"]\nheadline'), encoding="utf-8")
    out_dir = tmp_path / "export"
    rc, _, _ = run_cli("--root", str(root), "release", "export", "--module", "line", "--draft",
                       "--out", str(out_dir))
    assert rc == 0
    # The witnesses import the root, so the whole of what the root imports is exported ...
    assert (out_dir / "Formalization" / "Lib" / "Later.lean").exists()
    # ... the root does not import them back, and the guard does.
    root_lean = (out_dir / "Formalization" / "Lib.lean").read_text(encoding="utf-8")
    assert "import Lib.Witnesses" not in root_lean and "import Lib.Later" in root_lean
    guard = (out_dir / "Formalization" / "CIAxiomGuard.lean").read_text(encoding="utf-8")
    assert "import Lib\nimport Lib.Witnesses\n" in guard
    assert "#print axioms Lib.witness_main" in guard


def test_the_exported_guard_keeps_a_shared_packages_lines(tmp_path: Path, unblocked) -> None:
    """The export requires the shared package, so the guard can print its declarations; only a
    declaration of a module the export does not carry is dropped."""
    root = build_article(tmp_path / "art")
    (root / "Formalization" / "CIAxiomGuard.lean").write_text(
        "import Lib\n#print axioms Lib.main_theorem\n#print axioms Shared.elsewhere\n"
        "#print axioms Lib.later_theorem\n", encoding="utf-8")
    out_dir = tmp_path / "export"
    rc, out, _ = run_cli("--root", str(root), "release", "export", "--module", "line", "--draft",
                         "--out", str(out_dir))
    assert rc == 0
    guard = (out_dir / "Formalization" / "CIAxiomGuard.lean").read_text(encoding="utf-8")
    assert "#print axioms Shared.elsewhere" in guard
    assert "#print axioms Lib.later_theorem" not in guard
    assert "2 #print axioms lines kept, 1 dropped" in out


def test_a_figure_beside_the_sources_stays_beside_them(article_repo: Path, unblocked,
                                                       tmp_path) -> None:
    paper = article_repo / "paper"
    (paper / "fig-one.png").write_bytes(b"png")
    main = paper / "main.tex"
    main.write_text(main.read_text(encoding="utf-8").replace(
        "\\end{document}", "\\includegraphics[width=1cm]{fig-one.png}\n\\end{document}"),
        encoding="utf-8")
    out_dir = tmp_path / "export"
    run_cli("--root", str(article_repo), "release", "export", "--module", "line", "--draft",
            "--out", str(out_dir))
    assert (out_dir / "paper" / "fig-one.png").read_bytes() == b"png"
    assert not (out_dir / "figures" / "fig-one.png").exists()


def test_the_readme_names_the_headlines_axioms_from_a_block_of_several(tmp_path: Path,
                                                                        unblocked) -> None:
    root = build_article(tmp_path / "art")
    main = root / "paper" / "main.tex"
    block = ("\\begin{verbatim}\n'Lib.main_theorem' depends on axioms: [propext,\n Lib.iface]\n"
             "'Lib.other' depends on axioms: [propext, Lib.second]\n\\end{verbatim}\n")
    main.write_text(main.read_text(encoding="utf-8").replace("\\end{document}",
                                                             block + "\\end{document}"),
                    encoding="utf-8")
    out_dir = tmp_path / "export"
    run_cli("--root", str(root), "release", "export", "--module", "line", "--draft",
            "--out", str(out_dir))
    readme = (out_dir / "README.md").read_text(encoding="utf-8")
    assert "`Lib.iface`, and nothing else" in readme
    assert "Lib.second" not in readme and "`depends`" not in readme


def test_extra_files_keep_their_path(tmp_path: Path, unblocked) -> None:
    root = build_article(tmp_path / "art")
    (root / "records" / "line" / "fig-one.py").write_text(
        "OUT = 'C:/Users/someone/dev/art/paper/fig-one.png'\n", encoding="utf-8")
    (root / "records" / "line" / "runs" / "__pycache__").mkdir(parents=True)
    (root / "records" / "line" / "runs" / "__pycache__" / "x.pyc").write_bytes(b"\0")
    (root / "records" / "line" / "runs" / "out.txt").write_text("42\n", encoding="utf-8")
    toml = (root / "linkage.toml").read_text(encoding="utf-8")
    (root / "linkage.toml").write_text(
        toml.replace('stem     = "an-article"', 'stem     = "an-article"\n'
                     'extra_files = ["records/line/fig-one.py", "records/line/runs", "absent.py"]'),
        encoding="utf-8")
    assert config.load(root).module("line").extra_files == (
        "records/line/fig-one.py", "records/line/runs", "absent.py")
    out_dir = tmp_path / "export"
    rc, out, _ = run_cli("--root", str(root), "release", "export", "--module", "line", "--draft",
                         "--out", str(out_dir))
    assert rc == 0
    assert "extra file absent.py does not exist" in out
    assert (out_dir / "records" / "line" / "runs" / "out.txt").read_text(encoding="utf-8") == "42\n"
    assert not (out_dir / "records" / "line" / "runs" / "__pycache__").exists()
    # A script is redacted as a record is, under a comment of its own language, and the string
    # that held the path is still a string.
    script = (out_dir / "records" / "line" / "fig-one.py").read_text(encoding="utf-8")
    assert script.startswith("# Export note: 1 file path(s)")
    assert script.endswith("OUT = '<local path>'\n")
    assert "`records/line/fig-one.py`" in (out_dir / "README.md").read_text(encoding="utf-8")


def test_content_tex_inputs_theorems_extra_only_where_the_article_has_one() -> None:
    assert "\\input{theorems-extra.tex}" in release.export_content_tex(["02-first.tex"], "v0.1")
    without = release.export_content_tex(["02-first.tex"], "v0.1", extra=False)
    assert "theorems-extra" not in without and "\\input{parts/02-first.tex}" in without


def test_content_tex_sets_the_chapter_counter_once_for_a_chapter_of_several_files() -> None:
    text = release.export_content_tex(["02-a.tex", "05-z.tex", "05-b.tex"], "v0.1", extra=False)
    assert text.count("\\setcounter{chapter}{1}") == 1
    assert text.count("\\setcounter{chapter}{4}") == 1
    assert text.index("parts/05-z.tex") < text.index("parts/05-b.tex")


# ---- the export removes the files it no longer writes --------------------------------------------

def _export_to(repo: Path, out_dir: Path, *extra: str):
    return run_cli("--root", str(repo), "release", "export", "--module", "line", "--draft",
                   "--out", str(out_dir), *extra)


def test_a_re_export_removes_the_files_the_shrunk_closure_no_longer_writes(
        article_repo: Path, unblocked, tmp_path) -> None:
    out_dir = tmp_path / "export"
    rc, _, _ = _export_to(article_repo, out_dir, "--roots", "Lib.Interfaces,Lib.Later")
    assert rc == 0
    later = out_dir / "Formalization" / "Lib" / "Later.lean"
    assert later.exists()
    # What the directory holds besides the export: kept whatever it is.
    (out_dir / ".git").mkdir()
    (out_dir / ".git" / "HEAD").write_text("ref\n", encoding="utf-8")
    (out_dir / ".zenodo-deposition.json").write_text("{}\n", encoding="utf-8")
    (out_dir / "Formalization" / ".lake" / "build").mkdir(parents=True)
    (out_dir / "Formalization" / ".lake" / "build" / "x.olean").write_text("o", encoding="utf-8")
    (out_dir / "old-name.supplement.pdf").write_text("pdf", encoding="utf-8")
    (out_dir / "gone" / "deeper").mkdir(parents=True)
    (out_dir / "gone" / "deeper" / "f.txt").write_text("f", encoding="utf-8")
    kept = out_dir / "Formalization" / "Lib" / "Main.lean"
    before = kept.read_bytes()

    rc, out, _ = _export_to(article_repo, out_dir)
    assert rc == 0
    assert not later.exists()
    assert not (out_dir / "old-name.supplement.pdf").exists()
    assert not (out_dir / "gone").exists()                  # and the directories left empty
    assert "removed: Formalization/Lib/Later.lean" in out
    assert kept.read_bytes() == before
    assert (out_dir / "README.md").exists() and (out_dir / "CHANGELOG.md").exists()
    assert (out_dir / ".git" / "HEAD").exists()
    assert (out_dir / ".zenodo-deposition.json").exists()
    assert (out_dir / "Formalization" / ".lake" / "build" / "x.olean").exists()


def test_dry_run_with_out_lists_what_would_go_and_removes_nothing(
        article_repo: Path, unblocked, tmp_path) -> None:
    out_dir = tmp_path / "export"
    assert _export_to(article_repo, out_dir, "--roots", "Lib.Interfaces,Lib.Later")[0] == 0
    (out_dir / "stray.pdf").write_text("pdf", encoding="utf-8")
    rc, out, _ = run_cli("--root", str(article_repo), "release", "export", "--module", "line",
                         "--draft", "--dry-run", "--out", str(out_dir))
    assert rc == 0
    assert "would remove: stray.pdf" in out
    assert "would remove: Formalization/Lib/Later.lean" in out
    assert (out_dir / "stray.pdf").exists()
    assert (out_dir / "Formalization" / "Lib" / "Later.lean").exists()


def test_a_link_in_the_export_is_not_followed_and_not_removed(
        article_repo: Path, unblocked, tmp_path) -> None:
    out_dir = tmp_path / "export"
    assert _export_to(article_repo, out_dir)[0] == 0
    store = tmp_path / "store"
    store.mkdir()
    (store / "precious.txt").write_text("keep me", encoding="utf-8")
    try:
        (out_dir / "linked").symlink_to(store, target_is_directory=True)
        (out_dir / "linked-file").symlink_to(store / "precious.txt")
    except OSError:
        pytest.skip("symbolic links are not available here")
    (out_dir / "stale.txt").write_text("x", encoding="utf-8")

    rc, out, _ = _export_to(article_repo, out_dir)
    assert rc == 1                                          # stale content is left: not clean
    assert "LINK left in place, not followed: linked" in out
    assert "linked-file" in out
    assert (store / "precious.txt").read_text(encoding="utf-8") == "keep me"
    assert (out_dir / "linked").is_symlink() and (out_dir / "linked-file").is_symlink()
    assert not (out_dir / "stale.txt").exists()             # the regular stale file still goes


def test_a_directory_that_held_no_export_is_listed_not_cleaned(
        article_repo: Path, unblocked, tmp_path) -> None:
    out_dir = tmp_path / "export"
    out_dir.mkdir()
    (out_dir / "mine.txt").write_text("not an export's", encoding="utf-8")
    rc, out, _ = _export_to(article_repo, out_dir)
    assert rc == 1
    assert "not cleaned" in out and "mine.txt" in out
    assert (out_dir / "mine.txt").exists()


def test_the_repository_itself_is_never_cleaned(article_repo: Path) -> None:
    written: set[str] = set()
    ok = release.prune_export(article_repo, written, article_repo, had_export=True)
    assert not ok
    assert (article_repo / "linkage.toml").exists()


# ---- zenodo: the file order and the default preview, read from the draft -------------------------

def _order_draft(monkeypatch, tmp_path: Path, order: list[str], published: list,
                 preview: str = "p-v1.pdf") -> None:
    zenodo.save_state(tmp_path, {"sandbox": True, "id": 7, "doi": "10.5281/zenodo.7",
                                 "bucket": "b"})
    (tmp_path / "p-v1.pdf").write_bytes(b"%PDF")
    (tmp_path / "p-v1.supplement.pdf").write_bytes(b"%PDF")
    monkeypatch.setenv("ZENODO_SANDBOX_TOKEN", "tok")
    monkeypatch.setattr(zenodo, "release_gate", lambda *a: None)

    def fake(method, url, tok, **kw):
        if method == "POST":
            published.append(url)
            return {"links": {}}
        if "/records/" in url:
            return {"files": {"order": order, "default_preview": preview,
                              "entries": {n: {} for n in order}}}
        return {"id": 7, "state": "unsubmitted", "files": [],
                "metadata": {"title": "t", "creators": [{"name": "A"}],
                             "upload_type": "publication",
                             "prereserve_doi": {"doi": "10.5281/zenodo.7"}}}
    monkeypatch.setattr(zenodo, "call", fake)


def test_status_prints_the_file_order_and_default_preview_by_name(monkeypatch, tmp_path) -> None:
    _order_draft(monkeypatch, tmp_path, ["p-v1.pdf", "p-v1.supplement.pdf", "p-v1.zip"], [])
    rc, out, _ = run_cli("release", "zenodo", "status", "--export", str(tmp_path))
    assert rc == 0
    assert "(the API's, not necessarily the page's): p-v1.pdf > p-v1.supplement.pdf > p-v1.zip" in out
    assert "default preview: p-v1.pdf" in out


def test_publish_refuses_when_the_default_preview_is_not_the_papers_pdf(monkeypatch, tmp_path) -> None:
    published: list = []
    _order_draft(monkeypatch, tmp_path, ["p-v1.pdf", "p-v1.zip"], published, preview="p-v1.zip")
    rc, _, err = run_cli("release", "zenodo", "publish", "--export", str(tmp_path))
    assert rc == 2 and "default preview is p-v1.zip, not the paper's PDF p-v1.pdf" in err
    assert published == []


def test_publish_goes_on_with_the_papers_pdf_as_default_preview(monkeypatch, tmp_path) -> None:
    published: list = []
    _order_draft(monkeypatch, tmp_path, ["p-v1.pdf", "p-v1.zip"], published)
    monkeypatch.setattr("builtins.input", lambda: "publish")
    rc, _, _ = run_cli("release", "zenodo", "publish", "--export", str(tmp_path))
    assert rc == 0 and len(published) == 1


def test_publish_goes_on_when_the_api_lists_the_zip_first(monkeypatch, tmp_path) -> None:
    published: list = []
    _order_draft(monkeypatch, tmp_path, ["p-v1.zip", "p-v1.pdf"], published)
    monkeypatch.setattr("builtins.input", lambda: "publish")
    rc, out, _ = run_cli("release", "zenodo", "publish", "--export", str(tmp_path))
    assert rc == 0 and len(published) == 1
    assert "the API's, not the page's" in out


def test_publish_override_flag_goes_on_past_a_wrong_default_preview(monkeypatch, tmp_path) -> None:
    published: list = []
    _order_draft(monkeypatch, tmp_path, ["p-v1.pdf", "p-v1.zip"], published, preview="p-v1.zip")
    monkeypatch.setattr("builtins.input", lambda: "publish")
    rc, _, _ = run_cli("release", "zenodo", "publish", "--export", str(tmp_path),
                       "--allow-file-order")
    assert rc == 0 and len(published) == 1


def test_the_draft_write_carries_the_file_order(monkeypatch) -> None:
    sent: list = []
    draft = {"metadata": {"creators": [{}], "resource_type": {"id": "publication"}},
             "pids": {"doi": {"identifier": "10.5281/zenodo.7"}}}

    def fake(method, url, tok, data=None, **kw):
        if method == "PUT":
            sent.append(data)
        return draft
    monkeypatch.setattr(zenodo, "call", fake)
    zenodo.set_default_preview({"sandbox": True, "id": 7}, "tok", "p.pdf", ["p.pdf", "p.zip"])
    assert sent[0]["files"] == {"enabled": True, "default_preview": "p.pdf",
                                "order": ["p.pdf", "p.zip"]}


def test_dry_run_warns_when_licenses_is_absent(article_repo: Path, unblocked) -> None:
    lic = article_repo / "LICENSES"
    shutil.rmtree(lic, ignore_errors=True)
    rc, out, _ = run_cli("--root", str(article_repo), "release", "export",
                         "--module", "line", "--dry-run")
    assert rc == 0
    assert "warning: LICENSES/ lacks Apache-2.0.txt, CC-BY-4.0.txt" in out
    lic.mkdir()
    for name in ("Apache-2.0.txt", "CC-BY-4.0.txt"):
        (lic / name).write_text("text", encoding="utf-8")
    _, out, _ = run_cli("--root", str(article_repo), "release", "export",
                        "--module", "line", "--dry-run")
    assert "warning: LICENSES/" not in out


# ---- the dry run names the plan; `--build` from a worktree; `lake-store` by Python --------------

def test_dry_run_prints_the_response_plan_it_would_export(article_repo: Path, unblocked) -> None:
    rc, out, _ = run_cli("--root", str(article_repo), "release", "export",
                         "--module", "line", "--dry-run")
    assert rc == 0
    assert "response plan exported as notes/PLAN-review-response.md:" in out


def test_main_checkout_of_a_worktree_is_the_repository_it_was_added_from(tmp_path: Path) -> None:
    main = tmp_path / "main"
    (main / ".git" / "worktrees" / "w").mkdir(parents=True)
    wt = main / ".claude" / "worktrees" / "w"
    wt.mkdir(parents=True)
    wt.joinpath(".git").write_text(f"gitdir: {main / '.git' / 'worktrees' / 'w'}\n",
                                   encoding="utf-8")
    assert release.main_checkout(wt) == main.resolve()
    assert release.main_checkout(main) == main.resolve()  # a main checkout: itself
    assert release.main_checkout(tmp_path) == tmp_path.resolve()  # no repository: itself


def test_lake_store_falls_back_to_the_script_through_python(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setenv("WIKI_VAULT", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    assert release.lake_store_command() is None
    (tmp_path / "lake-store.py").write_text("", encoding="utf-8")
    assert release.lake_store_command() == [release.sys.executable,
                                            str(tmp_path / "lake-store.py")]
    monkeypatch.setattr(shutil, "which", lambda name: "/bin/lake-store"
                        if name == "lake-store" else None)
    assert release.lake_store_command() == ["/bin/lake-store"]


def _fake_worktree(tmp_path: Path) -> tuple[Path, Path]:
    main = tmp_path / "dev" / "repo"
    (main / ".git" / "worktrees" / "w").mkdir(parents=True)
    wt = main / ".claude" / "worktrees" / "w"
    wt.mkdir(parents=True)
    wt.joinpath(".git").write_text(f"gitdir: {main / '.git' / 'worktrees' / 'w'}\n",
                                   encoding="utf-8")
    return main, wt


def test_build_in_place_accepts_an_export_beside_the_main_checkout(tmp_path: Path,
                                                                   monkeypatch, capsys) -> None:
    main, wt = _fake_worktree(tmp_path)
    out = main.parent / "repo-export"
    out.mkdir()
    calls: list[list[str]] = []

    def fake_run(cmd, **kw):
        calls.append(list(cmd))
        return types.SimpleNamespace(returncode=1, stdout="", stderr="")

    monkeypatch.setattr(release, "lake_store_command", lambda: ["py", "lake-store.py"])
    monkeypatch.setattr(release.subprocess, "run", fake_run)
    ex = types.SimpleNamespace(cfg=types.SimpleNamespace(root=wt))
    assert release.build_in_place(ex, out, out / "paper.tex") == 2
    assert calls == [["py", "lake-store.py", "link", "repo-export", "--yes"]]
    assert "lake-store link FAILED" in capsys.readouterr().out


def test_build_in_place_refuses_a_misplaced_export_from_a_worktree(tmp_path: Path,
                                                                   monkeypatch, capsys) -> None:
    main, wt = _fake_worktree(tmp_path)
    calls: list[list[str]] = []
    monkeypatch.setattr(release.subprocess, "run",
                        lambda cmd, **kw: calls.append(list(cmd)))
    ex = types.SimpleNamespace(cfg=types.SimpleNamespace(root=wt))
    for out in (wt / "export", main / "export", main.parent / "repo"):
        out.mkdir(parents=True, exist_ok=True)
        assert release.build_in_place(ex, out, out / "paper.tex") == 2
    assert calls == []
    assert f"is not beside {main.resolve()}" in capsys.readouterr().out


READ_ERR = ("error: .lake/packages/mathlib/Mathlib/A.olean.private: failed to read file "
            "'/store/A.olean.private'\n")
OTHER_ERR = "error: Foo.lean:3:1: unknown identifier 'x'\n"
SUMMARY = "error: build failed\n"


def _build_with(tmp_path: Path, monkeypatch, results: list[tuple[int, str]]):
    main, wt = _fake_worktree(tmp_path)
    out = main.parent / "repo-export"
    out.mkdir()
    builds: list[Path] = []
    queue = list(results)

    def fake_build(form):
        builds.append(form)
        return queue.pop(0)

    monkeypatch.setattr(release, "lake_store_command", lambda: ["py", "lake-store.py"])
    monkeypatch.setattr(release, "run_lake_build", fake_build)
    # the store link succeeds; the guard, if reached, fails, which ends the run
    monkeypatch.setattr(release.subprocess, "run", lambda cmd, **kw: types.SimpleNamespace(
        returncode=0 if "link" in cmd else 1, stdout="", stderr=""))
    ex = types.SimpleNamespace(cfg=types.SimpleNamespace(root=wt),
                               form=Path("form"))
    return release.build_in_place(ex, out, out / "paper.tex"), builds


def test_build_reruns_after_only_read_errors_then_passes_on_the_third_try(
        tmp_path, monkeypatch, capsys):
    rc, builds = _build_with(tmp_path, monkeypatch,
                             [(1, READ_ERR * 2 + SUMMARY), (1, READ_ERR * 4 + SUMMARY), (0, "")])
    assert len(builds) == 3
    out = capsys.readouterr().out
    assert f"rerun 1 of at most {release.BUILD_READ_RERUNS}" in out
    assert "(2 error line(s))" in out and "(4 error line(s))" in out
    assert "rerun 3" not in out
    assert "lake build FAILED" not in out
    assert "guard …" in out and "guard FAILED" in out  # the guard step was reached
    assert rc == 1  # the stubbed guard failed


def test_lakes_exit_code_line_after_a_read_error_still_reruns(tmp_path, monkeypatch, capsys):
    """Lake prints "error: Lean exited with code 1" after each failed module; it is not an error
    of another kind, so the build is rerun (Paper II's v0.1)."""
    exited = "error: Lean exited with code 1\n"
    rc, builds = _build_with(tmp_path, monkeypatch,
                             [(1, (READ_ERR + exited) * 2 + SUMMARY), (0, "")])
    assert len(builds) == 2
    assert "rerun 1 of at most" in capsys.readouterr().out
    # ... but a real error with its exit-code line is still a real error.
    assert not release.only_read_errors(READ_ERR + OTHER_ERR + exited + SUMMARY)


def test_build_reports_failure_after_the_bound_of_read_error_reruns(tmp_path, monkeypatch, capsys):
    n = release.BUILD_READ_RERUNS
    rc, builds = _build_with(tmp_path, monkeypatch,
                             [(1, READ_ERR + SUMMARY)] * (n + 1) + [(0, "")])
    assert len(builds) == n + 1  # the first run and the bound of reruns, never one more
    assert rc == 1
    assert "lake build FAILED" in capsys.readouterr().out


def test_build_stops_rerunning_at_the_first_other_error(tmp_path, monkeypatch, capsys):
    rc, builds = _build_with(tmp_path, monkeypatch,
                             [(1, READ_ERR + SUMMARY), (1, READ_ERR + OTHER_ERR + SUMMARY),
                              (0, "")])
    assert len(builds) == 2 and rc == 1
    assert "lake build FAILED" in capsys.readouterr().out


def test_build_does_not_rerun_on_mixed_or_other_errors(tmp_path, monkeypatch, capsys):
    for i, text in enumerate((READ_ERR + OTHER_ERR + SUMMARY, OTHER_ERR, "")):
        rc, builds = _build_with(tmp_path / str(i), monkeypatch, [(1, text), (0, "")])
        assert len(builds) == 1 and rc == 1
    out = capsys.readouterr().out
    assert "rerunning" not in out and "lake build FAILED" in out


# ---- an appendix chapter ------------------------------------------------------------------------

def test_content_tex_opens_the_appendix_once_and_counts_its_letters() -> None:
    text = release.export_content_tex(["05-z.tex", "A1-a.tex", "A2-b.tex", "B1-c.tex"], "v0.1",
                                      extra=False)
    assert text.count("\\appendix") == 1
    assert text.index("\\setcounter{chapter}{4}") < text.index("\\appendix")
    tail = text[text.index("\\appendix"):]
    assert tail.count("\\setcounter{chapter}{0}") == 1       # A, once for A1 and A2
    assert tail.count("\\setcounter{chapter}{1}") == 1       # B
    assert tail.index("parts/A1-a.tex") < tail.index("parts/A2-b.tex") < tail.index("{1}")


def test_the_export_of_a_module_with_an_appendix_chapter(tmp_path: Path, unblocked) -> None:
    root = build_article(tmp_path / "art")
    toml = root / "linkage.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace(
        'chapters = ["02"]', 'chapters = ["02", "A1"]', 1), encoding="utf-8")
    (root / "blueprint" / "src" / "parts" / "A1-line.tex").write_text(
        "\\begin{theorem}\n  \\label{thm:app}\n  \\lean{Shared.elsewhere}\n  Appendix.\n"
        "\\end{theorem}\n", encoding="utf-8")
    out_dir = tmp_path / "export"
    rc, out, _ = run_cli("--root", str(root), "release", "export", "--module", "line",
                         "--draft", "--dry-run", "--out", str(out_dir))
    assert rc == 0
    assert "in a shared package" in out and "Shared.elsewhere" in out
    assert "found in no module" not in out
    rc, out, _ = run_cli("--root", str(root), "release", "export", "--module", "line",
                         "--draft", "--out", str(out_dir))
    assert rc == 0
    content = (out_dir / "blueprint" / "src" / "content.tex").read_text(encoding="utf-8")
    assert content.count("\\appendix") == 1
    assert content.index("\\appendix") < content.index("parts/A1-line.tex")
    assert content.count("\\setcounter{chapter}{0}") == 1
    readme = (out_dir / "README.md").read_text(encoding="utf-8")
    assert "blueprint's chapter 2 and Appendix A" in readme
