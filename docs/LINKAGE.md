# Blueprint ↔ Lean ↔ ledger ↔ paper linkage

How the four artifacts of this project reference one another, and how those references are kept from
drifting. This file is the spec; [`linkage check`](../linkage/checks.py) enforces the
in-repo part of it.

## The hub and the canonical ID

The **blueprint** is the source of truth. `blueprint/src/content.tex` is a thin **aggregator** that
`\input`s the per-section part files under `blueprint/src/parts/` (split so no single file grows
unwieldy with proofs); the statement nodes themselves live in the parts. Every knowledge unit is one
blueprint statement node

    \begin{theorem}[human title]\label{kind:name}      % kind ∈ def | lem | prop | thm | cor

and its **`\label{kind:name}` is the canonical ID**. Every other artifact either points *at* that label
or is pointed *to* from the node. There is no second registry to keep in sync — the blueprint is the
manifest.

## The edges

| Edge | Mechanism | Meaning |
|---|---|---|
| blueprint → Lean | `\lean{Decl}` + `\leanok` (proved) / `\notready` (WIP) | node names its Lean declaration(s) |
| blueprint → blueprint | `\uses{label}` | dependency graph (leanblueprint) |
| blueprint → ledger `[A]` | `\ledger{A15}` | `[A]` node names its `AXIOMS.md` entry |
| blueprint → wiki note | `\notes{slug}` | node names its Notes content note (the "what") |
| blueprint → another article's blueprint | `\statedin{<article>:<label>}` / `\restates{<article>:<label>}` | node cites, or repeats, the home of a shared-library statement (rule 15) |
| paper → blueprint | `% shared with blueprint <label>` + the paper statement's own `\label` | shared statements |
| ledger → blueprint / Lean | `**Blueprint:**` / `**Lean:**` lines in each `AXIOMS.md` entry | reciprocal back-pointer |
| wiki note → blueprint | `blueprint: [labels]` frontmatter *(incremental)* | reciprocal back-pointer |
| blueprint → wiki *(projection)* | `linkage manifest` → `blueprint-manifest-<slug>.json` | the wiki reads proved-status to validate a note ("check") |
| wiki → blueprint *(pull)* | `wiki demands --json` → `linkage demand` | the wiki's proof requests, incl. not-yet-existing nodes ("demand") |

The first eight rows are **reference** edges — pointer syntax inside one artifact. The last two are the
cross-repo **workflow** channel and are documented under [The cross-repo channel](#the-cross-repo-channel--manifest-out-demand-in) below.

`\lean`, `\leanok`, `\uses`, `\notready` are the standard **leanblueprint** API (no-ops in the standalone
PDF build; live when built through leanblueprint). `\ledger` and `\notes` are this repo's additions
(`blueprint/src/macros.tex`): `\ledger{A15}` renders inline as "ledger A15"; `\notes{slug}` is a no-op in
the PDF, so private wiki slugs never leak into the public (Zenodo) build.

## The rules

1. **One node per knowledge unit**, with a stable `\label`. Renaming a label is a breaking change —
   update every edge that names it.
2. **`[A]` nodes cite the ledger** with `\ledger{AXX}`, and `AXX` must be an entry in `AXIOMS.md`.
   Legacy prose "ledger AXX" is still recognised; migrate it to the macro when you touch a node.

   **A qualified reference cites a required module's own ledger** (2026-10-09, Q-0374):
   `\ledger{<package>:AXX}`, e.g. `\ledger{SpatialHemigroup:A3}`, for a cited interface the
   Lean development spends through a required package rather than this article's own
   `AXIOMS.md` — the case a `\uses`-able interface node cannot cover when the interface
   itself belongs to the required module (rule 5's includes, below). `<package>` is the
   name an `include <package> @ <revision> [<path>]` line of `trust-boundary.txt` already
   keys, so a qualified reference needs no alias table: resolution fails closed, exactly as
   an unresolved `include` does, when no such line names `<package>`, or when `AXX` is not
   a `## AXX` entry (with a `**Cite:**` line) of that package's own `AXIOMS.md`, read with
   `git show` at the commit the include resolved to — never this article's own ledger, and
   never asked to ground the required module's `AXIOMS.md` entry a second time (that
   module's own `linkage axioms --check` already did). It renders inline as "ledger AXX of
   `<package>`"; the manifest projects `{"id": "AXX", "module": "<package>", ...}` for it
   (a bare reference keeps projecting `{"id": "AXX", ...}` with no `module` key, unchanged).
3. **`[T]` nodes name their Lean decl** with `\lean{}` and mark `\leanok` once proved. A `\notready`
   node need not have a Lean decl yet.

   **What `\notready` means here, and what the rendered legend says it means.** In this programme a
   `\notready` node is one whose *statement* is typed and reviewed and whose **proof** is pending or
   deliberately unscheduled — a debt with a date, not a doubt about the statement. leanblueprint's
   dependency-graph legend says the opposite: "the statement of this result is not ready to be
   formalized". That sentence cannot be overridden — `make_legend` hard-codes it
   (`leanblueprint/Packages/blueprint.py`, lines 261-263, registered as a post-parse callback at
   priority 150), and `\graphcolor{not_ready}{…}{…}` sets only the colour and the colour's *name*.
   So the orange border is read against this rule, not against the legend, and a repository's
   `Formalization/Skeleton.lean` says the same thing to the reader who arrives from the Lean side.
   (Established 2026-09-25 after a queue item tried to relabel it; the alternatives were a plasTeX
   package of our own hooked above priority 150, or a patch upstream, and neither is worth coupling
   this framework to another project's internals for one sentence.)
4. **A paper statement shared with the blueprint** carries `% shared with blueprint <label>`, and
   `<label>` must be a real blueprint label. **Target (strong single-sourcing):** when the paper renders
   the statement as a *labelled* theorem, its own `\label` *equals* `<label>`, so the correspondence is
   machine-exact and statements could later be `\input` from a shared file. Prose that merely references a
   blueprint node is a valid weaker link — the checker verifies the node exists but does not advise a
   same-label. Labelled-statement mismatches are reported as advisories; align them opportunistically.

   **The grammar is a list, with an optional pinned sha per label** (2026-08-15):

   ```
   % shared with blueprint <label>[@<sha12>][, <label>[@<sha12>]]…
   ```

   **Why a list.** The relationship is **n:1, not 1:1**. The blueprint is deliberately finer-grained
   than the paper — it splits statements so Lean progress is legible, and it re-splits as proving
   proceeds — while the paper renders the pieces as one readable statement. In the first article 25 of
   87 nodes are marked by no paper marker at all, being halves of something the paper states whole
   (`thm:main-construction` / `thm:main-analysis` / `prop:main-uniqueness` against the paper's one
   `thm:main-characterization`; `prop:gamma-density` + `prop:gamma-moments`; `prop:volterra-uniqueness`).
   A one-label marker cannot say that, and reported five correct statements as drifted.

   **Why a sha.** A merged statement cannot be compared as text — the paper rewrites when it merges —
   but it can record *which version* of each node it was written against. That matters because the
   blueprint moves for two different reasons: **splitting**, after which the paper is still right, and
   **new mathematical learning**, after which the paper must follow. Nothing else distinguishes them.
   The pin is over `shared_statement`, not `statement_sha`: the latter covers the formalisation notes
   too, so editing a note would report the paper stale when nothing it shares had moved.

   **The four states**, reported by `linkage check`:

   | state | meaning |
   |---|---|
   | **verbatim** | one label, text identical. Single-sourcing as a verified fact, not an intention. Needs no pin. |
   | **tracked** | rendered editorially (a merge, or reworded) and pinned to each node's current sha |
   | **stale** | a pinned node has moved since — read the statement, then re-pin |
   | **unpinned** | neither identical nor pinned; nothing relates the two texts |

   Advisory by default, fatal under `--strict-shared`; `--pin-shared` writes the shas, since markers
   maintained by hand would not be. **Pinning is an assertion that someone read the statement against
   that version of the node** — auto-pinning a backlog wholesale converts the check into a rubber
   stamp, so pin deliberately, one statement at a time.

   Before comparing, both sides are reduced to what they are supposed to share: everything from the
   `[T]`/`[A]` status tag onward is blueprint-only (a node may carry free-standing `\emph{}`
   formalisation notes after it, which the paper is right to omit — 45 of 87 nodes in the first
   article do), and the environment word the paper writes before a `\ref` is dropped, since
   leanblueprint renders it itself. Without the first reduction 35 of 62 markers look drifted; without
   the second, 16; with both, 11 — and every one of those eleven turned out to be a real structural
   fact rather than noise. The 1:1 comparison is by text rather than sha because both sides are in
   memory: the check reports *where* two statements part company, which a sha cannot.
   (`statement_sha` remains the hub's wire format and is untouched by any of this — the reduction is
   a comparison key, never projected, so no published sha moves.)

   **The proof's context is compared too, as an advisory** (2026-09-25). Rule 4 sees only the
   statement; the blueprint also carries the node's `\uses{}` set, the lemmas its proof invokes. For
   each shared node with `\uses{}`, when a `proof` environment directly follows the paper's marked
   statement, `linkage check` lists the `\uses{}` targets that proof never cites with `\ref`
   (`\cref`, `\Cref`, `\autoref`, `\eqref`, `\vref` and comma lists are read too; comments are ignored):

   ```
   [uses]   paper/paper.tex:12 thm:x: the paper's proof never \ref's 3 of 4 blueprint \uses target(s): lem:b, lem:c, lem:d
   ```

   Never an error and never `--strict-shared`: a paper may legitimately inline a lemma, and the
   check cannot tell that from a dropped reference, so it asks for a look. It is silent when the
   paper states the result without a following proof (proved elsewhere, or by citation) and when the
   node lists no `\uses{}`. Only `\uses{}` in the statement environment count, the ones the manifest
   projects as edges.

   **And the proof's text, as an advisory with its own pin** (2026-10-01). The statement pin covers
   the statement only; the paper transcribes the proof beneath it by hand. In Paper V module C the
   blueprint repaired a circular proof of a corollary's converse five days before an external review,
   the paper still printed the old one, and a hand sweep found two more stale proofs; nothing above
   saw any of them. So each ref in a marker may carry a second pin, `+<sha12>`, over the node's proof:

   ```
   % shared with blueprint <label>[@<sha12>][+<sha12>][, …]
   ```

   When a `proof` environment directly follows the marked statement and a named node has a proof of
   record, `linkage check` compares them with the statement's three states: **verbatim** (one label,
   texts equal after the reduction below; silent, needs no pin), **tracked** (every proof-bearing node
   is `+`-pinned to its current sha; silent), and otherwise one `[proof]` advisory — *stale* if a pin
   no longer matches, with "re-read, then re-pin", or *unpinned*, with where the two texts part
   company. `--pin-shared` writes the `+` pins for both (keeping any `@` pin as it stands), which is
   the escape hatch for a proof legitimately allowed to differ: pin it once, after reading it, and it
   is flagged again only when the blueprint's proof next moves.

   The pin is over `shared_proof`: the proof under `normalize_statement` (which already drops
   comments, `\leanok`, `\uses{}`, `\lean{}` — the bookkeeping a reader's text omits), with `\cref`,
   `\Cref` and `\autoref` read as `\ref` and the environment word before a `\ref` dropped. It is a
   comparison key; the manifest's `proof`/`proof_sha` do not move. Why a second sha rather than a
   normalized comparison alone: a paper's proof routinely differs from the proof of record on
   purpose, and a text comparison would flag those forever, whereas a pin records *which version* the
   paper was written against, so a repair to the blueprint's proof surfaces even when the paper's
   wording was never identical to it. And why not widen the statement's pin: that would report every
   pinned statement stale at once, and a repaired proof would read as a moved statement.

   Advisory under every flag, `--strict-shared` included: it never changes the exit code. The summary
   prints `shared proofs: N compared (v verbatim, t tracked by sha, d to re-read)` when there are any.

   **A proof moved off its statement is matched by label, not only by position**
   (2026-10-04, Q-0297). A long paper routinely moves most of its proofs into appendices for the
   journal version — Paper VII (`spatial-hemigroup-affine`, PR #45) moved §3–§5's this way, each
   headed "Proof of Proposition~\ref{...}" with the statement left in the main text — and until
   this, the comparison above only ever looked *directly after* the marked statement: the move
   silently dropped coverage from 18 compared proofs to 4, and nothing said so. When no `proof`
   environment follows the statement, `linkage check` now looks for one elsewhere in the paper
   (any configured `paths.paper` directory, any file), resolved to this marker's label by, in
   order:

   1. an explicit `% proof of <label>` comment on the line directly above the `\begin{proof}`;
   2. a single `\ref` in the proof's own optional heading, `\begin{proof}[Proof of
      Proposition~\ref{label}]` or `[Proof of Theorem~\ref{label}, sufficiency ...]` — the
      heading text itself is dropped before comparison, so it reads exactly as an adjacent proof
      would;
   3. with no such heading, a single `\ref` on the line of text that introduces it, with **no
      blank line** between that line and `\begin{proof}` — a paragraph discussing the result
      before its proof, with a blank line separating the two, does not count: a "Sketch"-headed
      proof once sat one blank line below a sentence that cited a different lemma in passing, and
      reading that sentence as its introduction would have filed the proof under the wrong label.

   More than one `\ref` in a heading or introducing line is not a match — guessing which one is
   the subject would be worse than staying silent. A matched proof is compared exactly as the
   adjacent case (verbatim / tracked / stale, `--pin-shared` included).

   A `% proof of` marker overrides position: if the nearest non-blank line above an adjacent
   `\begin{proof}` is a `% proof of <label>` marker naming a label that is not this statement's
   (its own `\label` or one in its `% shared with blueprint` marker), that proof is not adjacent
   to this statement. The statement falls through to the lookup by label, to `% proof omitted`,
   or to the "neither adjacent nor matched" finding. This is what lets a paper state the main
   theorems first and put their proofs, each under its marker, after the lemmas.

   **A shared statement whose node has a proof of record but whose paper proof is neither
   adjacent nor matched** is now itself a finding — the silent loss of coverage made visible —
   reported as `[proof]  file:line label: ... neither adjacent ... nor matched ...` (advisory,
   `--strict-shared` included) and counted in the summary as `shared proofs: ... N unmatched`.
   A paper that deliberately prints no proof for a shared statement (proved elsewhere, by
   citation, or left for the reader) opts out with its own marker, anywhere between the `%
   shared with blueprint` marker and the next one:

   ```
   % proof omitted
   ```

   **A repository may hold several papers** (2026-09-15). `paths.paper` in `linkage.toml` takes a
   directory *or a list of them*:

   ```toml
   paper = ["paper", "paper-b", "paper-c"]
   ```

   Every listed directory is read for markers, compared with the blueprint, written by `--pin-shared`,
   and counted — the summary adds a `papers:` line breaking the shared-statement count down per
   directory when there is more than one. Markers are located by **repo-relative path**
   (`paper-b/sections.tex:41`), so two papers may hold a file of the same name. There is one blueprint
   whichever paper a statement is shared with: the modules of an article are different renderings of
   the same body of results, and a second blueprint would be a second article.

   Requested by `spatial-hemigroup-scale-space`, whose Paper V drafts two modules alongside a released
   line paper, each with its own release tag and verification export; with one directory their shared
   statements were invisible to this rule and `--strict-shared` could not be turned on for them. The
   reusable `docs.yml` builds the further papers too, through its `extra_papers` input (a JSON list
   of `{name, tex, title}`; one matrix leg each, published to the artifacts branch and listed on the
   site as `<name>.pdf`, added 2026-09-15 for Paper V's module B).

   **A label, once per module** (2026-09-27, Q-0171). Each module builds as its own document, so a
   later module legitimately *restates* an earlier module's statement — verbatim or abridged to only
   the clauses it needs — under the **same label**, precisely so its own `\ref`s resolve without
   reaching into another module's file. Module C of `spatial-hemigroup-scale-space` restates two of
   module B's `prop:thorin-subclass`'s four clauses this way, titled "clauses (1) and (2) of
   Proposition 5.7 of the cone paper"; thirteen labels of that repository are defined in more than one
   module. **An abridged restatement is not drift** — it is the same convention rule 4's shared-statement
   markers use for the paper-vs-blueprint edge, applied paper-side, module-to-module. Renaming one of
   the copies to make the label unique would defeat the point: the restatement's whole value is that a
   reader (and every mechanical `\ref`) can follow it without knowing which module they are in.

   **Which check resolves labels how.** `linkage paper` (linkage/paper.py) — the deterministic paper
   lint sibling to `linkage check`, documented in its own module docstring and in
   `PUBLICATION-TEMPLATE.md` § B — has an item-count check (its check 3: a `\ref{p}(3)` past the
   target statement's item count) that resolves the pointer **within the referencing file's own
   module first** — `paths.paper`'s directories, read from `linkage.toml`, never a naming pattern —
   and falls back to a repository-wide map only when that module defines the label nowhere itself.
   Before this, one repository-wide map answered every module's pointers from whichever module's copy
   happened to be read last, so a module that states a result in full failed its own correct
   `\ref{p}(3)` against a different module's shorter restatement of the same label.

   `linkage check`'s shared-statement comparison (rule 4 above) never had this blind spot: each
   `% shared with blueprint <label>` marker names its blueprint label explicitly and is compared
   against *that* blueprint node — the blueprint itself never duplicates a label (rule 1) — using the
   statement text immediately following that same marker in that same file, never a label looked up
   in a cross-module map. Only `linkage paper`'s pointer checks needed the fix.

   **A macro that prints a reference** (Q-0840). A `\ref` argument containing `#` is a macro
   parameter in a definition, not a label, and `linkage paper` skips it. The check instead expands
   the module's `\ledger` (or any one-argument macro that `linkage.toml` names:
   `[paper] ref_macros = ["ledger", …]`, default `["ledger"]`) at its call sites. With
   `\newcommand{\ledger}[1]{Theorem~\ref{thm:cited-#1}}`, `\ledger{x}` is a reference to
   `thm:cited-x`: fatal when that `\label` is missing, and it keeps the result out of the orphan
   list otherwise. A paper without such a macro reads as before.
5. **The trust boundary is the ledger.** Every `[A]` fact is one `AXIOMS.md` entry grounded in a named
   theorem + page; `#print axioms` on any `[T]` theorem must reduce to Lean core + those axioms. (That is
   the `AXIOMS.md` contract, verified by Lean, not re-checked by this script — so this rule alone has no
   numbered check, and the checker's numbering runs one behind the rules' from here on.)

   **An entry carries the source's wording verbatim** (2026-09-21, from Paper V's module B): the
   statement as printed (the formula, its hypotheses, the sentence it sits in), transcribed from the
   page image by the librarian, beside the "statement as used". An anchor is not verified until the
   transcription is in the entry or in the repository's verbatim companion
   (`blueprint/AXIOMS-verbatim.md`, one section per entry, written in the same commit as the entry).
   A paraphrase alone dropped a slowly varying factor from Sato's (53.28), and the result was
   printed, typed, reviewed and admitted as a false axiom. `linkage axioms
   --check` now checks it: an entry whose `**Lean:**` segment names an admitted interface axiom (one
   in `trust-boundary.txt`) and that has neither a `**Verbatim:**` block nor a same-id `## AXX` section
   in the companion **fails**; an entry that grounds no admitted name gets an advisory. The companion's
   path is `paths.axioms_verbatim` in `linkage.toml`, default `blueprint/AXIOMS-verbatim.md`.

   **Ledger identifiers are opaque and stable** (2026-08-09, from `hcs`). Assign them in order of
   introduction; never reuse, never renumber. They are *published names* — `manifest` gives every node a
   `ledger` array and the hub reads it, so renumbering silently changes what an existing hub note means,
   in a place no check can see. The tempting convention, numbering in order of first use through the
   draft, is a trap: it requires a complete and correctly ordered ledger before any proving starts, which
   presumes a finished dependency graph, and a draft is a proof sketch. Formalisation routinely isolates
   an interface the draft never separated — a Lean route that needs a *construction* where the paper cites
   a *representation theorem*, say — and under that convention each such discovery forces either a
   renumbering migration or an entry that lies about its position. Keep order in an index table instead.
   An article that has not yet pinned a ledger may prefer mnemonic ids outright (`ledger_key` is
   per-article configurable; `A\d+` is only the default); one that has should leave its ids alone.

   A ledger entry need not be `\ledger{}`-referenced. Check 2 is one-directional — every reference must
   resolve to an entry, not every entry be referenced — which is what lets an article carry a **Lean-side
   entry**: an interface the Lean development needs because it reaches a theorem by a different route than
   the blueprint's proof, and which therefore grounds no `[A]` node. Such an entry is still fully
   reviewed; it is the `**Lean:**` segment, not a `\ledger{}` reference, that `trust-boundary.txt` is
   cross-checked against.

   **A required module's boundary is included by reference, not copied** (2026-10-04, Q-0298, from
   Paper VII requiring Paper V's `SpatialHemigroup`). Requiring a module brings its ledger into the
   consumer's trust base (hub `RELEASES.md` § "Dependencies between modules"), and its names are not
   this article's to ground. One line of `trust-boundary.txt` says so:

   ```
   include SpatialHemigroup @ v0.1 blueprint/trust-boundary.txt
   ```

   `include <package> @ <revision> [<path>]`. `linkage axioms` reads `<path>` with `git show` at the
   commit the consumer's `Formalization/lake-manifest.json` pins for `<package>`, in the checkout
   under its `packagesDir` (`.lake/packages/<package>`); never the working tree, which on the
   author's machine is a junction into a shared store, so an edit there admits nothing, and nothing
   is fetched or updated. The path is relative to the package's repository root, not its `subDir`,
   and defaults to `blueprint/trust-boundary.txt`, which an article's export ships (not the export's
   `axioms.txt`, which is `#print axioms` output). `<revision>` must be the manifest's `inputRev`
   (the tag the lakefile asks for) or its resolved `rev` (the sha, or a prefix of at least seven hex
   digits). Refused, with exit 1 and nothing admitted: a package the manifest does not carry, a
   revision other than its pin, a package not pinned to a git revision, a pinned package that is
   not fetched, a path the pinned commit lacks, and a malformed include line. The included names
   join the allowlist, are reported on stderr apart from the article's own (`included: N name(s) of
   <package> @ <revision> (<sha>) <path>`), and are **not** looked for in this article's `AXIOMS.md`:
   the required module's own `linkage axioms --check` grounded them in its ledger. A name of the
   other module written as a line of its own is still an own name and must be grounded here, so
   copying is caught rather than tolerated. `linkage boundary` and the trust-base check
   (`linkage check`, rule 13) read the same allowlist.

   **An included boundary may itself include.** Lake builds one revision of each package, the one
   the consumer's manifest pins, so a nested include is resolved against the *consumer's*
   manifest and refused, like a direct one, when the revision it names is not the one built here;
   each (package, path) is read once, so a cycle terminates. Updating a required module is a pin
   bump in the lakefile and the manifest, after which the include line's revision is bumped with
   it.

   **The boundary harness** (`linkage boundary`, 2026-09-25, Q-0077). The allowlist check above reads
   the *union* of what the guard file prints, which leaves four holes. The harness closes them, opt-in
   per article through a `[boundary]` table in `linkage.toml`; an article without the table is reported
   as unconfigured and exits 0, so adoption is a decision, not a migration.

   | hole | what Lean enforces | what `linkage boundary` enforces |
   |---|---|---|
   | a headline theorem silently gains an axiom | `#guard_msgs` fails the build when the printed set differs from the pin | the pin exists per headline declaration, names the right declaration, and its axioms are inside the reviewed boundary |
   | a theorem weakened into vacuity | the probe file builds, so the probe really holds | a probe exists per headline result, is `sorry`-free and is not stated as `True` |
   | the development goes unsound | nothing — the file is never built | every adversarial goal is *still* a `sorry`, and nothing imports the file |
   | a local definition shadows a standard notion | nothing | the name collision is reported unless the article has recorded what differs |

   1. **Per-theorem axiom pins.** Each declaration in `[boundary] headline` carries, in the guard file,
      Lean's own output as a doc comment under a `#guard_msgs in`:

      ```lean
      /-- info: 'Hemigroup.CascadeCore.main_analysis' depends on axioms:
      [propext, Classical.choice, Quot.sound,
       Hemigroup.exists_antitone_density_of_dilation_increments] -/
      #guard_msgs in
      #print axioms Hemigroup.CascadeCore.main_analysis
      ```

      The two halves only work together, which is the whole design. `#guard_msgs` alone would let an
      author widen the pin by hand to whatever the build now prints. The allowlist alone sees the union,
      so a theorem that has just picked up an interface axiom hides behind a sibling that legitimately
      carries it — and the article's *asymmetry* claims ("the analysis direction crosses the boundary
      where the constructive one does not") are exactly claims about the per-theorem breakdown. Pinned
      and cross-checked, a new axiom can only land by editing a pin, and the edit only passes if a
      reviewed ledger entry already grounds the name. An unpinned `#print axioms` on a *non*-headline
      declaration is an advisory: a settled article prints axioms for every tagged declaration (`hcs`
      has 366) and demanding a pin for all of them on day one is an edit nobody reviews.
   2. **Positive probes** (`[boundary] probes`). A cheap should-hold consequence of each headline
      result, proved from it, in the article's own vocabulary. It catches what no axiom check can: a
      statement quietly *weakened* — a hypothesis strengthened, a clause dropped from a conjunction —
      still type-checks, still reduces to Lean core, and still passes every other check here. Its probe
      stops building. The lint refuses a probe that is a `sorry` or an `axiom`, and one stated as
      `True`; that a probe *holds* is Lean's job, since the file is built with the library.
      `probes` is a path or a list of paths: a repository that holds the Lean of two papers keeps
      each paper's probes in a file of its own, so that one paper's probe file does not import the
      other's Lean, and a headline result needs a probe in one of the files.
   3. **Adversarial goals** (`[boundary] adversarial`). Known-false, in-domain statements — normally the
      negations of the boundary conditions the article states in prose, the places where the paper says
      a hypothesis is needed — kept as isolated `sorry`s in a file nothing imports and the build never
      sees. The lint fails if one **stops** being a `sorry`: a goal here that becomes provable means the
      development proves a falsehood, or the hypothesis it was testing is doing no work. Do not close
      the goal or delete the line; find out what made it provable. The file must be outside `lean.yml`'s
      `sorry_guard_dir`, and `linkage boundary` fails if any library source imports it.
   4. **Definition scrutiny.** A declaration sharing its short name with a standard notion (`kernel`,
      `laplace`, `conv`, `deriv`, …) is reported, because a reader — and an agent reading the proof —
      will take it for the standard one. `unfold` or `#print` both, then either rename it or record it
      under `[boundary.shadows]` with what differs; the entry is the review record, so an empty reason
      fails. Advisory by default and fatal under `--strict-shadows`, the same adoption curve as
      `--strict-shared`. The standard-notion list is curated in `linkage/boundary.py` (extend per
      article with `[boundary] standard_notions_extra`), widened for free by any shared package in
      `paths.lean_packages`, and `--with-mathlib` consults a checked-out Mathlib — thousands of files,
      so a deliberate run, not a per-push check.

   5. **Every tagged declaration is printed** (`[boundary] every_tag = true`, opt-in, 2026-12-09, Q-1039).
      The guard checks only what it prints, so a declaration a `\lean{}` tag names and the guard leaves
      out can rest on an axiom nothing looks at (Paper II's guard printed 233 of the blueprint's 323
      names; one unprinted name rested on a cited fact). With the key set, `linkage boundary` reads
      every `\lean{}` tag of the whole blueprint text — parts files, proofs and remarks included, Paper I's
      and the trunk's too; `%` comments are ignored — and fails with `[tag-print]` for each name that is not
      the subject of a `#print axioms` line in the guard file. A name tagged only in `\notready` nodes is
      skipped (the guard does not import a skeleton). Each printed tagged name must also sit under a
      `#guard_msgs` pin, or it fails with `[tag-pin]`: an unpinned line is read only as part of the union,
      so its own axioms would not be held to the boundary. A pin on an axiom `trust-boundary.txt` does not
      declare fails check 1. A generated block in the guard must therefore write pinned blocks, which the
      Paper II script's bare `#print axioms` lines do not yet.
      Without the key the check does not run, and the summary line shows the tagged and unprinted counts
      only when it does.

   The whole harness reads source text only: no Lean, no toolchain, no network, so it runs in the same
   offline job the manifest emitter runs in, and CI calls it before it ever starts a build.

   ```toml
   [boundary]
   guard       = "Formalization/CIAxiomGuard.lean"
   probes      = "Formalization/Probes.lean"
   adversarial = "Formalization/Adversarial.lean"
   headline    = ["Hemigroup.CascadeCore.main_analysis", ...]

   [boundary.shadows]
   "Hemigroup.laplace" = "the one-sided transform of a measure on [0,∞) — not the Laplacian"
   ```

   The shape of the adopting edit, what makes a probe or an adversarial goal a good one, and the
   pilot run over `hemigroup-causal-scale-space-kernels` are in
   [`templates/boundary-harness.md`](templates/boundary-harness.md).
6. **Every statement node declares `\statusT` or `\statusA`.** The hub's confidence grading keys on the
   projected status, so a node without one is a node the hub cannot grade.

   An annotation that says what a clause's declarations carry lists the declaration's hypotheses
   beside the node's, in the same order, each marked same / stronger / weaker / absent — the
   hypothesis side checked as carefully as the conclusion side, not read for its result and skimmed
   for what it assumes. Two chapter-15 annotations in `spatial-hemigroup-scale-space` module C
   enumerated conclusion differences accurately at three paragraphs each and missed every hypothesis
   difference, including a `P.a = 0` the declaration carried and the print had dropped — the one
   false printed statement the review found.
7. **Every `[A]` node declares its assignment** (ADR-0011, 2026-07-30): a `\textbf{Assignment.}` clause
   inside the node's status annotation, saying **which ledger entry is answerable for which clause of this
   statement** and **what it does not carry** — the parts held as `[T]`, and the parts deliberately outside
   the trust base. The clause must name at least one entry. It lives in the status annotation because
   `normalize_statement` strips that region, so writing or revising a declaration never moves a
   `statement_sha` and never disturbs a transcluded block.

   Two conventions make the projection honest. Inside the clause, use `\ledger{AXX}` only for an entry that
   genuinely carries part of *this* node's statement — the manifest projects every `\ledger{}` in the node
   body as one of its sources (de-duplicated, first-mention order), so a macro'd cross-reference to an entry
   the node merely mentions would show up in the hub as a source it does not have. Name such an entry in
   plain text ("A18's", "not A1"). And a part carried as `[T]` needs a **proof of record in the blueprint**,
   not a promise: the blueprint is the text of record, so "elementary, not formalised" is a proof debt only
   when the elementary proof is written down.

   The rationale is ADR-0010's: an `[A]` statement may say more than its citation, provided every part is
   either cited with a page anchor or carried as `[T]`; what is forbidden is an *unassigned* part, ours and
   unproved, riding on the `[A]` grade. Three such parts were found by hand in 2026-07 and none by any
   automated control. A checker can require that the judgement be written; it cannot make it, and it cannot
   tell a wrong declaration from a right one. What it removes is the silent case.

8. **A proved node rests only on proved or written-down mathematics** (2026-07-31). No `\leanok` node may
   reach, through the transitive `\uses` closure, a `[T]` statement node (`thm`/`prop`/`lem`/`cor`) that is
   proved nowhere — neither `\leanok` nor carrying a proof environment in the blueprint. This is the
   structural property behind what `\leanok` means to a reader, and to the hub, which grades a note
   `confidence: verified` off the projected flag.

   Two exemptions, both principled. **`[A]` nodes** are the trust boundary itself (rule 5): they are
   accepted on a page-anchored citation and reviewed in `AXIOMS.md`, and resting on one is the
   verified-core/axiomatized-analysis split working as designed. **Definitions** are vocabulary rather than
   claims; a proved node may legitimately name an unformalised one.

   The exemption is for `[A]` nodes as *targets*, and the fatal walk still traverses **through** them: an
   `[A]` node's own statement may not be phrased in terms of a statement proved nowhere either. That is the
   stronger reading and it costs nothing here. It is not hypothetical: `[A]` nodes do `\uses` our own nodes —
   the pre-split `thm:covariant-lamperti` carried `\uses{def:covariant-memory,thm:memory-family}` — and the
   A15 split exists because that node had absorbed an unproved clause of ours into the ledger once already.
   A cited interface earns its trust from a page anchor, not from what it happens to `\uses`; but a reader
   cannot even *read* the statement if the labels it is phrased in terms of stand for nothing.

   And one distinction the naive form of the rule gets wrong: *not `\leanok`* is not *unproved*. ADR-0010
   rule 2 permits a node whose blueprint proof is complete but which Lean does not state — Lean models
   symbols where the proof needs operators, or formalisation is simply pending. Resting on such a node is a
   **proof debt**, reported as an advisory with the proof's size, not a defect. `prop:conservative` is the
   current instance: the naive form scored its sixteen dependents as violations on the day it went `[A]
   \leanok` → `[T] \notready` *while gaining* a proof of record — a strict improvement read as sixteen
   regressions. Only a statement with no argument anywhere is a violation. What the checker cannot judge is
   whether a proof of record is a *proof* — "see Lean" is not one (`ROADMAP.md` #7); that stays review's
   job, and the advisory prints the size so a stub is visible.

   **The two walks are deliberately asymmetric** (2026-07-31): the fatal walk goes through `[A]` nodes, the
   advisory's dependent count **stops at** them. They ask different questions. The fatal one asks *is
   anything a proved node rests on missing an argument altogether* — where a longer reach is strictly safer.
   The advisory one is the formalisation worklist: *which proved nodes would gain if this statement were
   formalised?* A node that reaches the statement only through an `[A]` interface would gain nothing — its
   trust already passes through the ledger at that point, and whether *that* is sound is `AXIOMS.md`'s
   review, not a formalisation task. Counting it inflates the number and points effort at the wrong node.
   Today `prop:conservative` has **10** dependents ahead of the boundary and **16** counting through it; the
   six that differ all reach it behind `prop:memory-positivity-cone` (`\ledger{A18}`). Both numbers are
   printed, because the gap says how much of the debt an axiom already covers. A `\leanok` `[A]` node that
   `\uses` the statement *itself* still counts as a dependent — the labels in its own statement are its own
   dependency, even though nothing above it inherits them; that is why `prop:feller-negdef` is among the ten.

## The checker

`linkage check` (linkage/checks.py) — no dependencies; run `linkage check` from the repo root.
It reads `content.tex` and inlines its `\input{parts/...}` includes, so the split is transparent to it.
It enforces the **in-repo** edges and fails (exit 1) on:

- a `\leanok` node whose `\lean{Decl}` is not declared in `Formalization/` (rule 3);
- a `\ledger{AXX}` / "ledger AXX" with no `## AXX` entry in `AXIOMS.md`, or an entry with no `**Cite:**`
  line (rule 2); for a qualified `\ledger{<package>:AXX}`, the same against `<package>`'s own
  `AXIOMS.md` (read at the commit its `include` line in `trust-boundary.txt` resolved to), or
  against no entry at all when `<package>` names no such `include` line;
- a paper `% shared with blueprint <label>` naming a label the blueprint does not have (rule 4);
- a `\leanok` on a node's *proof* whose statement carries none (rule 10);
- under `--strict-shared`: a shared paper statement whose text has drifted from its blueprint
  node (rule 4). Advisory without the flag, so an article can adopt the check before its
  existing drift is cleared;
- (advisory only) a paper statement environment with neither a `% shared with blueprint` marker nor a
  `% no blueprint node: <reason>` opt-out (rule 12);
- (advisory only) a node tagging a shared-library declaration whose home is another node, with
  neither a citation of the home (`\statedin`, or a `\uses` path inside one blueprint) nor a
  `\restates` mark; a marked restatement that differs from its home or cannot be compared; a
  citation the library's record does not resolve (rule 15; linkage/homes.py);
- a marked trust-base subsection (`% trust base: begin` … `end`) that gives a statement a status the
  blueprint does not, names a ledger entry its statements do not read or leaves out one they do, or
  prints an unstamped or out-of-date `#print axioms` block (rule 13; silent without the marker);
- a committed `lean-uses.json` export older than the Lean sources it was generated from (rule 11);
- a `\command` in a statement or proof that the render pipeline cannot handle (the clean-render gate);
- a stray control character in any `.tex`, `.md` or `.lean` source — anything below U+0020 that
  is not LF, or CR immediately before LF (rule 9);
- a statement node with no `\statusT` / `\statusA` (rule 6);
- a `\statusA` node with no `\textbf{Assignment.}` clause, or whose clause names no ledger entry (rule 7);
- (a sibling command, `linkage boundary` — linkage/boundary.py, rule 5's boundary harness: a headline
  declaration with no `#guard_msgs`-pinned `#print axioms`, a pin naming an axiom outside
  `trust-boundary.txt`, a headline result with no positive probe, an adversarial goal that has stopped
  being a `sorry`, and — advisory, or fatal under `--strict-shadows` — a definition sharing its name
  with a standard notion. Separate from `linkage check` because `linkage axioms --check`'s *stdout is
  the allowlist* CI redirects into a file, so a finding printed there would be read as an allowed
  axiom name);
- a `\leanok` node whose transitive `\uses` closure contains a `[T]` statement proved nowhere (rule 8) —
  reported once per reached statement, naming the dependents and a shortest path to it. The walk is
  breadth-first with a visited set, so it terminates whatever the edges do (a `\uses` cycle is a modelling
  error, not something this check should hang on).

9. **No source file carries a stray control character** (2026-08-15). Legal below U+0020: LF,
   and CR immediately before LF. Everything else — a bare TAB, a lone CR, a backspace, a vertical
   tab — is corruption, and there is no legitimate use of one in these files. Writing LaTeX or Lean
   through a *non-raw* Python string literal silently turns `\begin` into U+0008, `\texttt`
   into a TAB and `\varphi` into U+000B: the diff looks almost right, every other check passes,
   and `latexmk` fails hundreds of lines later naming the character rather than the cause, in a file
   the author does not recall touching.

   Fatal with no grace period, unlike rule 4's text comparison — there is no legitimate use to
   grandfather, and measuring first confirmed neither article carried one. It earned that on its
   first run, in the article that had *not* reported the problem: `scale-space-foundations`'
   `blueprint/PROOFS-PLAN.md:63` held `\varphi` corrupted to U+000B, undetected since the
   framework split.

   Scope is every `.tex` / `.md` / `.lean` file under the repo, with build output and `.claude/`
   worktrees excluded. That includes `paper/`, which the article-side script this replaced did not
   cover — and the paper is both the tree an author edits most and the one `--pin-shared` writes to.
10. **A node's two `\leanok` flags agree** (2026-09-15). leanblueprint colours the dependency
   graph from **two independent flags**, and a node may carry either:

   | flag | where | graph effect |
   |---|---|---|
   | `\leanok` in the statement environment | node body | **green border** — the statement is formalised |
   | `\leanok` inside the following `proof` environment | the proof | **green background** — the proof is formalised |

   A node with the first and not the second paints green-bordered on *blue*, which the generated
   legend reads as "the proof of this result is ready to be formalized" — i.e. **not done**. Until
   this rule `linkage` modelled the statement flag only: it counted such a node in its `\leanok`
   total and passed, so the graph and the check disagreed silently. The graph is the artifact the
   hub and human readers actually look at.

   **The missing proof flag is an advisory; the converse is fatal.** A `\leanok` proof under a
   statement that carries none is incoherent rather than under-reported — a formalised proof of an
   unformalised statement — and paints a combination the legend has no reading for.

   **Three exemptions, all mechanical:** a node with no `proof` environment (nothing to flag —
   definitions colour from the statement flag alone), a `\notready` node (stated but unproved by
   construction), and a label that is not a claim kind. The rule properly concerns a `\lean{}`
   naming a Lean *theorem*; a declaration name cannot be told from a definition's without Lean, and
   carrying a proof environment is the mechanical proxy.

   Raised by a reader asking why a node they knew was proved was painting blue. Six nodes in
   `hemigroup-causal-scale-space-kernels` were affected, every one machine-checked, sorry-free and
   listed in that article's `#print axioms` guard; four had been wrong for weeks, and **two were
   introduced in the session that fixed the other four.** That is the argument for a check rather
   than for care: the flag is invisible at the point of writing, because the statement and the proof
   are separate environments and only one of them is in front of the author. All three articles were
   clean when the check shipped, so like rule 9 it starts with no backlog to grandfather. The summary
   line now prints both counts (`N \leanok, M with a \leanok proof`).
It also prints **advisories** (non-fatal): a paper shared statement whose own label differs from the
blueprint key; a `\leanok` node with no `\lean{}`; a node marked both `\leanok` and `\notready`; a
`\leanok` statement whose proof environment carries no `\leanok` (rule 10 — the node paints
green-bordered on blue, which the graph's legend reads as not done); and — the
formalisation worklist — each statement a `\leanok` node reaches that is proved on paper but not in Lean,
with its proof size and **both** dependent counts, those ahead of the trust boundary and those counting
paths through an `[A]` interface (rule 8; the first is the headline, since it is the number formalising the
statement would actually discharge). Its summary line reports the whole dependency picture,
including `[T]` statements proved nowhere that nothing proved reaches: those are our open conjectures, and
naming them keeps the difference between "open" and "leaned on while open" visible.

11. **The inferred `\uses` — `linkage closure`** (2026-09-25). Rules 3 and 8 check the *declared*
   dependency graph: the `\uses{}` edges an author wrote, and what they imply. A `\leanok` node makes
   two claims at once — "this is proved" and "here is what it rests on" — and the Lean declaration it
   points at knows the second one for a fact. `linkage closure` computes it and diffs the two, **as an
   audit, never as a source**: authorship stays blueprint-first, the LaTeX is the deliverable, `\uses{}`
   is written for the reader and for leanblueprint's graph, and nothing here proposes or writes an edge.
   It is a separate command, not part of `linkage check`, and it always exits 0 (2 only when it could
   not read its input): it reports judgement calls, and a gate that fails on them would be waived rather
   than fixed.

   **Two routes to the constant set.** An exact answer needs Lean's environment, which needs a build,
   which this package deliberately does not have (`manifest.yml` runs on source text, offline, with no
   elan). So:

   | route | input | when |
   |---|---|---|
   | **export** | `paths.lean_uses` (default `Formalization/lean-uses.json`), `{"Decl.Name": ["Const", …]}` written by a Lean meta program over a built environment | used when the file exists, or `--export PATH` |
   | **source scan** | the declaration's own source text, identifier tokens resolved against this article's declarations only | the default, and what the tests exercise |

   **A committed export carries a stamp, or `linkage check` cannot date it and says so**
   (2026-10-09, Q-0383; 2026-10-10, Q-0388). It is generated from the Lean sources and nothing regenerates it
   when they change, so a stale one is wrong silently. The reserved key `"_sources": "sha256:<hex>"`,
   which `linkage closure --stamp-export` writes, is compared by that digest (over every `.lean` file
   under `paths.lean` outside `.lake/`, in order of its relative POSIX path: the path, a NUL, its
   bytes, a NUL) — exact, and it survives a fresh clone. **There is no modification-time fallback.**
   CI always runs on a fresh clone, where checkout order — not edit history — sets every file's
   mtime, so comparing an unstamped export against the newest Lean source's mtime answered a question
   the timestamps could not actually settle. A stamped export whose digest no longer matches fails
   (`[lean-uses]`); an unstamped one is an **advisory** naming the command that stamps it, since its
   currency is unknown rather than wrong and nothing fatal reads it. Rule 13 no longer reads the export at all, so an article that
   kept one only for the trust-base comparison can delete it.

   The source scan is the coarse-to-fine descendant of `f7sweep.py`, which asks the file-level version
   of the same question (is a `\uses` target's declaration in the Lean file's transitive *import*
   closure?) and which this supersedes for `\leanok` nodes.

   **Four advisories**, the two directions of the diff and two whole-node flags:

   | tag | meaning |
   |---|---|
   | `[declared]` | a `\uses{}` target whose declaration is nowhere in the **transitive** inferred closure — the blueprint cites it and the Lean proof appears not to |
   | `[inferred]`| a declaration the node's Lean proof cites **directly**, owned by a node no `\uses` path from here reaches — a route the blueprint does not tell the reader about |
   | `[empty]` | a proved claim node whose declaration cites nothing of this article's *while* its `\uses{}` names formalised nodes — the two accounts have nothing in common (wrong tag, or a proof carried entirely by automation) |
   | `[orphan]` | a `lem` node nothing depends on in **either** graph — dead weight, a missing `\uses` edge, or a result that has become a theorem in its own right |

   **Direct versus transitive is deliberately asymmetric**, for rule 8's reason. A `\uses{}` label counts
   as supported if its declaration is anywhere in the transitive inferred closure: the Lean proof may
   reach a cited ingredient through a private helper that has no blueprint node, and that is a route,
   not a finding. An inferred dependency counts as missing only when the node's transitive `\uses`
   closure does not reach it at all: `\uses{}` records *direct* edges, so an indirect dependency is
   legitimately absent. `[empty]` is the total form of `[declared]`, and suppresses that node's
   per-label lines — one finding per node, since they have one cause. `[orphan]` is `lem` only: a `thm`,
   `prop` or `cor` that nothing uses is the ordinary shape of a headline result, while a lemma exists to
   be used.

   **What the source scan cannot see**, i.e. the false positives of the `[declared]` direction: a lemma
   pulled in by a **`simp` set** (`@[simp]` at the lemma, `simp` at the use site names nothing); a fact
   used through **notation**, a `macro`/`syntax` expansion or an `abbrev`; an **instance** found by
   typeclass resolution, which is what instances are for; anything reached by `omega`, `aesop`,
   `positivity`, `gcongr` or `fun_prop`; and defeq unfolding, where `rfl` consumes a definition without
   naming it. Each makes a real use look absent — which is why this direction is advisory, and why the
   export route exists for an article that wants the exact answer. The `[inferred]` direction has the
   opposite profile: a token match is evidence of a real citation, and its own false positive is a name
   collision with a Mathlib declaration of the same short name (an ambiguous short name resolves to
   nothing rather than to a guess). A node whose `\lean{}` points into a shared Lake package is reported
   as unreadable, not scored as citing nothing; a `\uses` target with no `\lean{}` — an `[A]` or
   untagged node — has no declaration to look for and is left to the reader.

12. **A paper statement has a blueprint node, or says it has none** (2026-09-27). ADR-0020 decides that
   every mathematical statement of an article belongs in its blueprint, and until this rule nothing
   enforced it: rule 4 enumerates the paper side of the link *only* through `% shared with blueprint`
   markers, so its "89/89 paper statements verbatim" counts markers, not statements, and a
   `\begin{theorem}` with no marker above it was invisible to every check. This rule enumerates the
   statement environments themselves and reports each one that is not covered.

   **What counts as a statement environment** is read from the declarations, not hard-coded: the
   article's `statement_envs` (default `definition`, `lemma`, `proposition`, `theorem`, `corollary`)
   plus every `\newtheorem{env}` in the paper sources, except those declared under
   `\theoremstyle{remark}` and the names `example` and `remark`, which are commentary. So an article's
   own `conjecture` or `claim` is covered without configuration. A commented-out `\begin` is ignored.

   **Covered** means a marker or an opt-out stands over the environment: it lies between the end of the
   previous statement environment and the start of this one — the same adjacency rule 4 uses, so one
   marker covers one statement. Reported as `[unshared] file:line: \begin{env} (label)`.

   **The opt-out** is a comment of its own above the environment:

   ```latex
   % no blueprint node: restates Theorem 3.2 of [Sato 1999]
   \begin{theorem}[Sato]
   ```

   The reason after the colon is required — an opt-out that says nothing is the silence it replaces — and
   a bare `% no blueprint node` does not count. It is legitimate for a **restatement of an earlier
   result** whose node is elsewhere (name it), an **example** or illustration that claims nothing new,
   and **someone else's theorem cited** rather than proved, which enters the blueprint, if at all, as an
   `[A]` node of its own. It is not a way to leave out a result of the article that has no node yet; that
   is the case the rule exists to surface.

   **Advisory, not fatal** — the safer direction: the population is unknown, an article may legitimately
   use a `remark`-like environment or a restated corollary, and a fatal check on an unknown population
   would block every article on day one, the reasoning of rule 4's `--strict-shared`. The first run over
   `spatial-hemigroup-scale-space` (2026-09-27) reports one statement, `def:levy-exponents` in
   `paper/02-preliminaries.tex`, and is silent on `paper-b` and `paper-c`. **To make it fatal later**,
   move the messages from `advisory` to `fatal` in `linkage/checks.py` (check 12), preferably behind a
   `--strict-unshared` flag mirroring `--strict-shared`, and turn that on in an article's CI once its
   own list is empty.

   **What it cannot see.** Whether a marker is *right*: it counts coverage, and rule 4 alone judges
   whether the marked text matches. A statement written in prose or in an environment the article never
   declares with `\newtheorem` (a bare `\paragraph{Theorem.}`) is not an environment to it. A
   `\theoremstyle{remark}` environment used for a real claim is exempt by construction. And it cannot
   tell a missing marker from an environment used for something that is not a claim — that is what the
   opt-out is for, and the reason written there is what a reviewer reads.

13. **A paper's trust-base subsection agrees with the development** (2026-09-27, Q-0170). A module's
   trust-base subsection tells a reader what is machine-checked, what is proved in prose, which cited
   facts each result reads and what `#print axioms` prints. All of it is derivable from the
   repository, and until this rule none of it was checked. Paper V's module C went stale twice in two
   days while a proving campaign ran beside the drafting: a section said nothing was machine-checked
   when four of its seven nodes had a Lean tag, a table listed fourteen boundary names when there were
   sixteen, an axioms block was printed before a cited fact was proved and left the boundary, and a
   statement was listed as prose-only the morning after it was checked.

   **The marker** is two comment lines around the subsection, the same kind of marker as rule 4's and
   rule 12's:

   ```latex
   \subsection{What is checked}
   % trust base: begin
   \begin{tabular}{lll}
   Theorem~\ref{thm:main} & machine-checked & A1 (\texttt{tail\_bound}) \\
   Proposition~\ref{prop:mode} & proved in prose & A2 \\
   \end{tabular}

   % printed at 1a2b3c4 (2026-09-26)
   \begin{verbatim}
   'Art.main' depends on axioms: [propext, Art.tail_bound]
   \end{verbatim}
   % trust base: end
   ```

   A paper without the marker is not read, and `linkage check` prints exactly what it printed before;
   with one, the summary gains a `Trust base:` line. An unclosed `begin` or a stray `end` fails, since
   a region the checker cannot find is a region the author believes is checked. A paper may have
   several regions, in one file or several.

   **Three comparisons**, all fatal, reported as `[trust-base]`:

   1. **Status.** The region is read in *rows*: a table row (ended by `\\`), an `\item`, a sentence or
      a paragraph. A row that `\ref`s statements and says *machine-checked*, *Lean-checked*, *checked
      in Lean* or *formalised in Lean* claims every one of them `\leanok`; a row that says *prose*,
      *prose-only*, *on paper*, *unformalised* or *not machine-checked* claims none of them is. The
      claim is compared with the blueprint node. A `\ref` to a paper label is read through that
      statement's `% shared with blueprint` marker, so an unaligned label (rule 4's advisory) is still
      checked. A row that says both is an advisory, not a guess — split it. A row that `\ref`s a
      statement and claims no status is a mention, and is not read.
   2. **Ledger entries.** The entries the region *names* — an id matching `ledger_key` (a bare `A7` or
      `\ledger{A7}`), or an interface axiom of `trust-boundary.txt` by its short name (`tail\_bound`
      reads as `tail_bound`) — against the entries its `\ref`'d statements *read*. For a `\leanok`
      node, what it reads is the set of boundary axioms `#print axioms` prints for its `\lean{}`
      declarations — Lean's output now under `--fresh-axioms`, otherwise the boundary harness's
      `#guard_msgs` pin of the declaration (rule 5), which the Lean build keeps current — mapped to
      entries through the ledger's `**Lean:**` segments. Not the `linkage closure` constant map
      (rule 11): its source scan resolves identifiers textually, and reported Paper VII's affine
      statements as resting on a ledger entry `#print axioms` shows they do not reach (2026-10-09,
      Q-0383). For any other node it is the `\ledger{}` entries of the `[A]` nodes it rests on ahead
      of the trust boundary, the node itself included. An entry named and not read, or read and not
      named, fails. When the region lists boundary names as well, the same comparison runs name by
      name, because two names grounded by one entry would otherwise hide a missing row. A `\leanok`
      declaration with no `#print axioms` output to read — unpinned, and no `--fresh-axioms` —
      gets an advisory; what is read is still exact, so an entry read and not named still fails, but
      an entry named and not read is not reported for that region, since the unread declaration may
      be the one that reads it. The cure is a pin.
   3. **Axiom blocks.** A `verbatim`, `Verbatim`, `BVerbatim`, `lstlisting` or `minted` block in the
      region holding Lean's `#print axioms` output must carry a **stamp**: a comment line
      `% printed at <commit>` or `% printed at <YYYY-MM-DD>` among the comment lines directly above
      its `\begin`, so a reviewer can see when it was produced. It may print only Lean core and the
      axioms `trust-boundary.txt` declares (and never `sorryAx`) — the check that catches a block
      printed before a cited fact left the boundary. When the boundary harness (rule 5) pins the same
      declaration under `#guard_msgs`, the block must print the pinned set.

   **The fresh run needs a build, so it is opt-in on the `--fresh-axioms` flag — and the
   reusable `lean.yml` now passes it** (2026-10-10, Q-0388). `linkage check --fresh-axioms` writes a
   scratch file importing the module of each printed declaration and of each `\leanok` declaration
   the regions `\ref`, runs it once through `lake env lean` in the Lean directory, and fails where a
   printed block differs from what Lean prints now, or where Lean could not be run; the ledger
   comparison reads the same output ahead of the pins. Before this the comparison ran nowhere in CI:
   no article's guard file carries a `#guard_msgs` pin, so every `\leanok` declaration's axioms were
   unread and rule 13's ledger comparison was advisory by default everywhere it mattered.
   `lean.yml`'s Lean CI job now runs the whole check this way as its last guard, right after the
   build — the Lean environment the scratch file needs is already there, one more `lake env lean`
   call beside guard 4's. A desk run is still the same command; the default (offline) run, like every
   other check here, reads source text only and is unchanged.

   **What it cannot see.** A claim written without a `\ref` ("nothing in this section is
   machine-checked") is not a row it can read — list the statements. It reads only the fixed words
   above, so a status written in other words is not checked, and it reads a `\ref` to any statement
   as that statement's row, so a region that mentions an unrelated result in passing includes that
   result's ledger entries. A pin is only as current as the last Lean build that elaborated the
   harness; `--fresh-axioms` is current by construction. And a stamp says when a block was produced,
   not that it is current: only the pin comparison and `--fresh-axioms` say that.

14. **A proved node that spends a ledger entry reaches the entry's interface node** (2026-10-08,
   Q-0356/Q-0378). leanblueprint paints a node fully proved when it and every `\uses` ancestor carry
   `\leanok`, and a cited axiom counts against a node only if the axiom is itself a labelled node
   without a proof. `spatial-hemigroup-affine` (Paper VII) had made no such nodes: its `[A]` nodes
   carried `\ledger{A3}` and a sorry-free proof calling the axiom directly, so all 87 proved nodes
   painted dark green though 41 of them rest on a cited fact the graph never showed it resting on
   (fixed by hand in its #82, nine interface nodes and fifty edges). Paper V had avoided this by
   convention only: each cited interface its own `[A]` node with no proof (`prop:fourier-toolbox`),
   `\uses`'d by every node that spends it — PROCESS.md § 5 now states that convention, and this check
   enforces it.

   **The interface node** for an entry `AX` is an `[A]` node whose *status line* carries `\ledger{AX}`
   alone and which has no proof. The walk goes through `[A]` nodes, as leanblueprint's colouring does.
   A `\leanok` node that names an entry on its own status line, and whose `\uses` closure contains no
   such interface node for it, is advised — reached transitively, so the interface node need not be a
   direct `\uses`. One exemption: an interface node is not asked to `\uses` itself.

   **Only the status line**, not the whole body: both ends of the comparison read `Node.status_ledger`
   (the `\ledger{}` tokens between `\statusT`/`\statusA` and the status annotation), not `Node.ledger`,
   which also catches a `\ledger{}` the body mentions in passing. An `[A]` node's Assignment clause can
   name an entry while saying it is *not* spent ("`\ledger{A5}` is not spent") or that a different
   node spends it ("`\ledger{A2}` is not read"); read against the whole body this looked like a claim,
   and gave five false advisories on Paper VII (Q-0378). The same distinction retires the earlier
   restriction to `[A]`-only spenders: a `[T]` node's `\ledger{}` mentions are commentary elsewhere in
   its body ("cites nothing ... `\ledger{A3}`'s territory", six such on Paper VII), never on its own
   status line, so reading the status line already excludes them without naming `[T]` out explicitly.

   Advisory, as rule 10: the graph under-reports a node's trust story rather than changing it — the
   ledger entry itself is still checked by rules 2 and 6.

15. **A shared-library statement has one home, and a later article cites it** (2026-10-10, Q-0392).
   The shared library has no blueprint of its own (hub ADR-0026, amended 2026-10-10): a statement's
   prose lives in its **home**, the blueprint node of the article that first needed it, which
   already states it and tags the library's declaration. A later article cites the home, as one
   paper cites the paper that proved a lemma; it does not state the lemma again. Before this check
   nothing read that: `ScaleSpace.CascadeFamily` was tagged from two blueprints, Paper V's
   `def:cascade-family` and Paper VII's `lem:isotropic-marginal-family`, and no artifact said which
   one states it.

   **The record.** The library says where each module's home is in `site/library/data.json`
   (`scale-space-lean`, Q-0391): per module a `home` of kind `home` (an `article` and its `labels`),
   `none` (standard material that no blueprint needs to state) or `owed` (a home is expected and the
   article has not written the node); per declaration its module. `linkage check` reads the file with
   `git show` at the commit the article's `Formalization/lake-manifest.json` pins for the package,
   in the checkout under its `packagesDir`: the same read as an `include` line of rule 5, and never
   the working tree. A required package without the file is not a shared library for this check.
   A file whose modules carry no `home` predates the record: the check says so in one line and
   checks nothing, and when an article names shared packages (`paths.lean_packages`) and none has
   the file, it says that too, so that silence is not read as "clean".

   **The classes.** For each node, each `\lean{}` tag that names a declaration of the record is
   looked up by its module's home; a node is classified once per home, however many declarations
   with that home it tags.

   | the module's home | the node | reported |
   |---|---|---|
   | this article, and the node's own label | is the **home** | counted |
   | kind `none` | uses standard material | counted |
   | another node, and the node cites it | a **citation** | counted |
   | another node, and the node does not cite it | an **uncited use** | advisory |
   | kind `owed` | the home does not exist yet | advisory, with what the record says is missing |

   "This article" is the name the record knows it by: `library_article` at the top level of
   `linkage.toml`, default `slug`. The two differ where the satellite id is not the constellation
   slug (Paper V's `slug` is `shl`, and its homes are `line`'s). A home's article may name a module
   (`line/cone:def:causal-admissible`); the part before the `/` is the member, one repository with
   one blueprint, so `line/cone`'s homes are nodes of the article `line`.

   **The citation** is one of three, all read from the node's statement environment:

   ```latex
   \begin{lemma}\label{lem:isotropic-marginal-family}\lean{ScaleSpace.CascadeFamily, ...}
     ... is a cascade family \cite[Def.~3.2]{paperV}\statedin{line:def:cascade-family} ...
   ```

   - `\statedin{<article>:<label>}`: this node uses that statement, which is stated there. A no-op
     in the PDF, as `\lean` and `\uses` are: the reader sees the citation the paper already prints,
     written beside it, and the check resolves the macro. Kept close to `\ledger{<package>:<id>}`
     (rule 2), with one difference: the qualifier is the record's article name, not a Lake package,
     because the record names a home by article and a home may be in an article this one does not
     require.
   - `\restates{<article>:<label>}`: this node repeats the home's statement so that a reader can
     follow. It counts as a citation and is compared with the home (below).
   - inside one blueprint, a `\uses` path from the node to the home, direct or through other nodes
     (read as rule 14 reads an interface node). The unqualified `\statedin{<label>}` is also read
     as this article's.

   A `\statedin` or `\restates` whose target the record does not know as a home does not resolve and
   is an advisory. Both macros are stripped from the statement text, so adding a citation moves no
   `statement_sha` and no paper marker's pin.

   **Tagging is not always stating.** `lem:isotropic-marginal-family` tags `ScaleSpace.CascadeFamily`
   because it *constructs* one. The check does not guess which a node does: the citation says it.
   `\statedin` is a use, `\restates` is a repetition, and only the second is compared. The kinds are
   read only to word the advisory for a node that carries neither: a definition node over a library
   definition or structure, or a claim node (`statement_kinds`) over a library theorem, is reported
   as stating the home again unmarked, and anything else (a lemma over a structure) as using it
   uncited.

   **A marked restatement is compared with the home** where the home's text is reachable, on the
   same key as a paper's copy of a blueprint statement (`shared_statement`, rule 4), with the same
   three outcomes: *verbatim*; *tracked*, when it renders the home editorially and pins the sha it
   was written against, `\restates{line:def:cascade-family@<sha12>}`; and an advisory when it
   differs unpinned (naming the first difference and the sha to pin) or the home has moved since the
   pin. The text is reachable when the home is in this blueprint, or in a package the article
   requires that ships a blueprint at its pinned revision (`blueprint/src/content.tex`, which an
   export carries), read with `git show` there. The record names a home by article and the lake
   manifest names a package, and an export carries no `linkage.toml` to map one to the other, so
   the node is found by label among the required packages' blueprints and the finding names the
   package it was read from. A home in an article this one does not require is not reachable
   (`linkage check` fetches nothing): the restatement is reported as **uncompared**, and does not
   fail.

   **Advisory in every case**, with one summary line: `Library homes (<package> @ <tag> (<sha>);
   this article is <name>): H home(s), C citation(s), U uncited use(s); …`. No released tag of the
   library carries the record yet and no article has written a citation, so a fatal check would
   fail on day one or, at the articles' current pins, read nothing. What should become fatal once
   the articles are clean: a citation that does not resolve, and a marked restatement whose pinned
   home has moved (the two cases where the author's own mark is wrong); an uncited use next; `owed`
   stays advisory, since the debt is another article's.

   **Reading a record no article pins yet.** `linkage check --library-record PATH` (or
   `$LINKAGE_LIBRARY_RECORD`) reads the record from a file, standing for the package its
   `source_dir` names, and `--library-article NAME` (or `$LINKAGE_LIBRARY_ARTICLE`) says which
   article this is. The summary line then says the record was given by path, not read at the pin.
   The claims of the record (which node tags which declaration) are a snapshot and are not read:
   the article's own blueprint is the source for its tags.

The **wiki edge** is cross-repo: pass `--wiki <path-to-Notes>` to also check that every `\notes{slug}`
resolves to a `slug.md` under the wiki.

Run it before publishing and as **gate item 7** (`paper/DRAFTING-GATE.md`); a pre-release / CI step is the
natural home.

### Absent parts

A repository need not have every part. A paper-only satellite (a conference version whose
blueprint and Lean live in the long paper's repository) has a paper and nothing else; an article at
its draft has neither a Lean tree nor a paper yet. Three parts are recognised, each anchored on one
`[paths]` key: the **blueprint** (`blueprint`, with its companions `axioms`, `macros` and
`allowlist`), the **Lean** tree (`lean`) and the **paper** (`paper`).

A part is **absent** when `linkage.toml` leaves its anchor key out *and* nothing exists at the
default path (`blueprint/src/content.tex`, `Formalization/`, `paper/`). A key that is written is a
declaration: a declared path that does not exist is still a config error (exit 2), so a typo is
never read as "this repository has none". Two half-declarations are refused too: a blueprint
companion named without the blueprint, and `lean_packages` without a Lean tree. When the blueprint
is present, its companions are required as before.

`linkage check` says first which parts are absent, then skips what has nothing to read: the
blueprint, ledger, closure and Lean checks without a blueprint; the trust-base check (rule 13)
without a blueprint and a Lean tree, with an advisory if the paper marks such a subsection anyway;
rule 12's advisory without a blueprint, since every statement of a paper-only repository has no node
here by design. The paper-side checks it can still run (control characters, a `% shared with
blueprint` marker, which fails, saying the repository has no blueprint) run as before. A command
that cannot work without a part (`--emit-manifest`, `manifest`, `closure`, `axioms`, `demand`,
`release export`) stops with a config error naming it. `linkage init --sync` skips the files of an
absent part, by the same reading.

This inference is the fallback for a repository without an `[article]` table. One that has the
table declares its parts instead (next section), and `linkage check` advises every other repository
to declare.

### Parts and phase

The `[article]` table says what the repository is ([ADR-0002](../adr/0002-an-article-declares-its-parts-and-its-phase.md)):

```toml
[article]
parts     = ["draft", "blueprint", "lean", "paper"]   # the parts it will ever have
phase     = "proving"                                # PROCESS.md's phase
anonymous = false                                    # under double-blind review
site      = "hemigroup-image-pyramids"               # its site slug; absent: not on the site
cites     = ["hcs@v1.0.0"]                           # whose blueprint its statements are from
identity  = ["myaccount", "mydomain\\.org"]           # anonymous only: more identifying patterns
```

**Parts.** `draft` (`paths.draft`, default `draft/`), `blueprint`, `lean` and `paper`, as above. A
part not listed is never this repository's: its checks are skipped, `--sync` writes none of its
files, and a directory of it at its default place (`draft/`, `blueprint/`, `Formalization/`,
`paper/`) is an error, since nothing would read it. So is a `[paths]` key of an unlisted part. A
listed part that is not on disk yet is pending: its paths may be written already, and its checks
run once it exists.

**Phase.** One of `draft`, `blueprint`, `skeleton`, `proving`, `fidelity`, `article`, `passes`,
`external-review`, `released`, named after PROCESS.md §§ 2–10. A listed part must exist from the
phase that needs it on: the draft from `draft`, the blueprint from `blueprint`, the Lean tree from
`skeleton`, the paper from `article`; `released` also needs a `[[modules]]` table with a `tag`.
`linkage check` fails (`[phase]`) on a part the phase requires and does not find. A repository
whose modules stand at different phases writes `phase` on each `[[modules]]` table instead, and
then needs the parts of its most advanced module; a module may give its own `site` likewise.

**Anonymous.** On `anonymous = true`, `linkage check` scans the paper's `.tex` and `.bib` files
(`[anonymity]`, fatal). It flags the creators' family names (`[release] creators`, as written and
accent-folded), the patterns of `identity`, a `github.com` URL, an e-mail address, `\thanks`,
`\email`, `\institute`, and first-person self-citation ("our previous paper"). The argument of a
`\cite` is blanked first, since a citekey never renders, and a `.bib` may name the author. A line
carrying `anonymity-ok` is exempt. An anonymous repository names no `site`, and the CI deploys
nothing from it.

**`linkage phase`** prints the phase, the next one, and what the next one still lacks: the parts
it requires, `linkage check` clean, and the gate PROCESS.md names there. Before `proving` that is
the author's approval of the reviewed skeleton (§ 4), given as a file with `--record PATH`. Before
`article`, if the repository has a Lean tree, it is the fidelity review's
`blueprint/REVIEW-fidelity.md` (§ 6). Before `released`, it is a tagged module. `--advance`
rewrites `phase` in `linkage.toml`, keeping its comments, and runs `--sync`, but only when nothing
is lacking. A repository whose modules carry the phase advances them by hand.

**The projection.** `linkage parts --json` prints the declaration as the CI, the hub and the
research site read it. `manifest.yml` writes it into the hub as `article-<slug>.json`, adding
`source_commit`:

```json
{
  "projection_version": 1,
  "slug": "pyr",
  "declared": true,
  "parts": ["blueprint", "draft", "lean", "paper"],
  "present": ["draft", "blueprint", "lean"],
  "phase": "proving",
  "modules": [{"name": "pyr", "phase": null, "site": null, "tag": null}],
  "anonymous": false,
  "site": "hemigroup-image-pyramids",
  "sites": ["hemigroup-image-pyramids"],
  "cites": [],
  "jobs": {"docs": true, "deploy": true, "blueprint_manifest": true, "lean": true}
}
```

`parts` is the declared list (sorted), or, undeclared, the parts present. `sites` gathers
`site` and the modules' `site`s. `jobs` is what the CI runs:

- `docs`: something to build, meaning a draft, a blueprint or a paper exists.
- `deploy`: a site is named and the repository is not anonymous.
- `blueprint_manifest`: a blueprint exists.
- `lean`: a Lean tree exists and the phase has reached `skeleton`, or no phase is known.

The reusable workflows read the declaration themselves, so a caller passes nothing about
it. `docs.yml` reads `linkage.toml` with the runner's Python. A repository without the table
builds exactly as before. One with it builds the listed parts that exist: the markdown drafts
(`draft/*.md` except `README.md`, through pinned pandoc, to `draft/<name>.html` on the drafts
page, with each local image a draft shows copied to where its relative link points), the
blueprint and the paper. It deploys when at least one of them built and none failed.
It deploys only to a slug the table declares (`site`, or a module's), and never for an anonymous
repository. `manifest.yml` writes the projection into the hub as `article-<slug>.json` on every
run that is not a dry run. It emits the blueprint manifest only where there is a blueprint, and
runs `linkage check` either way. The seeded `article.yml` starts `lean.yml` only when `jobs.lean`
holds.

## The cross-repo channel — manifest out, demand in

The reference edges above are pointers; the **workflow** with the wiki is two-way and runs over two
one-way projections, deliberately never one shared file. The full rationale (why not a co-written file,
why the two directions are not mirror images) is the wiki's to state — see its
[`ARCHITECTURE.md`](file:///C:/Users/danie/Documents/Notes/ARCHITECTURE.md) § "The theorem channel".
This is the satellite side of that contract.

**Out — the manifest (`check`).** `linkage manifest <path>` writes
`blueprint-manifest-<slug>.json` into the wiki: a projection of every label with `kind`, `leanok`, `notready`,
its `\lean{}` decls, its `uses` dependency labels, and its normalized statement text (`statement`) with
a short hash (`statement_sha`), plus the flat Lean-decl set and this repo's `scripts/` paths. The wiki
reads it to answer "is the theorem this note claims actually proved?" — it never parses our LaTeX. Same
contract as the librarian's `library.json`: **we are the single writer, the wiki only reads.**

- *Freshness stamp (shipped 2026-07-16).* `build_manifest()` adds this repo's short git SHA, a
  generation timestamp, and a `source_dirty` flag (via `_git_provenance()`), so the wiki reports
  "manifest: `ssf@<sha>`, N days old" and warns when the manifest is unstamped or was emitted from a
  dirty tree — instead of trusting an undated file. `source_dirty` is whole-repo on purpose: the
  manifest projects labels, Lean decls, and scripts, so a change anywhere may escape HEAD's SHA, and
  the honest signal is "this did not come from a clean commit." Re-emit after committing for a clean
  read. This is what lets the wiki's audit cache re-verify a claim the moment its node flips to
  `\leanok` against a manifest whose currency is visible.
- *Statement text + hash, and `uses` (shipped 2026-07-20).* Each label entry carries `statement` —
  the node's statement text with LaTeX comments and the metadata commands (`\label`/`\lean`/`\uses`/
  `\notes`/`\ledger` with arguments; the bare `\notready`/`\leanok` tokens; `\statusT`/`\statusA`
  together with their trailing `\quad\emph{...}` status annotation — a proof-status remark, so a
  status edit does not move the sha) stripped and whitespace collapsed, the mathematical prose and
  math kept verbatim — and
  `statement_sha`, the first 12 hex chars of its sha256. The normalization is deterministic (same
  input → same hash), so the sha moves exactly when the statement's content does: the wiki's lint
  diffs a note's mirrored statement block against it to catch silent drift (the failure mode that
  motivated this — two near-verbatim mirrors drifted and were caught only by manual audit). Each
  entry also carries `uses`, the node's `\uses{}` labels in order of appearance, so the
  blueprint-internal dependency edges are verifiable vault-side rather than opaque to the hub.
- *Regeneration & delivery (CI, 2026-07-24).* The authoritative channel is
  [`.github/workflows/manifest.yml`](../.github/workflows/manifest.yml): every `main` push touching
  `blueprint/**`, `Formalization/**`, or the generator re-emits the manifest and commits it into the
  hub repo (`notes-wiki`, where the file is tracked) — with a semantic diff-guard that ignores the
  stamp fields, so stamp-only regenerations produce no hub commit. CI is the single writer of the
  hub's copy — a local emit must therefore **never target the vault**: the hub tracks the file, so a
  hand emit would dirty its tree and could be swept into a hub auto-commit, breaking the
  CI-only-writer invariant. Instead, the versioned [`.githooks/post-commit`](../.githooks/post-commit)
  hook re-emits after any commit touching the projected paths into the SSF-local, gitignored
  **`.manifest-preview.json`** (activate once per clone with `git config core.hooksPath .githooks`;
  best-effort, never fails a commit). To check un-pushed work against that preview, point the hub CLI
  at it — `wiki lint --manifest <ssf>/.manifest-preview.json` (the flag defaults to the vault's
  committed copy) — rather than overwriting the vault file; manual
  `--emit-manifest .manifest-preview.json` remains the fallback.

- *Transclusion fields — manifest v2 (shipped 2026-07-25; `ROADMAP.md` #7 T1).* The manifest is now
  the wiki's **import source**, not only its checker — it implements the 2026-07-25 decision (hub
  `ARCHITECTURE.md` § "The theorem channel"): the blueprint is the single source of the mathematical
  text; wiki notes transclude nodes verbatim, never paraphrase. Per label, v2 adds: `env` + `title`
  (the environment name and its optional `[human title]`, split out of the statement — presentation
  metadata for the import's block header, so titles no longer sit in `statement`/`statement_sha`);
  `proof` + `proof_sha` (the trailing `proof` environment, same normalization as `statement`; null
  when absent — 14 of 48 nodes carry one today); and the rendered forms `statement_md` / `proof_md` +
  `rendered_sha`, produced at emit by a **version-pinned pandoc** (`PANDOC_PIN = 3.10`,
  `commonmark+tex_math_dollars`, `--wrap=none` — Obsidian's `$`/`$$` math dialect) over the
  normalized source with `macros.tex` fed as a preamble, so custom macros expand (inside math too)
  and `\ref{X}` renders as the code span `` `X` ``. Top-level: `manifest_version: 2` and a `render`
  provenance block. Determinism is the point: `rendered_sha` is what the hub's `wiki import`/lint
  byte-compares, so **the pandoc version is pinned in the emitter and installed pinned in CI** —
  never `apt install pandoc`. Degrade path: no pandoc / wrong version → the manifest emits without
  rendered fields and warns; `--require-render` (used by the CI job, the hub copy's single writer)
  turns that or any per-label render failure into a hard error. The **clean-render gate** (T2,
  shipped same day) is *source-side* — check 4 of the checker, run on every invocation: each
  `\command` in a statement/proof must be defined in `macros.tex` (it expands at render) or vetted in
  [`render-allowlist.txt`](render-allowlist.txt) (standard LaTeX pandoc/MathJax know natively).
  Source-side because pandoc **silently drops** unknown commands — argument and all — so output-side
  residue checking cannot catch them; an output residue scan remains as a belt under
  `--require-render`. The gate fails the plain check (the mathematician's pre-report ritual), the
  post-commit preview hook (warning), and the CI manifest job — a render-breaking node fails at
  commit, never at import.

**In — demand (`demand`; the hub half shipped 2026-07-16).** The inverse is a **pull, not a file we
receive**: when planning proofs, run `wiki demands --json` (with `$WIKI_VAULT` pointing at the Notes
vault) to see which blueprint labels the wiki's claims rest on and at what confidence, **strongest
first**. It reports *raw* demand — a pure function of the wiki's claims, carrying no proved-status — so
**we do the join** against our own `\leanok`, the half we own and the only one that is authoritative.
The hub's ordering already puts the most load-bearing non-frontier demand first; join it with proved
`asc` to drop what is done and the top is the prover's worklist. Frontier-flagged demands (the hub's
`claim/… frontier` flag, a claim the wiki declares research-stage; wider than an article's
⟨frontier⟩ mark, `WRITING.md` § 4) are the wiki's
declared-open leads and rank last — not blocking any note. A demand may name a label **not in the
blueprint yet** (the hub flags it `⚠ NOT a blueprint node yet`) — that is the wiki asking for a *new*
theorem; the right response is to add the node (or push back), exactly as one would triage a
`library acquire request` for a source not yet held.

- *The join (shipped 2026-07-16).* `linkage demand` is the
  consumer: it runs `wiki demands --json`, joins against the **live** blueprint parse (not the emitted
  manifest — that is our output and can lag; `\leanok` in `content.tex` never does), and prints the
  unproved demand in the hub's order. Proved labels drop off; `\notready` / no-decl / not-in-blueprint
  are annotated, and it warns when the wiki's manifest is behind this repo's HEAD. `--json` for machine
  use. It is a *query*, run when planning proofs — `PROOFS-PLAN.md` stays hand-ordered and records the
  judgement, not the snapshot.

Neither direction certifies *faithfulness* — whether a Lean statement is true to what the note means it
to say. That is a judgement, left to a reviewing agent (the wiki's `curator`) working with the prover,
not to either projection.

## The trunk's second-demand rule — `linkage lean clones`

`scale-space-lean` is extended *on second demand*: a result moves into the trunk when a second
article needs it. Nothing computed second demand until the engineer's survey of 2026-09-19 (hub
proposal E-0010), which found by script in one pass the 73 clones between Papers I and V that
the queue had three of. `linkage lean clones` is that survey as a standing check. It is the one
verb that reads more than one repository, and it needs no `linkage.toml`: the members come from
the hub's `constellation.json` (`--wiki`, else `$WIKI_VAULT`), and every member that is a git
checkout with tracked `.lean` files is compared with every other. Nothing is compiled; only
tracked files are read, so `.lake/` packages and agent worktrees are not mistaken for copies.

A clone is a declaration whose **whole text is the same up to renaming** (one-letter lowercase
identifiers collapsed, comments ignored) in two members, *whatever the two are called*. The
index is the statement text, not the name, so renaming a declaration does not make its clone
disappear; the report prints how many matches are under different names (`renamed`), which is
the number a rename would move. A theorem whose statement matches but whose proof differs is
counted apart (`other proof`) and does not count against the threshold. The module docstring
(`linkage/leanclones.py`) lists the four places the method departs from the survey, and why.

```
linkage lean clones                                   # the report; exit 1 above the threshold
linkage lean clones --max-clones 10                   # the threshold (default 0)
linkage lean clones --allow NAME --allow-file PATH    # named exceptions
linkage lean clones --json                            # every match, with file and line
```

The **exception list** names declarations (short or namespaced, on either side) whose clones are
accepted; an entry that names no match is an advisory, so the list does not outlive its reason.
It lives with whoever runs the check (the hub's scheduled job passes `--allow-file`), not in an
article's `linkage.toml`, because a clone belongs to two articles and to neither. Exit codes: 0
within the threshold, 1 above it, 2 when the check could not answer, including when fewer than
two Lean members are checked out (a comparison of nothing must not pass).

It needs the member checkouts, so it is a **scheduled** run, not a per-push one. It does not yet
apply the second half of the rule (that the statement mentions no article-specific structure);
the report is what a person reads for that.

## Status (2026-07)

- **Enforced now, checker green:** blueprint→Lean, blueprint→ledger, paper→blueprint (existence),
  blueprint→wiki (with `--wiki`), and blueprint→blueprint (the dependency invariant, rule 8 — clean, with
  `prop:conservative` the one advisory formalisation debt).
- **Incremental rollout:** migrate the remaining "ledger AXX" prose to `\ledger{}`; add `\notes{}` to the
  rest of the nodes; add reciprocal `blueprint:` frontmatter to the wiki content notes. (Paper
  same-labelling is settled: the non-existence theorem uses `thm:galilean-nonexistence`; the affine result
  is shared at prose level — no advisories outstanding.)
- **Shipped 2026-08-08 — the web/dep-graph build is deployed, not just installed.** The reusable
  [`docs.yml`](../.github/workflows/docs.yml) gained a `web` job: plasTeX renders
  `blueprint/src/web.tex` and the deploy job publishes it at `/blueprint/` on the article's
  Cloudflare Pages project, so the `\uses` graph and the `[T]`/`[A]` tags are a shareable URL
  rather than a local artifact. Opt out per article with `build_web: false`. The seeded `article.yml` derives it: its `parts` job reads the phase and passes `build_web` false at `draft` and `blueprint` (the placeholder blueprint would fail with "the dependency graph has no nodes") and true from `skeleton`, the first phase whose blueprint has its nodes (PROCESS.md § 3). A repository can still override it by editing that line of its own caller. Locally,
  `scripts/build-blueprint.sh` in each article rebuilds the same view. That script is
  **scaffolded**: its original is `scaffold/scripts/build-blueprint.sh` in article-kit, and the copy
  in an article is a delivery by `linkage init --sync` (framework-owned, so `linkage check` flags a
  diverging copy). Fix it in article-kit and re-sync; never edit the article's copy.

  `linkage init --sync --check` says when a sync is due and what it would do. It writes nothing and
  reads only the scaffold's file list, so it runs where `linkage.toml` is broken. For each
  framework-owned file whose copy differs it prints the path and the direction, and it exits 1 on any
  difference. The direction compares the article's copy and the scaffold's with the hash that the
  last `init` recorded in `blueprint/.linkage-scaffold.json` (`.linkage-scaffold.json` at the
  repository root when the article has no `blueprint/`; `--check` reads either): `scaffold` (the article's copy is what
  it received; the framework changed: a mechanical `linkage init --sync`), `article` (the framework's
  copy is what it sent; the article edited its copy: move the edit into article-kit first or the
  sync loses it), `both`, or `unrecorded` (the stamp does not name the file: the repository was synced
  before the stamp existed; compare by hand). A
  file absent from the article is not listed.

  `linkage init --sync --check --rev <ref>` reads the article's side at a git revision instead of
  the working tree: each framework-owned copy and the `.linkage-scaffold.json` stamp come from
  `git -C <root> show <ref>:<path>` (a path absent at `<ref>` is skipped, as an absent file is);
  the framework side is still the installed scaffold. Lines and exit codes are those of `--check`
  without it. Use it on a checkout that has not been pulled (`git fetch`, then `--rev origin/main`),
  so drift that origin already synced is not reported. An unknown ref or a failing `git` exits 2
  with one line on stderr; `--rev` without `--check` exits 2. It writes nothing.

  Two dependencies bite, and both are silent — a desk with MiKTeX and Graphviz installed hides
  each of them, and neither failure stops the build. **Graphviz is needed at build time**:
  `plastexdepgraph` pulls in `pygraphviz`, a binding against the Graphviz C library, and without
  the system package it installs from a wheel and emits a graph with *no nodes*. (The
  `graphvizlib.wasm` the plugin also ships only lays the graph out in the reader's browser.) And
  **`\input` resolution goes through `kpsewhich`**: TeX is not needed for images — all mathematics
  goes to MathJax, so plasTeX emits none — but a runner without TeX cannot resolve an
  extensionless `\input`, so `content.tex` must write `\input{parts/foo.tex}` or every part file
  is dropped with a warning the build survives. Both were found by the first real CI run, not by
  review; the workflow's validation now counts graph nodes for exactly this reason.
- **Still larger, separate:** have blueprint→Lean checked by leanblueprint's *own* tooling
  (`checkdecls`) rather than only by `linkage check`'s declaration scan; and true statement
  single-sourcing between paper and blueprint via shared `\input`.
- **Decided 2026-07-25, in build-out:** the transclusion layer — the blueprint as the single source of
  the mathematical text for wiki and article (see the *Planned — transclusion fields* bullet above;
  master roadmap `ROADMAP.md` #7, hub half `Notes/ROADMAP.md` #14). Promotes paper statement
  single-sourcing from nice-to-have to a roadmap milestone (T6).

## Ownership

This file is the spec. `blueprint/src/content.tex` is the source of truth for the graph; `AXIOMS.md`
owns the `[A]` grounding; `linkage check` (linkage/checks.py) enforces consistency. The linkage is gate item 7 in
`paper/DRAFTING-GATE.md`.
