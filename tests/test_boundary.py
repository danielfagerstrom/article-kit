"""The boundary harness — the four checks the repository-wide axiom guard cannot do.

Every test states one way the harness must not be a no-op: it builds an article whose
Lean tree is *almost* right, breaks exactly one thing, and asserts the check names it.
"""

from __future__ import annotations

from conftest import run_cli, tagged
from linkage import boundary

TABLE = """\
[boundary]
guard = "Formalization/Guard.lean"
probes = "Formalization/Probes.lean"
adversarial = "Formalization/Adversarial.lean"
headline = ["Art.main"]
"""

GUARD = """\
import Art

/-- info: 'Art.main' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Art.main
"""

PROBES = """\
import Art

/-- The headline result applied at a point: it still says something. -/
theorem probe_main_at_zero : Art.main 0 = 0 := by
  simpa using Art.main
"""

ADVERSARIAL = """\
import Art

/-- FALSE: the kernel cannot be both causal and symmetric. If this ever closes, the
development proves a contradiction. -/
theorem adversarial_symmetric_causal : False := sorry
"""

LIB = """\
theorem main : True := trivial
def other : Nat := 0
"""


def built(article, *, table=TABLE, **files):
    """The default good article, with any file replaced by keyword.

    It rewrites `linkage.toml` rather than appending to it, so a test may call it twice
    to compare a good tree against a broken one.
    """
    from fixtures.article import DEFAULT_TOML

    article.file("linkage.toml", DEFAULT_TOML + "\n" + table)
    article.lean(files.get("lib", LIB), "Art.lean")
    article.lean(files.get("guard", GUARD), "Guard.lean")
    article.lean(files.get("probes", PROBES), "Probes.lean")
    article.lean(files.get("adversarial", ADVERSARIAL), "Adversarial.lean")
    return article


def report(article, **kw):
    return boundary.run(article.cfg, **kw)


# --- the opt-in ---------------------------------------------------------------

def test_unconfigured_article_reports_nothing(article):
    rep = report(article)
    assert rep.stats == {"configured": False}
    assert not rep.fatal


def test_cli_exits_zero_when_unconfigured(article):
    rc, out, err = run_cli("--root", str(article.root), "boundary")
    assert rc == 0
    assert "not configured" in err


# --- check 1: per-declaration axiom pins --------------------------------------

def test_good_article_passes(article):
    rep = report(built(article))
    assert rep.fatal == []
    assert rep.stats["pins"] == 1


def test_headline_without_a_pin_fails(article):
    built(article, guard="import Art\n")
    assert any("headline `Art.main` has no pinned" in m
               for m in tagged(report(article).fatal, "axiom-pin"))


def test_unguarded_print_axioms_on_a_headline_fails(article):
    """The whole point of check 1: an unpinned line is the old union-only check."""
    built(article, guard="import Art\n\n#print axioms Art.main\n")
    rep = report(article)
    msgs = tagged(rep.fatal, "axiom-pin")
    assert any("is not under a `#guard_msgs in`" in m for m in msgs)
    # …and reported once, not also as "has no pinned block".
    assert len(msgs) == 1


def test_unguarded_print_axioms_elsewhere_is_an_advisory(article):
    """Adoption stays affordable: a settled article prints axioms for hundreds of
    declarations, and only the headline ones must be pinned to start with."""
    built(article, guard=GUARD + "\n#print axioms Art.other\n")
    rep = report(article)
    assert tagged(rep.fatal, "axiom-pin") == []
    assert any("Art.other" in m for m in tagged(rep.advisory, "axiom-pin"))


def test_pin_on_an_undeclared_axiom_fails(article):
    """A pin edited to accept a new axiom does not pass on its own say-so."""
    built(article, guard=GUARD.replace(
        "Quot.sound]", "Quot.sound, Art.bigAssumption]"))
    msgs = tagged(report(article).fatal, "axiom-pin")
    assert any("Art.bigAssumption" in m and "does not declare" in m for m in msgs)


def test_declared_interface_axiom_is_accepted(article):
    built(article, guard=GUARD.replace("Quot.sound]", "Quot.sound, Art.interface]"))
    article.trust("Art.interface")
    article.axioms("# Ledger\n\n## A1\n\nAn interface.\n\n**Lean:** `Art.interface`\n\n"
                   "**Verbatim:** as printed.\n\n**Cite:** @a2020 — Thm 1, p. 1\n")
    assert tagged(report(article).fatal, "axiom-pin") == []


def test_sorry_in_a_pin_fails(article):
    built(article, guard=GUARD.replace("Quot.sound]", "Quot.sound, sorryAx]"))
    assert any("sorryAx" in m for m in tagged(report(article).fatal, "axiom-pin"))


def test_pin_whose_expectation_names_another_declaration_fails(article):
    built(article, guard=GUARD.replace("'Art.main' depends", "'Art.other' depends"))
    assert any("copied and not edited" in m
               for m in tagged(report(article).fatal, "axiom-pin"))


def test_stale_pin_fails(article):
    built(article, guard=GUARD.replace("Art.main", "Art.deleted"))
    assert any("declared nowhere" in m for m in tagged(report(article).fatal, "axiom-pin"))


def test_guard_msgs_without_an_expectation_fails(article):
    built(article, guard="import Art\n\n#guard_msgs in\n#print axioms Art.main\n")
    assert any("no readable expectation" in m
               for m in tagged(report(article).fatal, "axiom-pin"))


def test_each_pin_reads_its_own_expectation(article):
    """A second pin must not be read against the first one's docstring."""
    text = (
        "/-- info: 'A.one' depends on axioms: [propext] -/\n"
        "#guard_msgs in\n#print axioms A.one\n\n"
        "/-- info: 'A.two' depends on axioms: [propext, Quot.sound] -/\n"
        "#guard_msgs in\n#print axioms A.two\n")
    got = {p.decl: (p.expect_decl, p.axioms) for p in boundary.pins(text)}
    assert got == {"A.one": ("A.one", ("propext",)),
                   "A.two": ("A.two", ("propext", "Quot.sound"))}


def test_axiom_free_pin_reads_as_the_empty_set(article):
    text = ("/-- info: 'Art.main' does not depend on any axioms -/\n"
            "#guard_msgs in\n#print axioms Art.main\n")
    assert boundary.pins(text)[0].axioms == ()


# --- check 2: positive probes -------------------------------------------------

def test_headline_without_a_probe_fails(article):
    built(article, probes="import Art\n\ntheorem probe_other : True := trivial\n")
    assert any("has no positive probe" in m for m in tagged(report(article).fatal, "probe"))


def test_probe_stated_as_True_fails(article):
    """A probe degenerated to `True` builds forever and witnesses nothing."""
    built(article, probes="import Art\n\ntheorem probe_main : Art.main → True := by\n"
                          "  intro _; trivial\n")
    # Mentions the headline, so coverage is satisfied; the statement is not vacuous
    # (the arrow's head is), so this one must pass, and the bare form must not.
    assert tagged(report(article).fatal, "probe") == []
    built(article, probes="import Art\n\ntheorem probe_main : True := trivial\n")
    msgs = tagged(report(article).fatal, "probe")
    assert any("stated as `True`" in m for m in msgs)


def test_probe_reaching_the_headline_by_projection_counts(article):
    """`F.main hF` is how a probe reaches a structure field — the usual spelling."""
    built(article, probes="import Art\n\ntheorem p (F : T) : F.main 0 = 0 := rfl\n")
    assert tagged(report(article).fatal, "probe") == []


def test_probe_merely_named_after_the_headline_does_not_count(article):
    built(article, probes="import Art\n\ntheorem probe_main_thing : 0 = 0 := rfl\n")
    assert any("has no positive probe" in m for m in tagged(report(article).fatal, "probe"))


def test_sorry_probe_fails(article):
    built(article, probes="import Art\n\ntheorem probe_main : Art.main 0 = 0 := sorry\n")
    assert any("is a `sorry`" in m for m in tagged(report(article).fatal, "probe"))


def test_probe_as_an_axiom_fails(article):
    built(article, probes="import Art\n\naxiom probe_main : Art.main 0 = 0\n")
    assert any("is an `axiom`" in m for m in tagged(report(article).fatal, "probe"))


def test_empty_probe_file_fails(article):
    built(article, probes="import Art\n")
    assert any("declares no probes" in m for m in tagged(report(article).fatal, "probe"))


def test_missing_probe_file_fails(article):
    built(article)
    (article.root / "Formalization" / "Probes.lean").unlink()
    assert any("does not exist" in m for m in tagged(report(article).fatal, "probes"))


TWO = TABLE.replace('probes = "Formalization/Probes.lean"',
                    'probes = ["Formalization/Probes.lean", "Formalization/ProbesB.lean"]'
                    ).replace('["Art.main"]', '["Art.main", "Art.second"]')
LIB_TWO = LIB + "theorem second : True := trivial\n"
GUARD_TWO = GUARD + """
/-- info: 'Art.second' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Art.second
"""
PROBES_B = "import Art\n\ntheorem probe_second : Art.second → 0 = 0 := fun _ => rfl\n"


def test_two_probe_files_cover_the_headline_between_them(article):
    """A repository of two papers: each headline result has its probe in one of the files,
    and neither file need import the other paper's Lean."""
    built(article, table=TWO, lib=LIB_TWO, guard=GUARD_TWO)
    article.lean(PROBES_B, "ProbesB.lean")
    rep = report(article)
    assert tagged(rep.fatal, "probe") == [] and tagged(rep.fatal, "probes") == []
    assert rep.stats["probes"] == 2
    # the second file is held to the rules of the first
    article.lean("import Art\n\ntheorem probe_second : Art.second 0 = 0 := sorry\n", "ProbesB.lean")
    assert any("ProbesB.lean" in m and "is a `sorry`" in m
               for m in tagged(report(article).fatal, "probe"))
    # a headline probed in neither is named with both files
    article.lean("import Art\n\ntheorem probe_other : 0 = 0 := rfl\n", "ProbesB.lean")
    msgs = tagged(report(article).fatal, "probe")
    assert any("`Art.second` has no positive probe in Formalization/Probes.lean, "
               "Formalization/ProbesB.lean" in m for m in msgs)
    assert not any("`Art.main`" in m for m in msgs)


def test_a_missing_second_probe_file_is_reported_once(article):
    """The missing file is the fault; its headline results are not also listed as unprobed."""
    built(article, table=TWO, lib=LIB_TWO, guard=GUARD_TWO)
    rep = report(article)
    assert any("ProbesB.lean does not exist" in m for m in tagged(rep.fatal, "probes"))
    assert not any("has no positive probe" in m for m in tagged(rep.fatal, "probe"))


def test_probes_must_be_a_path_or_a_list_of_paths(article):
    import pytest

    from linkage.config import ConfigError, load

    built(article, table=TABLE.replace('probes = "Formalization/Probes.lean"', "probes = 3"))
    with pytest.raises(ConfigError, match="a path or a non-empty list of paths"):
        load(article.root)


# --- check 3: adversarial goals -----------------------------------------------

def test_adversarial_goal_that_became_provable_fails(article):
    """The load-bearing test: a known-false goal that closes means unsoundness."""
    built(article, adversarial=ADVERSARIAL.replace(
        ":= sorry", ":= by exact absurd rfl (by simp)"))
    msgs = tagged(report(article).fatal, "adversarial")
    assert any("no longer a `sorry`" in m for m in msgs)
    assert any("unsound" in m for m in msgs)


def test_adversarial_goals_stay_sorry(article):
    assert tagged(report(built(article)).fatal, "adversarial") == []
    assert report(article).stats["adversarial"] == 1


def test_importing_the_adversarial_file_fails(article):
    built(article, lib=LIB + "\nimport Adversarial\n")
    assert any("imports `Adversarial`" in m
               for m in tagged(report(article).fatal, "adversarial"))


def test_undocumented_adversarial_goal_is_an_advisory(article):
    built(article, adversarial="import Art\n\ntheorem adv : False := sorry\n")
    rep = report(article)
    assert tagged(rep.fatal, "adversarial") == []
    assert any("no comment saying why it is false" in m
               for m in tagged(rep.advisory, "adversarial"))


def test_no_adversarial_file_is_an_advisory(article):
    article.boundary(TABLE.replace('adversarial = "Formalization/Adversarial.lean"\n', ""))
    article.lean(LIB, "Art.lean")
    article.lean(GUARD, "Guard.lean")
    article.lean(PROBES, "Probes.lean")
    rep = report(article)
    assert tagged(rep.fatal, "adversarial") == []
    assert tagged(rep.advisory, "adversarial")


# --- check 4: definition scrutiny ---------------------------------------------

SHADOWING = "theorem main : True := trivial\ndef convolution (f : Nat) : Nat := f\n"


def test_shadowed_standard_notion_is_reported(article):
    built(article, lib=SHADOWING)
    rep = report(article)
    assert any("`def convolution`" in m for m in tagged(rep.advisory, "shadow"))
    assert tagged(rep.fatal, "shadow") == []
    assert rep.stats["shadows"] == 1


def test_strict_shadows_makes_it_fatal(article):
    built(article, lib=SHADOWING)
    assert tagged(report(article, strict_shadows=True).fatal, "shadow")


def test_acknowledged_shadow_is_accepted(article):
    built(article, lib=SHADOWING)
    article.boundary('[boundary.shadows]\nconvolution = "ours is the causal '
                     'half-line convolution; mathlib\'s is two-sided"\n')
    rep = report(article, strict_shadows=True)
    assert tagged(rep.fatal, "shadow") == []
    assert rep.stats["shadows"] == 0


def test_shadow_acknowledgement_needs_a_reason(article):
    built(article, lib=SHADOWING)
    article.boundary('[boundary.shadows]\nconvolution = ""\n')
    assert any("empty reason" in m for m in tagged(report(article).fatal, "shadow"))


def test_stale_shadow_acknowledgement_is_an_advisory(article):
    built(article)
    article.boundary('[boundary.shadows]\nconvolution = "long since renamed"\n')
    assert any("no longer declares" in m for m in tagged(report(article).advisory, "shadow"))


def test_article_extends_the_standard_notion_list(article):
    built(article, table=TABLE + 'standard_notions_extra = ["other"]\n')
    assert any("`def Art.other`" in m or "`def other`" in m
               for m in tagged(report(article).advisory, "shadow"))


# --- the CLI ------------------------------------------------------------------

def test_cli_reports_and_exits(article):
    built(article)
    rc, out, err = run_cli("--root", str(article.root), "boundary")
    assert rc == 0, out + err
    assert "BOUNDARY HARNESS OK" in out

    built(article, guard="import Art\n")
    rc, out, err = run_cli("--root", str(article.root), "boundary")
    assert rc == 1
    assert "BOUNDARY HARNESS FAILED" in out


# --- the readers --------------------------------------------------------------

def test_declarations_split_on_the_next_declaration():
    decls = boundary.declarations(
        "/-- why -/\ntheorem a : True := trivial\n\n-- note\nexample : True := trivial\n")
    assert [(d.kind, d.name) for d in decls] == [("theorem", "a"), ("example", None)]
    assert decls[0].doc.startswith("/--")
    assert decls[1].doc == "-- note"


def test_backticked_sorry_in_a_docstring_is_not_a_sorry():
    d = boundary.declarations("/-- `sorry`-free -/\ntheorem a : True := trivial\n")[0]
    assert not d.is_sorry


# --- check 5: the guard prints every \lean{} name (opt-in `every_tag`) ----------

TAGS_TABLE = TABLE + "every_tag = true\n"


def tags_article(article, *, guard=GUARD, trust=("Art.ax",), lib=None):
    from fixtures.article import statement

    built(article, table=TAGS_TABLE, guard=guard,
          lib=lib or (LIB + "axiom ax : True\n"))
    article.trust(*trust)
    article.blueprint(statement(lean="Art.main, Art.other", label="thm:a")
                      + statement(lean="Art.skel", label="thm:b", notready=True))
    return article


PRINT_BOTH = GUARD + (
    "\n/-- info: 'Art.other' does not depend on any axioms -/\n"
    "#guard_msgs in\n#print axioms Art.other\n")


def test_every_tag_fails_on_a_printed_name_without_a_pin(article):
    rep = report(tags_article(article, guard=GUARD + "\n#print axioms Art.other\n"))
    msgs = tagged(rep.fatal, "tag-pin")
    assert len(msgs) == 1 and "`Art.other`" in msgs[0]
    assert not tagged(rep.fatal, "tag-print")
    assert rep.stats["tagged_unpinned"] == 1


def test_every_tag_reads_tags_outside_statement_nodes(article):
    from fixtures.article import statement

    tags_article(article, guard=PRINT_BOTH)
    article.blueprint(
        statement(lean="Art.main, Art.other", label="thm:a",
                  proof="By \\lean{Art.hidden} and the lemma.")
        + "\n\\begin{remark}See \\lean{Art.remarked}. % \\lean{Art.commented}\n\\end{remark}\n"
        + "\\input{extra}\n")
    article.part("extra.tex", "Prose with \\lean{Art.parted}.\n")
    msgs = tagged(report(article).fatal, "tag-print")
    names = {m.split("`")[1] for m in msgs}
    assert names == {"Art.hidden", "Art.remarked", "Art.parted"}


def test_every_tag_clean_repo_passes(article):
    rep = report(tags_article(article, guard=PRINT_BOTH))
    assert rep.fatal == []
    assert rep.stats["tagged"] == 2 and rep.stats["tagged_unprinted"] == 0


def test_every_tag_fails_on_a_name_the_guard_does_not_print(article):
    rep = report(tags_article(article))
    msgs = tagged(rep.fatal, "tag-print")
    assert len(msgs) == 1 and "`Art.other`" in msgs[0] and "thm:a" in msgs[0]
    assert rep.stats["tagged_unprinted"] == 1


def test_every_tag_fails_on_a_printed_name_outside_the_boundary(article):
    guard = GUARD + (
        "\n/-- info: 'Art.other' depends on axioms: [Art.ax] -/\n"
        "#guard_msgs in\n#print axioms Art.other\n")
    # Art.ax is not in the boundary here, so the pin on a tagged name is refused
    rep = report(tags_article(article, guard=guard, trust=()))
    assert not tagged(rep.fatal, "tag-print")
    assert any("`Art.ax`" in m for m in tagged(rep.fatal, "axiom-pin"))


def test_every_tag_off_by_default(article):
    from fixtures.article import statement

    built(article)
    article.blueprint(statement(lean="Art.main, Art.other"))
    rep = report(article)
    assert rep.fatal == [] and "tagged" not in rep.stats


def test_every_tag_cli_exit_code(article):
    tags_article(article)
    rc, out, _ = run_cli("--root", str(article.root), "boundary")
    assert rc == 1 and "tag-print" in out
