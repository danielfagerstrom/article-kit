# Releasing a module

The rules every release follows, the checklist, and the order of the commands. General to every
article; what is the programme's (the manifest, the shared notation table, the paper labels, the
dependencies between modules, what the hub does) stays in the hub's `RELEASES.md`. Moved here from
the hub's `RELEASES.md` and Paper V's `notes/RELEASE-procedure.md` on 2026-09-21
([ADR-0001](../adr/0001-article-kit-owns-the-article-process.md)).

Articles are **modules**: focused, versioned, importing each other by reference. Preprints are
**releases**.

## Versioning the framework

article-kit is itself versioned, because every article calls its reusable workflows and installs
its CLI. The rhythm:

1. A framework change lands on `main` through a pull request; CI (`ruff`, `pytest`, the scaffolded
   article) is green. `CHANGELOG.md` gets its line under Unreleased in the same change.
2. It gets a tag when it is worth consuming: the Unreleased entry is headed `## vX.Y.Z — <date> —
   <title>`, the version is set to `X.Y.Z` in `pyproject.toml`, `linkage/__init__.py` and the `metadata` of
   `.claude-plugin/marketplace.json` (`tests/test_plugin.py` holds them equal), and the author tags
   the merge commit (`git tag vX.Y.Z <commit>`, `git push origin vX.Y.Z`). The plugin itself has no
   version string: its version is the commit, so every merge to `main` reaches an installed copy at
   the next refresh, not only a release (`docs/PLUGIN.md`, "How an installed copy stays current").
   The tags reached `v0.4.0` with every file still at `0.1.0`. Versions are `v0.x.y` until the framework is stable: a new check, workflow input or
   rule is a minor bump; a fix is a patch; anything that makes a passing article fail (a check
   turned from advisory to fatal, an input renamed) is a minor bump while `v0`, and says so in the
   changelog.
3. Each module moves its pin **when it next runs**, not when the tag appears: it changes the
   `@vX.Y.Z` of every `uses: …/article-kit/.github/workflows/…` and the `linkage_ref` input beside
   it, runs `linkage init --sync` for the rules, and reads the changelog entries between its old
   and new tag. Nothing is pushed to the modules by the framework.
4. The pin is held by a check: `linkage pins` fails on a call at `@main`, or a `linkage_ref` that is
   not a tag or a full sha, and belongs in each article's CI beside `linkage check`. A module never
   points at `@main`, not even to try an unreleased change; it pins the commit sha for that.

## The rules

1. **Self-contained and correct at its scope.** A release states its axioms, proves its theorems in
   full, marks every open item as open, and promises no sequel. It may *import* a result from
   another module by citing that module's released version and statement number. It may not depend
   on an unreleased draft. "Complete" is not a requirement; "nothing asserted beyond what is shown"
   is. A reference into an unreleased module is prose about further work with a
   `% TODO(module X): cite <label> when released` comment beside it, never a `\ref`.
2. **A changelog per module.** `CHANGELOG.md` at the repository root, one entry per release, saying
   what changed and why, and in particular which statements were renumbered, strengthened, weakened
   or withdrawn, so that a reader who cited an earlier version can see whether the citation still
   holds.
3. **The draft is frozen at the module's first release.** From then on the blueprint is the only
   text of record; draft syncs end.
4. **Prior art found after a release is recorded at once and cited in the next** (hub ADR-0017).
   Record it the day it is found, in the wiki note that owns the object, saying plainly what is
   prior and naming the location at the page. The release is not retracted and its text is not
   quietly edited; the citation rides the next release, with the changelog entry recording it. A
   source counts as read only **at the page, for the object in question**.
5. **What a released PDF prints is checked by the scripts, not by a reader of a checklist.** The
   first page carries the release date, the version and the version DOI; the export refuses a build
   that says "working draft" or lacks them. (Two first tags went on "working draft" builds with the
   checklist item already written.)
6. **A later version names its first release, and closes with a version history** (the author's
   decision, 2026-09-22). Priority is carried by the timestamped public record — each Zenodo version
   DOI with its date, arXiv-style — and per result: a theorem first appears in the version that adds
   it. The PDF travels alone, so a later version says both things itself, since the version and the
   first release are both facts about the same PDF and neither substitutes for the other:
   - **The date line names the first release.** For every version after the first, the frozen
     `\date{...}` reads: this version, its date and version DOI, then "first released as
     `<first version>`, `<date>` (DOI …)", with the concept DOI as the thing to cite. The first
     release's date line is as now (just the release form).
   - **A version history at the end of the paper, not on the first page** (a first-page footnote
     grows with every version, and a growing footnote is exactly the shape rule 5 exists to keep off
     the first page). An unnumbered section, placed **after the conclusions and before the
     references** (not an appendix: `PUBLICATION-TEMPLATE.md` § B.10 reserves appendices for long
     proofs, and version history is metadata about the record, read the way a reader looks for an
     errata note just before the bibliography, not a proof to check), one entry per version, newest
     first, substantive changes only: results added (with their statement numbers), results
     corrected or strengthened, the renumbering map when numbers moved (old → new, since versioned
     statement numbers are citable), and a change to the trust base (an axiom proved or added, a
     Lean refactor that changes what the machine-checked perimeter covers). Drawn from the module's
     `CHANGELOG.md` entries, reworded for a reader of the paper; the full history stays in
     `CHANGELOG.md`, git and Zenodo. A first release has no version history section. Template:
     [`scaffold/paper/version-history.tex.in`](../scaffold/paper/version-history.tex.in).

## The checklist

In order; a release is not done until the last item.

1. **Before anything is frozen.** The external rounds answered ([`PROCESS.md`](PROCESS.md) § 9);
   the scope audit and the citation audit done (§ 8); the AI statement's review paragraph,
   citation clause and figures updated (the figures by the rule of § 8 pass 5: the method of record
   rerun at the previous cut first, again at the freeze); the gates clean: `linkage check`, `linkage axioms --check`,
   the axiom guard with its exit code, the control-character check, the register counts. Every
   open item either closed or marked open in the text. Every interface admitted since the fidelity
   review has had its card. In a repository whose Lean serves more than one paper, also run
   `linkage release export --module <M> --dry-run` and read its closure against the statements the
   paper prints; do it early, before the paper's final read, so that separating the papers' Lean
   (the witness, probe and axiom-guard files, helper lemmas that live in the other paper's files)
   is not on the release's critical path. The affine repository's first export took 160 Lean files
   where the paper's statements needed 79, and the separation took a day after the final read.
2. **The changelog entry** headed `## <tag> — <date> — <title>`; the version chosen (`v0.x` while a
   preprint, `v1.0` at journal submission of *that module*). A multi-module repository prefixes its
   tags with the module (`cone-v0.1`), and the export carries the plain `vX.Y`. In such a
   repository the module table's `tag` is **the prefixed one** (`iso-v0.1`, `pyramids-v0.1`):
   `changelog_date` matches `## <tag> — DATE —` with the table's `tag` exactly, and a plain `v0.1`
   there dates the deposit the day of the export. The export's own plain tag is set by hand.
3. **Reserve the DOI** (author): the Zenodo deposit opened as a private draft through the API, which
   prints the DOI the PDF will carry. The first release creates the concept DOI; later ones are new
   versions under it. The token is the author's and stays in the author's terminal: an assistant
   never reads, stores or asks for it.
4. **Freeze the paper.** The `\date` in `main.tex` becomes the release form (date, version, DOI
   link); for a version after the first, it also names the first release (rule 6). The draft line is
   kept in a comment for the next cycle. For a version after the first, add this version's entry to
   the version history section (rule 6; `scaffold/paper/version-history.tex.in` on the first later
   version), reworded from the `CHANGELOG.md` entry already written in checklist item 2. The PDF is
   built into the paper's own directory and its first page — and, for a later version, the version
   history entry — read. Commit.
5. **Export, build, tag.** Where the repository stays private (it holds unreleased modules), the
   release is a **verification export**: a separate public repository holding the Lean modules the
   released statements rest on, the trust boundary and the ledger, the released blueprint chapters,
   the paper and its PDF, the process account and the reviews. The export is built from scratch
   and its guard must reproduce the paper's printed `#print axioms` block. Tag the release commit
   here, commit and tag the export; the public repository is created at the author's word.
   **A public, single-module repository needs no separate public export repository** (Paper I's
   `v1.1.0`, 2026-09-27): the repository itself is already what a reader would clone, so `<export>`
   is a local staging tree, tagged and read by the Zenodo commands but never pushed anywhere on its
   own. It still sits **beside the repository, under a name of its own** (`lake-store`'s link
   needs this — #31), not inside it or reusing its name.
   **Where the Lean build runs.** On the laptop or on the VM, as the author chooses (2026-11-23);
   the repository's handoff saying "the VM only" does not decide it. A large closure is long: the
   pyramids export built from scratch on the laptop in 41 minutes (3,771 jobs). Plan for it, and
   link the store first (`--build` does).
   A build that fails only on "failed to read file" (intact files in the shared store, a transient
   read failure; Paper VI's first build) is rerun by `--build`, up to 4 times (`BUILD_READ_RERUNS`), each only while every
   error is of that kind; it prints each rerun and its error count. Pyramids `v0.2` failed three
   runs in a row this way before the fourth passed. Any other error, or a failure after the
   fourth rerun, is a failure.
   **When the laptop build fails** (Paper II's `v0.1`: five builds on the same seven Mathlib
   `.olean.private` files, 2026-12-08), build the export on the VM (copy it over, link the store,
   `lake build`, `lake env lean CIAxiomGuard.lean > axioms.txt`; about six minutes there), copy
   `axioms.txt` back to the export's root and run
   `linkage release guard-check --export <export>`. It compares every `#print axioms` line the
   paper's verbatim blocks print with the guard's line, by declaration name (what `--build` does
   after its guard), and checks that every axiom listed is one of Lean's three or a name of the
   export's `blueprint/trust-boundary.txt`. It exits non-zero and names each declaration that
   differs, is missing from the guard, or rests on an axiom outside the boundary, and exits 2 when
   the paper prints no `#print axioms` block at all. A
   `--build-on vm` that does the copying too is not built.
6. **Deposit** (author): `reserve` a draft (checklist item 3), `upload` the PDF and a zip of the
   tagged tree — which also makes the PDF the draft's default preview — then read the draft
   deposit as a stranger would (title, abstract, creator with ORCID, licence, version, date,
   related identifiers, the PDF's first page), then `publish`. If the draft's metadata was lost or
   changed since, `metadata` sets it again from `.zenodo.json`, restores the records API's
   `pids.doi` if that left it empty, and sets the preview again; `preview` alone re-sets just the
   default preview. `status` and `publish` both read the draft back and print or refuse on what a
   deposit must carry (title, creators, resource type, the reserved DOI) — a check by the script,
   not only by eye, since a bad write can empty a draft that then reads fine to a stranger who
   never compares it against `.zenodo.json`. Record the version and concept DOIs in the changelog.
7. **The library.** The librarian deposits the PDF and markdown so later sessions read the release
   by citekey, and in the same dispatch reports what the library holds on the module's subjects
   that the module does not cite.
8. **The site.** A release that is not on the research site is not published where a reader
   looks. Three things, in this order:
   - **The export publishes its channel.** Give the export repository
     `.github/workflows/docs.yml` calling article-kit's reusable workflow with the module's
     `slug`, `channel: <version>`, `push_artifacts: false` (a frozen export's released PDF is
     already committed; a CI-built copy beside it invites a mistake), and the three R2 secrets
     (`R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `CLOUDFLARE_ACCOUNT_ID`). A paper with a
     supplement passes both roots, `paper_tex: paper/main.tex paper/supplement.tex`, and the
     channel serves `paper.pdf` and `paper.supplement.pdf` (see "A paper with a supplement"
     below). Dispatch it. The channel is **write-once**: a second successful run is refused,
     because a DOI names those bytes.
   - **The hub's `constellation.json` names it.** A whole repository's paper gets a `site`
     entry; a module of a multi-module repository gets one naming `module: <its slug>`, which
     takes the title, version, export and DOI from that module's record in `modules` rather
     than restating them. `site` is a list when a repository publishes more than one paper.
     **The `slug` is a permanent public URL** — reader-facing, chosen once, never reused.
   - **The routing table follows itself.** The hub's own `notify-site` workflow dispatches
     `research-site`'s `site-sync` on the push that changed `constellation.json` (and daily,
     as a safety net); `site-sync` regenerates `src/routes.json` and the generated pages from
     the hub's `main` (`npm run build`), commits that to `research-site`'s `main` naming the
     hub commit, deploys, and runs `npm run verify`, which fails the run if a channel the
     manifest promises does not answer. Nothing to run here: see the commit on
     `research-site`'s `main` (or the `site-sync` run in its Actions tab) to know it reached
     the site, and if it failed, read that run's log — a refused `site` block, or a verify
     that found a promised channel nobody wrote. Until the manifest names it, the channel
     exists and nothing serves it — which is the order to want, not a defect. **If the
     workflow cannot run** (the read-only deploy key is missing, a new export repository is
     not yet in `research-site`'s `EXPORT_REPOS`, Actions is down), the manual fallback, from
     a machine with the hub and the export repositories checked out: `npm run routes`,
     `npm run pages` (or `npm run build`, which is both), read the diff (it is the diff that
     publishes an article), commit, push; CI deploys. Then `npm run verify`.
9. **The hub**: the items of its `RELEASES.md` (the manifest pin and `release.latest`, the thread
   page, the programme page, the log, the citation check of importing modules, the postdoc round).
10. **Open the next cycle.** Restore the draft date line at the first edit after the release; move
   the module's records to `records/<module>/`; file the general lessons to article-kit's
   `WISHLIST.md`; rewrite `notes/HANDOFF.md` for the next module.

## The commands

The commands are `linkage`'s (ADR-0001 step 5; they were `spatial-hemigroup-scale-space`'s
`scripts/export-release.py` and `scripts/zenodo-release.py` until 2026-09-25). `<M>` is the
module's name in `linkage.toml` and `<export>` the export directory, forward slashes always:

```
linkage release export --module <M> --draft --out <export>   # a first export carries the metadata
linkage release zenodo reserve --export <export>             # author; prints the reserved DOI
#   date line and DOI into main.tex; build into the paper's directory; read page 1; commit
linkage release export --module <M> --doi 10.5281/zenodo.N --build --out <export>
#   tag here; commit and tag the export; create the public repository (author's word); push
#   (an export over an earlier one removes the files it no longer writes, keeping .git/, .lake/
#   and .zenodo-deposition.json, and never follows or removes a link; `--dry-run --out <export>`
#   lists what it would remove)
linkage release zenodo upload  --export <export> --tag v0.1
linkage release zenodo status  --export <export>
linkage release zenodo publish --export <export>             # author; cannot be undone
#   then the site (step 8), from the export repository and the hub:
gh workflow run docs.yml --repo <owner>/<export>             # writes the write-once release channel
#   add the site entry to the hub's constellation.json and push: research-site's site-sync
#   regenerates, commits, deploys and verifies itself (see the commit on its main, or its
#   Actions run, to know it reached the site). If it cannot run, the manual fallback:
npm run build && git add src/routes.json public/papers public/bibliography && git commit && git push
npm run verify                                                # then check every channel answers
```

**An appendix chapter** (`chapters = [..., "A1"]`, the part `parts/A1-line.tex`) is exported as the
development prints it: `content.tex` carries one `\appendix` before the first and the counter at
the letter's index, and the README names the blueprint's chapters and appendices. The dry run
lists a tagged declaration of a shared package (`paths.lean_packages`) as "in a shared package",
not among the declarations found in no module.

**The module's parameters are read from `linkage.toml`, not typed on the command line.** One
`[[modules]]` table per releasable module names its `chapters`, `paper` directory, `tag`, Lean
`roots`, `headline` declaration, `records` directory (the process account, the response plans and
the reviews the export carries recursively as `notes/`, with local paths redacted file by file; in
a git checkout only the files git tracks are exported, and each untracked file present is named in
the run's output and left out, so a paste or a review build's source archive left in a worktree
never reaches the public copy; a directory that is not a git checkout is copied whole, as git has
no tracked set to consult),
`extra_notes` (files or directories that are not a round's response plan — a triage note, a
response to a separate presentation review — exported under `notes/` the same way), `stem`,
`title`, `repo_url` and `related` identifiers; `[release]` names the creators, the licence and the
copyright line, which are the repository's and not a module's. `linkage release export --help`
lists the flags that override a parameter for one run (`--tag`, `--chapters`, `--roots`,
`--shared-nodes`, `--date`, `--extra-notes`), and
`spatial-hemigroup-scale-space`'s `records/cone/RELEASE-procedure.md` holds the command as run for
`cone-v0.1`, in the older spelling. A repository with one module needs no `--module`.

**Name `response_plans` in every module table.** Without it the export takes
`<records>/PLAN-review-response.md`, which in a repository whose records predate the module's
split can be another plan (a single draft's blind review). The dry run prints the plan it would
export, and says when that is the default; read the line.

**`--build` links the store itself.** The export must sit beside the repository; from a
session worktree the check reads the main checkout (the parent of git's common directory), so the
export goes beside that, not in `.claude/worktrees/`. `--build` calls `lake-store` from `PATH`
(or `lake-store.cmd`) and, failing both, `lake-store.py` through Python, found in `$WIKI_VAULT`
or `~/Documents/Notes`; the link is automatic. Only when none is found does it say to link by hand.

**A paper with a supplement** names it in its module table: `supplement = "supplement"` for a
`supplement.tex` built in the paper directory beside `main.tex`. The export then carries
`paper/supplement.pdf` and, at its root, `<stem>-<tag>.supplement.pdf` beside the paper's
`<stem>-<tag>.pdf`; the release gate reads the supplement's first page as it reads the paper's (no
draft line, the version, the DOI), so the supplement's `\date` line is frozen with the paper's;
and `linkage release zenodo upload` sends it as a further file after the paper's PDF, which names
the source zip and stays the default preview (the PDFs at the export's root are taken with the
paper's first, whatever their names sort to). The site's `docs.yml` serves the two as two PDFs:
its `paper_tex` (or an extra paper's `tex`, as a JSON list) names both roots, main first. The
roots are built in order and then once more, so that each finds the other's `.aux` when
`xr-hyper` reads it, and the first is published as `paper.pdf` (`<name>.pdf`), each further root
as `paper.supplement.pdf` (`<name>.<stem>.pdf`). One root builds as before; a `full.tex` that
holds the paper and the supplement as one document is not needed for the site. `extra_files`
names files or directories that the paper or a Lean header cites by path (a script that draws a
figure, a saved report): they are exported at the same relative path, where `extra_notes` go
under `notes/`. The export renames a paper's directory to `paper/`, so a script exported to be
run finds the paper's directory under either name (`paper-iso/` in the repository, `paper/` in
the export) and takes whichever exists; a script that reads the repository's layout does not run
in the export. The scaffold ships no figure scripts. The scaffold writes `LICENSES/` with
`Apache-2.0.txt` and `CC-BY-4.0.txt`, which the Lean headers name, and the dry run warns when
either is absent.

**A root that imports its library whole brings the library.** A module named in `roots` that
imports the library's root file (`import MyLib`, as a witness file or a generated guard often
does), or a module that does, puts every module the root imports into the closure, since the
export would not build otherwise. If that is more than the release should publish, give the
module narrower imports first; the dry run prints the closure.

**The deposit date** (`.zenodo.json`'s `publication_date`, `CITATION.cff`'s `date-released`) is
read from the changelog entry's own `## <tag> — YYYY-MM-DD — ...` heading, not the day the export
happens to run; `--date` overrides it, and today's date is the fallback where the changelog names
none.

Two more: `linkage release export --dry-run` prints the closure and regenerates the Lean tree's
`INDEX.md` without writing an export, and `linkage prose register` prints the restraint-budget
counts by zone (checklist item 1). The whole of the deposit can be rehearsed on
sandbox.zenodo.org (`linkage release zenodo reserve --sandbox`, `ZENODO_SANDBOX_TOKEN`); the
later steps read the draft's own state and need no flag. **The sandbox now issues real-looking
`10.5281/zenodo.N` DOIs**, the same prefix as zenodo.org, not the old `10.5072/...` test prefix;
a sandbox DOI is told apart by its record existing only at sandbox.zenodo.org, not by its prefix,
and `release_gate` reads it that way (a sandbox deposit goes on past a "working draft" fault that
zenodo.org refuses).

**Rehearsal checklist, before a repository's first real deposit.** Run reserve, upload and
`status` on the sandbox, and read two lines of `status`: `default preview`, which must name the
paper's PDF, and `file order`, which is the records API's order and not what a reader sees.
`upload` writes both through the records API's draft (`files.default_preview`, `files.order`). On
the first real deposit to run that write, the affine paper's `v0.1` (2026-11-04), the order did
not hold: the API read the zip first, and the published record's `files.order` is empty. Its public
page previews the PDF and lists it before the zip. `iso-v0.1`, whose "zip first" prompted the
check, reads the same way on both counts, and the API reads the same on the programme's other
released records. `publish` therefore refuses on the default preview, which is what reaches the
reader, and only reports the API's order (`status` and `publish` label it as the API's).
`--allow-file-order` stays as the override of that preview check. Whether the page's order follows
the API's is not established ([`WISHLIST.md`](../WISHLIST.md)); `upload` still writes
`files.order`. A published record's files cannot be reordered; only a new version can.

What the first runs taught, now built into the scripts: the release date line may span two lines
(the gate reads the whole braced `\date{...}`); guard lines are matched to exported modules by
qualified name; exported review records have local paths replaced by `<local path>`; after a
re-export that changes the guard file, the guard is run again in the export so that the published
`axioms.txt` is its output. A release takes about three hours, most of it the Lean build from
scratch in the export.

**The rule 6 gate** is part of `linkage release export`: for a version after the first — the
module's own earlier tag, found by the tag's module prefix — the export fails unless the date line
names the first release's version and date, and the version-history section has an entry for the
version being exported. The first version is exempt from both, the same way it is exempt from
having a version history section at all; a date line still marked as a draft is faulted on its own
terms instead. `--draft` writes the export all the same, with a `DRAFT` file that
`linkage release zenodo` refuses outside the sandbox.
