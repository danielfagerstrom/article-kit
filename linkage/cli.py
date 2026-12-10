"""`linkage` — the article-repo command line.

    linkage check [--wiki PATH] [--emit-manifest PATH] [--require-render]
                  [--library-record PATH] [--library-article NAME]
    linkage paper
    linkage closure [--export PATH] [--json] [--stamp-export]
    linkage manifest [PATH] [--require-render]
    linkage demand [--wiki PATH]
    linkage release export [--module NAME] [--out DIR] [--doi DOI] [--build|--dry-run]
    linkage release zenodo {reserve,upload,status,publish,discard} --export DIR
    linkage prose register [PATHS...]
    linkage axioms [--check]
    linkage boundary [--strict-shadows] [--with-mathlib]
    linkage lean clones [--wiki PATH] [--max-clones N] [--allow NAME] [--allow-file PATH] [--json]
    linkage init [--slug SLUG]
    linkage parts [--json]
    linkage phase [--advance] [--record PATH]

Run from anywhere inside an article repo; the config is found by walking up to
`linkage.toml`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import artifacts, checks, closure, config, homes, leanclones, parse_latex
from . import manifest as manifest_mod
from . import release as release_mod
from . import zenodo as zenodo_mod
from .prose import register as prose_register


def _warn(msg: str) -> None:
    print(f"  warning: {msg}", file=sys.stderr)


def _load(root: Path | None):
    cfg = config.load(root)
    bp = parse_latex.parse(cfg)
    return cfg, bp


def _emit_manifest(cfg, bp, dest: Path, require_render: bool) -> int:
    cfg.require("blueprint", what="the manifest (a projection of the blueprint)")
    lean_names = artifacts.lean_declared_names(cfg)
    ledger = artifacts.ledger_entries(cfg)
    try:
        doc = manifest_mod.build(
            bp, cfg, lean_names, ledger, require_render=require_render, warn=_warn)
    except manifest_mod.ManifestError as e:
        print(f"MANIFEST EMIT FAILED: {e}", file=sys.stderr)
        return 2
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    n_lab = len(doc["labels"])
    n_proof = sum(1 for e in doc["labels"].values() if e["proof"] is not None)
    rendered = "rendered" if doc["render"] else "NOT rendered"
    print(f"Wrote manifest v{doc['manifest_version']} ({n_lab} labels, {n_proof} proofs, "
          f"{len(lean_names)} Lean decls, markdown {rendered}) → {dest}")
    return 0


def cmd_check(args) -> int:
    cfg, bp = _load(args.root)

    if args.emit_manifest:
        rc = _emit_manifest(cfg, bp, args.emit_manifest, args.require_render)
        if rc:
            return rc

    f = checks.run(
        bp, cfg,
        lean_names=artifacts.lean_declared_names(cfg),
        ledger=artifacts.ledger_entries(cfg),
        markers=artifacts.paper_markers(cfg),
        safe_commands=artifacts.render_safe_commands(cfg),
        control_chars=artifacts.control_chars(cfg),
        wiki=args.wiki,
        strict_shared=args.strict_shared,
        fresh_axioms=args.fresh_axioms,
        library_record=args.library_record or (
            Path(p) if (p := os.environ.get(homes.ENV_RECORD)) else None),
        library_article=args.library_article or os.environ.get(homes.ENV_ARTICLE),
    )

    # Framework-owned scaffolding must exist in the article tree (TeX resolves \input
    # against the source dir), so it is a copy; ADR-0008 says a copy owes detectable
    # divergence. Advisory, not fatal — an edited copy still builds, it just silently
    # stops tracking the framework.
    from . import scaffold
    for rel in scaffold.drift(cfg.root):
        f.advisory.append(
            f"[scaffold] {rel} differs from the framework's copy — edit it in the linkage "
            "repo and re-run `linkage init --sync`, or the change is lost on the next sync"
        )
    # The rules name the plugin's skills; without the plugin they point at nothing (hub Q-0544).
    enabled, where = scaffold.plugin_setting(cfg.root)
    if not enabled:
        f.advisory.append(
            f"[plugin] {where or '.claude/settings.json'} does not enable "
            f"`{scaffold.PLUGIN_KEY}` — the "
            "session rules name /article-kit:write, :release and :gate, which this repository's "
            "sessions then cannot see; merge the scaffold's `extraKnownMarketplaces` and "
            "`enabledPlugins` keys (article-kit docs/PLUGIN.md, 'What an article declares')"
        )
    # Instruction files hold instructions, not the record (ADR-0001). Advisory only.
    from . import shape
    f.advisory.extend(shape.check(cfg.root))
    # What the `[article]` table obliges: the parts its phase requires, no unlisted part's
    # directory, and on an anonymous repository the anonymity scan (ADR-0002).
    from . import article
    ap = article.problems(cfg)
    f.fatal.extend(ap.fatal)
    f.advisory.extend(ap.advisory)

    if args.pin_shared and (f.unpinned or f.proof_unpinned):
        shas = {n.label: n.shared_sha for n in bp.nodes if n.label}
        proof_shas = {n.label: n.shared_proof_sha for n in bp.nodes
                      if n.label and n.shared_proof_sha}
        keys = {f"{m.file}:{m.line}" for m in f.unpinned}
        proof_keys = {f"{m.file}:{m.line}" for m in f.proof_unpinned}
        n = artifacts.pin_shared(cfg, shas, only=keys,
                                 proof_shas=proof_shas, proof_only=proof_keys)
        print(f"Pinned {len(keys | proof_keys)} marker(s) across {n} file(s)"
              + (f" ({len(proof_keys)} with a proof sha)" if proof_keys else "")
              + "; re-run to verify.")
        return 0

    s = f.stats
    have = [p for p in config.PARTS if cfg.has(p)]
    if cfg.article.declared:
        # Said first: the declaration is what every check below was read against.
        later = [p for p in config.PARTS if cfg.listed(p) and not cfg.has(p)]
        print(f"Article: phase {cfg.phase() or '(none)'}; parts {', '.join(have) or 'none'}"
              + (f"; not yet {', '.join(later)}" if later else "")
              + (f"; never {', '.join(p for p in config.PARTS if not cfg.listed(p))}"
                 if set(config.PARTS) - cfg.article.parts else "")
              + ("; anonymous" if cfg.article.anonymous else "") + ".")
    elif cfg.absent - {"draft"}:
        # Said first, so that a reader of a paper-only (or early-phase) repository's output
        # knows why the blueprint and closure lines are not there (LINKAGE.md, "Absent parts").
        print(f"Parts: {', '.join(have) or 'none'}; absent: {', '.join(sorted(cfg.absent))} "
              f"({config.CONFIG_NAME} leaves them out) -- their checks are skipped.")
    _print_blueprint_stats(cfg, s)
    # The instruction budget's one number, printed under budget too: a dispatched session
    # runs `linkage check`, not `linkage shape` (PROCESS.md, 'Where each kind of text lives').
    print(shape.resident_summary(cfg.root))
    if cfg.has("blueprint"):
        _print_closure_stats(cfg, s)
    for a in f.advisory:
        print("  advisory " + a)
    if f.fatal:
        print(f"\nLINKAGE CHECK FAILED: {len(f.fatal)} problem(s)\n")
        for p in f.fatal:
            print("  FAIL " + p)
        return 1
    print("\nLINKAGE CHECK OK: all in-repo Lean / ledger / paper edges are consistent.")
    return 0


def _print_blueprint_stats(cfg, s) -> None:
    if not cfg.has("blueprint"):
        if s["paper_shared"]:
            print(f"Paper: {s['paper_shared']} shared-statement marker(s) with no blueprint "
                  "to share with.")
        return
    drift, verb = s.get("shared_drift", 0), s.get("shared_verbatim", 0)
    trk, noenv = s.get("shared_tracked", 0), s.get("shared_no_env", 0)
    # Both flags, because leanblueprint colours the graph from both and they can
    # disagree (check 10): a statement-only \leanok paints green-on-blue, which the
    # legend reads as not done.
    print(f"Blueprint: {s['nodes']} statement nodes ({s['leanok']} \\leanok, "
          f"{s['leanok_proofs']} with a \\leanok proof), "
          f"{s['ledger_refs']} ledger refs, {s['paper_shared']} paper shared-statements "
          f"({verb} verbatim, {trk} tracked by sha, {drift} needing attention"
          + (f", {noenv} on prose" if noenv else "") + ").")


def _print_closure_stats(cfg, s) -> None:
    unmatched = s.get("proof_unmatched", 0)
    if (pv := s.get("proof_verbatim", 0) + s.get("proof_tracked", 0)
            + s.get("proof_drift", 0)) or unmatched:
        # Only when a shared statement's node carries a proof of record; advisory under
        # every flag (check 3d). Unmatched proofs are not among the `pv` compared, since
        # there is nothing on the paper side yet to compare against.
        print(f"  shared proofs: {pv} compared ({s['proof_verbatim']} verbatim, "
              f"{s['proof_tracked']} tracked by sha, {s['proof_drift']} to re-read)"
              + (f", {unmatched} unmatched" if unmatched else "") + ".")
    if len(cfg.papers) > 1:
        # One line per paper only when there is more than one: with a single directory
        # it would repeat the count just printed.
        print("  papers: " + ", ".join(f"{d} ({n})"
                                       for d, n in s["paper_shared_by_dir"].items()))
    print(f"Dependency closure: {s['reached_unproved']} statement(s) proved nowhere reached "
          f"by a \\leanok node, {s['reached_on_paper']} proved on paper only; "
          f"{len(s['unproved'])} [T] statement(s) proved nowhere in all "
          f"({', '.join(s['unproved']) or 'none'}).")
    print("  (the fatal walk traverses [A] nodes; the advisory's dependent counts stop at "
          "them -- LINKAGE.md rule 8)")
    if (tb := s.get("trust_base", {})).get("regions"):
        # Only for a paper carrying the marker, so every other article's output is unchanged.
        print(f"Trust base: {tb['regions']} marked subsection(s), {tb['claims']} status "
              f"claim(s), {tb['blocks']} printed axioms block(s) read (LINKAGE.md rule 13).")
    # Only for an article requiring a shared library that carries a record of homes, or
    # one that predates it; every other article's output is unchanged (rule 15).
    if line := homes.summary(s.get("homes", {})):
        print(line)
    for note in s.get("homes_notes", ()):
        print(f"Library homes: {note} (LINKAGE.md rule 15).")


def cmd_paper(args) -> int:
    """The deterministic paper lint — the paper sources, not the blueprint's edges."""
    from . import paper
    cfg = config.load(args.root)
    f = paper.lint(cfg)
    s = f.stats
    where = ", ".join(d.relative_to(cfg.root).as_posix() for d in cfg.papers)
    print(f"Paper: {s['files']} source file(s) under {where}, "
          f"{s['statements']} numbered result(s), {s['refs']} reference(s), "
          f"{s['cites']} cite key(s) against "
          f"{', '.join(s['bib_files']) or 'no .bib'}.")
    multi = len(cfg.papers) > 1
    for p in s["papers"]:
        prefix = f"{p['dir']}: " if multi else ""
        if p["main"]:
            words = p["abstract_words"]
            print(f"  {prefix}main document {p['main']}: abstract {words} word(s), "
                  f"{4 - len(p['missing_declarations'])}/4 declarations, "
                  f"{p['tags_checked']} hand-written \\tag(s) checked.")
        else:
            # A directory of section fragments is a normal state (a module still being
            # assembled, the scaffold smoke article), not a paper missing its front
            # matter.
            print(f"  {prefix}no main document (no \\begin{{document}}) — the "
                  "declarations, the abstract and the \\tag numbering are not checked")
    for a in f.advisory:
        print("  advisory " + a)
    if f.fatal:
        print(f"\nPAPER LINT FAILED: {len(f.fatal)} problem(s)\n")
        for p in f.fatal:
            print("  FAIL " + p)
        return 1
    print("\nPAPER LINT OK: every reference, cite key, item pointer and \\tag resolves.")
    return 0


def cmd_citations(args) -> int:
    """Every citation of the paper sources: the list the citation audit (pass 7) reads from."""
    from . import citations
    cfg = config.load(args.root)
    rows = citations.inventory(cfg)
    if args.inventory:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
    else:
        located = sum(1 for r in rows if r["locator"])
        print(f"Citations: {len(rows)} in the paper sources, {located} with a locator "
              f"(`--inventory` lists them as JSON).")
    return 0


def cmd_closure(args) -> int:
    r"""Diff each \leanok node's inferred constant closure against its \uses{} (advisory).

    Always exit 0 when it could answer: this is an audit, not a gate. Its two directions
    have genuine false positives (a `simp` set, an instance, notation), so failing CI on
    them would buy a waiver rather than a fix -- the same argument that made rule 4's text
    comparison advisory until `--strict-shared`. Exit 2 only when the tooling could not
    answer at all (an unreadable export).
    """
    cfg, bp = _load(args.root)
    cfg.require("blueprint", "lean", what="`linkage closure`")
    if args.stamp_export:
        path = closure.stamp_export(cfg, args.export)
        print(f"Stamped {path.name} with the digest of the Lean sources under "
              f"{cfg.lean.name}/ -- `linkage check` fails once they change.")
        return 0
    index, route = closure.build_index(cfg, args.export)
    a = closure.audit(bp, cfg, index)
    s = a.stats
    if args.json:
        print(json.dumps({"route": route, "advisory": a.advisory, **s}, indent=2))
        return 0
    print(f"Inferred uses: {s['declarations']} declaration(s) indexed under {cfg.lean.name}/ "
          f"by {route}; {s['audited']} \\leanok node(s) with a \\lean{{}} tag audited.")
    for line in a.advisory:
        print("  advisory " + line)
    print(f"\n{s['declared_gaps']} \\uses target(s) not in the inferred closure, "
          f"{s['inferred_gaps']} inferred dependenc(ies) no \\uses path reaches, "
          f"{len(s['empty'])} proved node(s) citing nothing of ours, "
          f"{len(s['orphans'])} lemma(s) used by nothing"
          + (f", {len(s['unlocatable'])} node(s) whose declaration could not be read"
             if s["unlocatable"] else "") + ".")
    print("  (advisory by construction: uses through a simp set, an instance or notation "
          "are invisible to the source scan -- LINKAGE.md rule 11)")
    return 0


def cmd_manifest(args) -> int:
    cfg, bp = _load(args.root)
    dest = args.path or (cfg.root / manifest_mod.default_filename(cfg.slug))
    return _emit_manifest(cfg, bp, dest, args.require_render)


def cmd_demand(args) -> int:
    from . import demand
    return demand.main(args)


def cmd_axioms(args) -> int:
    """Print the trust-boundary allowlist; verify each entry is grounded in the ledger."""
    from . import trust
    cfg = config.load(args.root)
    cfg.require("blueprint", "lean", what="`linkage axioms`")
    names = trust.declared(cfg)
    if not names and not trust.trust_file(cfg).is_file():
        print(f"no {trust.trust_file(cfg).name} — the trust-boundary guard has nothing to "
              "check; create it naming this article's interface axioms", file=sys.stderr)
        return 0 if not args.check else 1
    # An existing file that declares nothing is the ideal state, not a missing one: the
    # article's headline theorems rest on Lean core alone. (Until 2026-09-07 this case was
    # conflated with the absent file and failed a freshly scaffolded article's Lean CI.)
    if bad := trust.ungrounded(cfg):
        print(f"TRUST BOUNDARY: {len(bad)} declared axiom(s) that no {cfg.axioms.name} entry "
              f"mentions in a **Lean:** segment — declared but never reviewed:", file=sys.stderr)
        for b in bad:
            print(f"  {b}", file=sys.stderr)
        return 1
    # Another module's boundary, by reference (Q-0298): resolved at the manifest's pin, and
    # reported apart from this article's own names because this ledger does not ground them.
    res = trust.resolve(cfg)
    if res.errors:
        print(f"TRUST BOUNDARY: {len(res.errors)} include(s) that do not resolve against "
              f"lake-manifest.json -- refused, admitting nothing:", file=sys.stderr)
        for e in res.errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    for inc in res.included:
        via = f", included by {inc.via}" if inc.via else ""
        print(f"included: {len(inc.names)} name(s) of {inc.package} @ {inc.rev} "
              f"({inc.commit[:12]}) {inc.path}{via} -- another module's boundary, grounded in "
              f"its own ledger:", file=sys.stderr)
        for n in inc.names:
            print(f"  {n}", file=sys.stderr)
    if args.check:
        errors, advisories = trust.missing_verbatim(cfg)
        companion = cfg.axioms_verbatim.relative_to(cfg.root).as_posix()
        if advisories:
            print(f"advisory: {len(advisories)} unadmitted entr(ies) with no source "
                  f"transcription ({', '.join(advisories)}) — add a **Verbatim:** block or a "
                  f"section in {companion}", file=sys.stderr)
        if errors:
            print(f"TRUST BOUNDARY: {len(errors)} entr(ies) grounding an admitted interface "
                  f"have no source transcription (LINKAGE.md rule 5) — neither a "
                  f"**Verbatim:** block nor a same-id section in {companion}:", file=sys.stderr)
            for e in errors:
                print(f"  {e}", file=sys.stderr)
            return 1
        print(f"trust boundary OK: {len(names)} interface axiom(s), all grounded in "
              f"{cfg.axioms.name}" + (f"; {len(res.names)} included from "
              f"{len(res.included)} required module boundar(ies)" if res.included else "")
              + ".", file=sys.stderr)
    for n in trust.allowlist(cfg, res):
        print(n)
    return 0


def cmd_boundary(args) -> int:
    """The boundary harness: axiom pins, positive probes, adversarial goals, shadowing.

    A sibling of `linkage axioms --check`, not a flag on it: that command's *stdout is
    the allowlist* CI redirects into a file, so anything printed there would be read as
    an allowed axiom name.
    """
    from . import boundary
    cfg = config.load(args.root)
    rep = boundary.run(cfg, strict_shadows=args.strict_shadows,
                       with_mathlib=args.with_mathlib)
    if not rep.stats.get("configured"):
        print("no `[boundary]` table in linkage.toml — the boundary harness is not "
              "configured for this article; see docs/LINKAGE.md rule 5.", file=sys.stderr)
        return 0
    s = rep.stats
    print(f"Boundary harness: {s.get('headline', 0)} headline declaration(s), "
          f"{s.get('pins', 0)} pinned axiom block(s), {s.get('probes', 0)} probe(s), "
          f"{s.get('adversarial', 0)} adversarial goal(s), "
          f"{s.get('shadows', 0)} name collision(s)."
          + (f" {s['tagged']} tagged name(s), {s['tagged_unprinted']} unprinted."
             if "tagged" in s else ""))
    for a in rep.advisory:
        print("  advisory " + a)
    if rep.fatal:
        print(f"\nBOUNDARY HARNESS FAILED: {len(rep.fatal)} problem(s)\n")
        for p in rep.fatal:
            print("  FAIL " + p)
        return 1
    print("\nBOUNDARY HARNESS OK: every headline result is pinned, probed and "
          "un-shadowed, and every adversarial goal is still unprovable.")
    return 0


def cmd_lean_clones(args) -> int:
    """Cross-repository clones between the constellation's Lean members (config-free).

    Exit 0 when the clones not named in the exception list are within `--max-clones`,
    1 above it, 2 when the members could not be found or compared.
    """
    vault = leanclones.resolve_vault(args.wiki)
    members, skipped = leanclones.find_members(vault, args.dev_root)
    allow = list(args.allow or [])
    for f in args.allow_file or []:
        allow.extend(leanclones.read_allow(f))
    rep = leanclones.run(members, max_clones=args.max_clones, allow=allow,
                         min_tokens=args.min_tokens, skipped=skipped)
    if args.json:
        print(json.dumps(rep.to_json(), indent=2, ensure_ascii=False))
    else:
        print("\n".join(leanclones.render(rep)))
    if not rep.ok:
        print(f"\nLEAN CLONE CHECK FAILED: {rep.counted} clone(s) not in the exception list, "
              f"{rep.max_clones} allowed", file=sys.stderr)
        return 1
    if not args.json:
        print(f"\nLEAN CLONE CHECK OK: {rep.counted} clone(s) not in the exception list "
              f"(<= {rep.max_clones}).")
    return 0


def cmd_packages(args) -> int:
    """Report the shared Lake packages this article needs, for a toolchain-free fetch."""
    cfg = config.load(args.root)
    rows = artifacts.lake_package_sources(cfg)
    if not rows:
        return 0
    missing = 0
    for r in rows:
        if args.missing_only and r["present"]:
            continue
        if not r["present"]:
            missing += 1
        if not r["url"] or not r["rev"]:
            print(f"{r['name']}: not resolved in lake-manifest.json — run `lake update "
                  f"{r['name']}`", file=sys.stderr)
            return 1
        print(f"{r['name']}	{r['url']}	{r['rev']}	{r['dest']}")
    if args.missing_only and missing:
        print(f"{missing} shared package(s) not checked out", file=sys.stderr)
    return 0


def cmd_prose_extract(args) -> int:
    """Dump the prose extraction. Config-free: it takes bare paths, so it also runs
    over the baseline corpus, which lives outside any article repo."""
    from .prose import show
    return show.main(args)


def cmd_prose_baseline(args) -> int:
    from .prose import corpus, measure
    bases, stats = corpus.build(warn=_warn)
    for b in bases:
        f = b.features
        print(f"{b.name:<8} {len(b.sources):>2} sources  {f.words:>7}w  "
              f"{f.sentences:>5} sentences   carries: {', '.join(b.supports)}")
        for s in stats[b.name]:
            note = ""
            if s.repaired.get("reflow", {}).get("blocks joined"):
                r = s.repaired
                note = (f"  [repaired: {sum(r['running heads'].values())} heads, "
                        f"{sum(r['dehyphenated'].values())} hyphens, "
                        f"{r['reflow']['blocks joined']} rejoins]")
            print(f"    {s.key[:44]:<46}{s.words:>7}w  residue {s.residue:>5.1%}{note}")
    for k, why in corpus.GENRE_REJECTED.items():
        print(f"  rejected  {k[:44]:<46}{why}")
    measure.save(bases, args.out)
    print(f"\nwrote {args.out}")
    return 0


def cmd_prose_stats(args) -> int:
    from .prose import measure, report
    if not args.baseline.exists():
        print(f"no baseline at {args.baseline} — run `linkage prose baseline` first",
              file=sys.stderr)
        return 2
    bases, stamp = measure.load(args.baseline)
    stale = measure.baseline_staleness(stamp)
    paths = [Path(p) for p in args.paths]
    if args.instances:
        if args.instances not in measure.ALL_FEATURES:
            print(f"unknown family {args.instances!r}; one of: "
                  f"{', '.join(measure.ALL_FEATURES)}", file=sys.stderr)
            return 2
        print("\n".join(report.instances(paths, args.instances)))
        return 0
    from .prose.extract import extract
    blocks = [b for p in paths for b in extract(p).blocks]
    f = measure.features(blocks)
    # Above the table, not below it: a stale baseline makes every ratio in the report
    # a comparison between two different measurements, and a warning printed after
    # the numbers is a warning nobody reads.
    if stale:
        print(f"  !! {stale}\n", file=sys.stderr)
    print(f"  {f.words} words of connective prose, {f.sentences} sentences, "
          f"over {len(paths)} file(s)\n")
    print("\n".join(report.compare(f, bases)))
    print("\n".join(report.sentence_shape(f, bases)))
    print("\n".join(report.per_section(paths, bases)))
    return 0


def cmd_prose_register(args) -> int:
    """The restraint-budget counts by zone, over the module's paper (or the files given)."""
    from .prose import register
    if args.paths:
        files = [Path(p) for p in args.paths]
    else:
        cfg = config.load(args.root)
        paper = cfg.root / cfg.module(args.module).paper if cfg.modules else cfg.papers[0]
        files = register.sources(paper)
        if not files:
            print(f"no .tex sources under {paper} besides main.tex", file=sys.stderr)
            return 2
    print("\n".join(register.report(files, args.runs, args.long_at, args.asks,
                                    args.enumerations, args.terms)))
    return 0


def cmd_release_export(args) -> int:
    from . import release
    cfg = config.load(args.root)
    cfg.require("blueprint", "lean", what="the verification export")
    if not args.dry_run and not args.out:
        print("EXPORT ERROR: --out is required unless --dry-run", file=sys.stderr)
        return 2
    return release.export(cfg, args)


def cmd_release_guard_check(args) -> int:
    return release_mod.guard_check(Path(args.export))


def cmd_release_zenodo(args) -> int:
    from . import zenodo
    return zenodo.main(args)
def cmd_review(args) -> int:
    """Pool the reviewers' flags and rank them by how many reviews found each.

    Config-free, like `prose`: it takes bare paths and a `--base` the flags' repo-relative
    `file` fields resolve against, so one aggregate can be run over reviews collected
    outside the article checkout. Exit 1 on any malformed record — the anchor rule and the
    section-contract declaration are worth enforcing, or they decay into good intentions.
    """
    from . import review
    base = (args.base or args.root or Path.cwd()).resolve()
    doc, lines, rc = review.aggregate([Path(p) for p in args.paths], base, top=args.top)
    if args.json:
        print(json.dumps(doc, indent=2, ensure_ascii=False))
    else:
        print("\n".join(lines))
    if rc:
        print(f"\nREVIEW AGGREGATE: {len(doc['malformed'])} malformed record(s) — the "
              "flags above are what survived", file=sys.stderr)
    return rc


def cmd_shape(args) -> int:
    from . import shape
    root = (args.dir or args.root or Path.cwd()).resolve()
    found = shape.check(root)
    for a in found:
        print("  advisory " + a)
    print("\n" + shape.resident_summary(root))
    print(f"shape: {len(found)} advisory(ies) under {root}")
    return 0


def cmd_pins(args) -> int:
    from . import pins
    found = pins.check(args.root or Path.cwd())
    for p in found:
        print("  FAIL " + p)
    if found:
        print(f"\nPIN CHECK FAILED: {len(found)} call(s) not at a release")
        return 1
    print("PIN CHECK OK: every article-kit workflow call is at a release.")
    return 0


def cmd_parts(args) -> int:
    """The declaration (ADR-0002): the parts, which exist, the phase, and the CI's jobs."""
    from . import article
    cfg = config.load(args.root)
    doc = article.projection(cfg)
    if args.json:
        print(json.dumps(doc, indent=2, ensure_ascii=False))
        return 0
    print(f"{cfg.slug}: " + ("declared" if doc["declared"] else
                             "no [article] table; parts inferred from the tree"))
    print(f"  phase:   {doc['phase'] or '(none)'}")
    print(f"  parts:   {', '.join(doc['parts']) or 'none'} "
          f"(present: {', '.join(doc['present']) or 'none'})")
    for m in doc["modules"]:
        if m["phase"] or m["site"]:
            print(f"  module {m['name']}: phase {m['phase'] or '-'}, site {m['site'] or '-'}")
    print(f"  site:    {', '.join(doc['sites']) or 'none'}"
          + ("; anonymous" if doc["anonymous"] else ""))
    if doc["cites"]:
        print(f"  cites:   {', '.join(doc['cites'])}")
    print("  jobs:    " + ", ".join(k for k, v in doc["jobs"].items() if v))
    return 0


def _check_fatal(cfg) -> list[str]:
    """`linkage check`'s failures, run in-process with its defaults (for `linkage phase`)."""
    from . import article
    bp = parse_latex.parse(cfg)
    f = checks.run(
        bp, cfg,
        lean_names=artifacts.lean_declared_names(cfg),
        ledger=artifacts.ledger_entries(cfg),
        markers=artifacts.paper_markers(cfg),
        safe_commands=artifacts.render_safe_commands(cfg),
        control_chars=artifacts.control_chars(cfg),
    )
    return f.fatal + article.problems(cfg).fatal


def cmd_phase(args) -> int:
    """Where the repository stands, what the next phase lacks, and `--advance` to it."""
    from . import article, scaffold
    cfg = config.load(args.root)
    if not cfg.article.declared:
        raise config.ConfigError(
            f"{config.CONFIG_NAME} has no `[article]` table -- declare the parts and the phase "
            "first (LINKAGE.md, \"Parts and phase\")")
    if cfg.article.phase is None:
        for m in cfg.modules:
            print(f"module {m.name}: phase {m.phase or '(none)'}")
        if args.advance:
            raise config.ConfigError(
                "the phases are per module here: edit the module's `phase` in "
                f"{config.CONFIG_NAME} by hand, after `linkage check` passes")
        return 0
    cur = cfg.article.phase
    nxt = article.next_phase(cur)
    print(f"Phase: {cur} (PROCESS.md § {article.SECTION[cur]}).")
    if nxt is None:
        print("  The last phase: nothing follows.")
        return 0
    lacks = article.entry_lacks(cfg, nxt, args.record, _check_fatal(cfg))
    print(f"Next:  {nxt} (PROCESS.md § {article.SECTION[nxt]}).")
    for item in lacks:
        print(f"  lacks {item}")
    if not lacks:
        print("  nothing lacking.")
    if not args.advance:
        return 0
    if lacks:
        print(f"\nPHASE NOT ADVANCED: {len(lacks)} condition(s) open.")
        return 1
    toml = cfg.root / config.CONFIG_NAME
    toml.write_bytes(article.set_phase(toml.read_text(encoding="utf-8"), nxt)
                     .encode("utf-8"))
    print(f"\nAdvanced to {nxt}. Syncing the framework files of the parts it has:")
    return scaffold.init(cfg.root, slug=cfg.slug, sync=True)


def cmd_init(args) -> int:
    from . import scaffold
    root = args.root or Path.cwd()
    if args.rev and not args.check:
        print("linkage init: --rev needs --check", file=sys.stderr)
        return 2
    if args.check:
        if not args.sync:
            print("linkage init: --check needs --sync", file=sys.stderr)
            return 2
        return scaffold.check(root, rev=args.rev)   # before the config: a broken linkage.toml must not stop it
    slug = args.slug
    if slug is None:
        # --sync inside an existing article: take the slug from its config
        # (only the slug: a paper-only repository has none of the artifact paths)
        slug = config.load(root, validate=False).slug
    subs = {k: v for k, v in (
        ("TITLE", args.title), ("GITHUB", args.github),
        ("HOME", args.home), ("DOCHOME", args.dochome)) if v}
    return scaffold.init(root, slug=slug, subs=subs, sync=args.sync)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="linkage", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=None,
                    help="article repo root (default: walk up to linkage.toml)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("parts", help="the [article] declaration: parts, phase, site, and "
                                      "the CI's jobs (ADR-0002)")
    pa.add_argument("--json", action="store_true",
                    help="the projection the CI reads and manifest.yml writes into the hub")
    pa.set_defaults(func=cmd_parts)
    ph = sub.add_parser("phase", help="the phase, what the next one lacks; --advance to it")
    ph.add_argument("--advance", action="store_true",
                    help="move to the next phase when nothing is lacking, then --sync")
    ph.add_argument("--record", type=Path, metavar="PATH",
                    help="a record of the judgement the next phase needs (the author's "
                         "approval of the skeleton, before `proving`), relative to the root")
    ph.set_defaults(func=cmd_phase)

    c = sub.add_parser("check", help="verify every blueprint/Lean/ledger/paper edge")
    c.add_argument("--wiki", type=Path,
                   help="path to the Notes wiki (enables \\notes{} checking)")
    c.add_argument("--emit-manifest", type=Path, metavar="PATH",
                   help="also write the blueprint manifest the wiki reads")
    c.add_argument("--pin-shared", action="store_true",
                   help="record in each paper marker the sha of every blueprint node it "
                        "renders editorially, so a later blueprint edit surfaces as stale "
                        "rather than diverging silently; likewise (`+<sha>`) the proof sha "
                        "of every node whose proof the paper prints differently")
    c.add_argument("--strict-shared", action="store_true",
                   help="fail (exit 1) on a paper statement that has drifted from the "
                        "blueprint node it declares it shares, instead of reporting it as "
                        "an advisory -- for CI, once an article's existing drift is cleared")
    c.add_argument("--fresh-axioms", action="store_true",
                   help="also run `#print axioms` through Lean (`lake env lean`) for every "
                        "declaration a trust-base subsection prints, and fail where the "
                        "printed block differs -- needs a built Lean project (rule 13)")
    c.add_argument("--library-record", type=Path, metavar="PATH",
                   help="read the shared library's record of homes (its "
                        "site/library/data.json) from PATH instead of the revision the lake "
                        "manifest pins -- for a run against a library revision no article "
                        f"pins yet (rule 15; also ${homes.ENV_RECORD})")
    c.add_argument("--library-article", metavar="NAME",
                   help="the name the library's record knows this article by, when it is "
                        "not linkage.toml's `library_article` or `slug` (rule 15; also "
                        f"${homes.ENV_ARTICLE})")
    c.add_argument("--require-render", action="store_true",
                   help="fail (exit 2) unless the pinned pandoc renders every label — for "
                        "CI, where a manifest without transclusion fields must never reach "
                        "the hub")
    c.set_defaults(func=cmd_check)

    pp = sub.add_parser("paper", help="the deterministic paper lint: references, cite "
                                      "keys, item pointers, \\tag numbering, the "
                                      "declarations and the abstract")
    pp.set_defaults(func=cmd_paper)
    ci = sub.add_parser("citations", help="every citation of the paper sources, with its "
                                          "locator and paragraph (the citation audit's list)")
    ci.add_argument("--inventory", action="store_true",
                    help="JSON, one row per citation: file, line, key, module (of a \\prog), "
                         "form, locator, paragraph, zone (prose | shared-statement), "
                         "blueprint node")
    ci.set_defaults(func=cmd_citations)
    cl = sub.add_parser("closure", help="audit each \\leanok node's \\uses{} against what "
                                        "its Lean declaration actually cites (advisory)")
    cl.add_argument("--export", type=Path, metavar="PATH",
                    help="a Lean-side constant map {decl: [constants]} to believe instead "
                         "of scanning the declaration sources (default: paths.lean_uses, "
                         "when that file exists)")
    cl.add_argument("--json", action="store_true", help="machine-readable output")
    cl.add_argument("--stamp-export", action="store_true",
                    help="record the digest of the Lean sources in the export, so `linkage "
                         "check` fails when they change after it was generated; then stop")
    cl.set_defaults(func=cmd_closure)

    m = sub.add_parser("manifest", help="write the manifest only")
    m.add_argument("path", nargs="?", type=Path, default=None,
                   help="destination (default: ./blueprint-manifest-<slug>.json)")
    m.add_argument("--require-render", action="store_true")
    m.set_defaults(func=cmd_manifest)

    d = sub.add_parser("demand", help="unproved blueprint nodes the hub is asking for")
    d.add_argument("--wiki", type=Path, help="path to the Notes wiki")
    d.add_argument("--json", action="store_true", help="machine-readable output")
    d.set_defaults(func=cmd_demand)

    x = sub.add_parser("axioms", help="the trust-boundary allowlist (Lean core + interfaces + "
                                          "included boundaries)")
    x.add_argument("--check", action="store_true",
                   help="also report the grounding verdict on stderr; fail if the "
                        "declaration file is missing")
    x.set_defaults(func=cmd_axioms)

    b = sub.add_parser("boundary",
                       help="the boundary harness: per-theorem axiom pins, positive "
                            "probes, adversarial goals, shadowed definitions")
    b.add_argument("--strict-shadows", action="store_true",
                   help="fail (exit 1) on a declaration sharing a name with a standard "
                        "notion, instead of reporting it as an advisory -- for CI, once "
                        "an article's existing collisions are named in [boundary.shadows]")
    b.add_argument("--with-mathlib", action="store_true",
                   help="also treat every declaration in a checked-out Mathlib as a "
                        "standard notion (reads thousands of files; a deliberate run, "
                        "not a per-push check)")
    b.set_defaults(func=cmd_boundary)

    ln = sub.add_parser("lean", help="checks across the constellation's Lean members")
    lsub = ln.add_subparsers(dest="lean_cmd", required=True)
    lc = lsub.add_parser("clones", help="declarations copied between Lean members, anchored on "
                                        "statement text (needs the member checkouts)",
                         description=leanclones.__doc__,
                         formatter_class=argparse.RawDescriptionHelpFormatter)
    lc.add_argument("--wiki", type=Path, help="path to the Notes vault, whose constellation.json "
                                              "names the members (default: $WIKI_VAULT)")
    lc.add_argument("--dev-root", type=Path, default=None,
                    help="where the members are checked out (default: the manifest's "
                         "workspace.root)")
    lc.add_argument("--max-clones", type=int, default=0, metavar="N",
                    help="fail (exit 1) above this many clones outside the exception list "
                         "(default 0)")
    lc.add_argument("--allow", action="append", metavar="NAME",
                    help="a declaration name whose clones are accepted; repeatable")
    lc.add_argument("--allow-file", action="append", type=Path, metavar="PATH",
                    help="a file of such names, one per line, `#` for the reason; repeatable")
    lc.add_argument("--min-tokens", type=int, default=leanclones.DEFAULT_MIN_TOKENS, metavar="N",
                    help="a theorem statement shorter than this is anchored on the whole declaration "
                         "(default %(default)s)")
    lc.add_argument("--json", action="store_true", help="machine-readable output")
    lc.set_defaults(func=cmd_lean_clones)

    k = sub.add_parser("packages", help="shared Lake packages: name, url, rev, destination")
    k.add_argument("--missing-only", action="store_true",
                   help="only those not already checked out")
    k.set_defaults(func=cmd_packages)

    p = sub.add_parser("prose", help="prose measurement over the paper sources")
    psub = p.add_subparsers(dest="prose_cmd", required=True)
    pe = psub.add_parser("extract", help="dump the extraction, for auditing it")
    pe.add_argument("paths", nargs="+", help=".tex sources")
    pe.add_argument("--kind", action="append",
                    help="only these block kinds (prose, statement, proof, "
                         "remark, abstract, list, heading); repeatable")
    pe.add_argument("--long-at", type=int, default=45,
                    help="mark sentences at or above this word count (default 45)")
    pe.set_defaults(func=cmd_prose_extract)

    pb = psub.add_parser("baseline", help="build the author + genre baseline profiles")
    pb.add_argument("--out", type=Path, default=Path("prose-baseline.json"))
    pb.set_defaults(func=cmd_prose_baseline)

    ps = psub.add_parser("stats", help="the report: rates against both baselines")
    ps.add_argument("paths", nargs="+", help=".tex sources")
    ps.add_argument("--baseline", type=Path, default=Path("prose-baseline.json"))
    ps.add_argument("--instances", metavar="FAMILY",
                    help="drill down: located occurrences of one family")
    ps.set_defaults(func=cmd_prose_stats)

    pr = psub.add_parser("register", help="restraint-budget counts (em-dashes, semicolons, "
                                          "'ask' for a requirement, long-sentence runs) by zone")
    pr.add_argument("paths", nargs="*", help=".tex sources (default: the module's paper)")
    pr.add_argument("--module", help="which `[[modules]]` table's paper to count "
                                     "(default: the only one)")
    pr.add_argument("--runs", action="store_true",
                    help="also locate runs of three or more long sentences in the prose zone")
    pr.add_argument("--asks", action="store_true",
                    help="also locate each 'ask' of a requirement (WRITING.md § 3: 'require')")
    pr.add_argument("--enumerations", action="store_true",
                    help="also locate each announced count, marked by form: 'questions' (a count "
                         "followed by bare questions) or 'count' ('Three results carry it.'), and "
                         "say where bare counts recur in a file (WRITING.md § 5; TALLY)")
    pr.add_argument("--terms", action="store_true",
                    help="also locate each \\emph term defined in prose and used in three or "
                         "more later statements: a numbered definition (WRITING.md § 3)")
    pr.add_argument("--long-at", type=int, default=prose_register.DEFAULT_LONG,
                    help="a sentence is long at this many words (default %(default)s)")
    pr.set_defaults(func=cmd_prose_register)

    r = sub.add_parser("release", help="the verification export and the Zenodo deposit")
    rsub = r.add_subparsers(dest="release_cmd", required=True)

    rx = rsub.add_parser("export", help="write a release's verification export",
                         description=release_mod.__doc__,
                         formatter_class=argparse.RawDescriptionHelpFormatter)
    rx.add_argument("--module", help="which `[[modules]]` table to export (default: the only one)")
    rx.add_argument("--out", help="export directory (a directory name under the dev root, for "
                                  "lake-store); not needed with --dry-run")
    rx.add_argument("--tag", help="release tag, named by the changelog entry "
                                  "(default: the module's `tag`)")
    rx.add_argument("--chapters", help="override the module's blueprint chapters, comma-separated "
                                       "two-digit prefixes of the blueprint's parts/")
    rx.add_argument("--roots", help="override the Lean modules the paper names directly, "
                                    "comma-separated; exported whatever the tags say")
    rx.add_argument("--doi", help="the version DOI reserved for this release "
                                  "(`linkage release zenodo reserve`): checked to be printed on "
                                  "the PDF's first page, and written into CITATION.cff")
    rx.add_argument("--date", help="the deposit date for .zenodo.json and CITATION.cff, "
                                   "YYYY-MM-DD (default: the changelog entry's own date, or "
                                   "today where the changelog names none)")
    rx.add_argument("--extra-notes", action="append", default=None, metavar="PATH",
                    help="a file or directory, relative to the dev root, exported under notes/ "
                         "with the same local-path redaction as --reviews (e.g. a triage note or "
                         "a response to a review the module's `records` does not cover); "
                         "repeatable, and added to the module's own `extra_notes`")
    rx.add_argument("--shared-nodes", choices=["omit", "whole"], default=None,
                    help="blueprint sources for nodes the paper transcribes from chapters outside "
                         "the release: `omit` ships the release's chapters only and reports the "
                         "dependency edges that then leave the export; `whole` ships those "
                         "chapters entire (default: the module's `shared_nodes`)")
    rx.add_argument("--draft", action="store_true",
                    help="export a build that is not a release (a test of the tooling, a sandbox "
                         "deposit): the release gate's faults are printed and the export is "
                         "written all the same, with a DRAFT file at its root that "
                         "`linkage release zenodo` refuses outside the sandbox")
    rx.add_argument("--cites", action="append", default=None, metavar="TAG",
                    help="a released tag (e.g. cone-v0.1) whose export this one cites: every "
                         "module of this export's closure that the tag's own export also carries "
                         "must be byte-identical to it (line endings normalized) or the run fails "
                         "and names it; repeatable; written into the README under the cited "
                         "release")
    rx.add_argument("--build", action="store_true",
                    help="lake-store link, lake build, run the guard, check the paper's block")
    rx.add_argument("--dry-run", action="store_true",
                    help="print the closure, regenerate the Lean tree's INDEX.md, and stop (an existing INDEX.md "
                         "keeps its line endings and is left alone when only they would differ); "
                         "with --out, also list the files of DIR the export would remove")
    rx.set_defaults(func=cmd_release_export)

    rg = rsub.add_parser("guard-check",
                         help="check an axioms.txt built elsewhere against the paper's block "
                              "and the trust boundary")
    rg.add_argument("--export", required=True,
                    help="the export directory, holding the axioms.txt the guard wrote")
    rg.set_defaults(func=cmd_release_guard_check)

    rz = rsub.add_parser("zenodo", help="deposit an export on Zenodo (author-only steps)",
                         description=zenodo_mod.__doc__,
                         formatter_class=argparse.RawDescriptionHelpFormatter)
    rz.add_argument("step", choices=sorted(zenodo_mod.STEPS),
                    help="reserve a DOI, upload the files, show the draft, publish it "
                         "(irreversible), discard an unpublished draft, or set its default "
                         "preview to the PDF")
    rz.add_argument("--export", required=True, help="the export directory (forward slashes)")
    rz.add_argument("--sandbox", action="store_true",
                    help="reserve: use sandbox.zenodo.org (the later steps read the draft's own "
                         "state, so they need no flag)")
    rz.add_argument("--record", help="reserve: the id of the LATEST published version, to open a "
                                     "new version of it")
    rz.add_argument("--force", action="store_true",
                    help="reserve: open another draft although one is open")
    rz.add_argument("--tag", help="upload: the export repository's tag to archive as a zip")
    rz.add_argument("--file", action="append",
                    help="upload: upload these files instead of the defaults; preview: the "
                         "file to preview")
    rz.add_argument("--allow-file-order", action="store_true",
                    help="publish: go on although the draft's default preview is not the paper's PDF")
    rz.set_defaults(func=cmd_release_zenodo)
    rv = sub.add_parser("review", help="pool the draft-reviewer's flags across reviews "
                                       "and rank them by breadth (REVIEWER-CONTRACT.md)")
    rv.add_argument("paths", nargs="+", help="one JSONL file per review")
    rv.add_argument("--base", type=Path, default=None,
                    help="what the flags' repo-relative paths resolve against "
                         "(default: --root, else the current directory)")
    rv.add_argument("--json", action="store_true", help="machine-readable output")
    rv.add_argument("--top", type=int, default=10, metavar="N",
                    help="defects printed per layer; 0 for all (default 10 — a worklist "
                         "is incorporated in proportion to how short it is)")
    rv.set_defaults(func=cmd_review)

    sh = sub.add_parser("shape", help="instruction files that hold records (advisory; "
                                      "needs no linkage.toml)")
    sh.add_argument("dir", nargs="?", type=Path, default=None,
                    help="repository root (default: --root, else the current directory)")
    sh.set_defaults(func=cmd_shape)

    pn = sub.add_parser("pins", help="fail when an article-kit workflow is called at a branch "
                                     "(@main) instead of a release tag")
    pn.set_defaults(func=cmd_pins)

    i = sub.add_parser("init", help="scaffold linkage.toml + blueprint skeleton here")
    i.add_argument("--slug", help="satellite id, e.g. 'hcs' (omit with --sync)")
    i.add_argument("--sync", action="store_true",
                   help="refresh the framework-owned files only; leave article files alone")
    i.add_argument("--check", action="store_true",
                   help="with --sync: write nothing; list each framework-owned file that differs "
                        "from the scaffold and whose change it is; exit 1 on any difference")
    i.add_argument("--rev", metavar="REF",
                   help="with --sync --check: read the article's copies and sync stamp at this git "
                        "revision (git show), not the working tree; exit 2 on an unreadable REF")
    i.add_argument("--title", help="document title for the rendered web/print templates")
    i.add_argument("--github", help="the article repo's URL")
    i.add_argument("--home", help="published site URL")
    i.add_argument("--dochome", help="published API-docs URL")
    i.set_defaults(func=cmd_init)

    return ap


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except config.ConfigError as e:
        print(f"CONFIG ERROR: {e}", file=sys.stderr)
        return 2
    except artifacts.MissingLeanPackage as e:
        print(f"CONFIG ERROR: {e}", file=sys.stderr)
        return 2
    except release_mod.ReleaseError as e:
        print(f"EXPORT ERROR: {e}", file=sys.stderr)
    except closure.ExportError as e:
        print(f"CLOSURE INPUT ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
