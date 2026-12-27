# Changelog

One entry per release, headed `## <tag> — <date> — <title>`, saying what changed and why
([`docs/RELEASE.md`](docs/RELEASE.md), "Versioning the framework"). Work since the last release
accumulates under Unreleased. A tag is what the article repositories pin: the reusable workflows
(`docs.yml`, `lean.yml`, `manifest.yml`) at `@vX.Y.Z` and the `linkage_ref` input at the same tag.

## Unreleased

- **The drafts page shows the figures of a markdown draft** (2026-12-27). `docs.yml` rendered
  `draft/*.md` to HTML and copied only the pages, so an image the draft shows
  (`![..](../figures/x.png)`) was a broken link on the site: Paper III's three figures, the day
  after they were drawn. The render step now copies every local image a rendered draft shows to
  the place its relative link names from `dist/draft/`, so the link holds on the site as it does
  in the repository, and `Validate dist/` checks that each arrived. A missing image fails the
  step, and so does a link that leaves the site's directory, names a file at its root, or lands
  on `notes/` or `blueprint/`. No input changes. `.github/workflows/docs.yml`,
  `tests/test_docs_workflow.py`, `docs/LINKAGE.md` ("Parts and phase").

- **`PROCESS.md` § 1 names the token a new private repository needs** (2026-12-19). The queue's
  machine reads private repositories through the fine-grained token `queue-github-token`, which
  lists repositories one by one; step 1 now says to add the new repository to it, or its reads fail
  with a 403. `docs/PROCESS.md` § 1, step 1.

- **`linkage boundary` can fail on a tagged name the guard does not print** (2026-12-09). A new opt-in
  key, `[boundary] every_tag = true`, reads every `\lean{}` tag of the whole blueprint text (parts
  files, proofs and remarks too; names tagged only in `\notready` nodes excepted) and reports
  `[tag-print]` for each that no `#print axioms` line of the guard file prints, and `[tag-pin]` for
  each printed without a `#guard_msgs` pin; a pin on an axiom outside `trust-boundary.txt` fails
  check 1. Without the
  key nothing changes. Paper II's guard printed 233 of 323 tagged names and one unprinted name rested
  on a cited fact (Paper II PR 86); run on its checkout the check finds 323 tagged, 0 unprinted.
  `docs/LINKAGE.md` rule 5 item 5, `tests/test_boundary.py`.

- **A guard against compiling Mathlib from source** (2026-12-04). The plugin's new `PreToolUse` hook,
  `hooks/lean_guard.py`, denies a Lake command (`build`, `env`, `lean`, `test`, `exe`, `serve`, `run`,
  `check-build`) in a project whose pinned Mathlib is missing, at another revision or unbuilt, and
  says the fix: link the project to the shared store when the store holds Mathlib built, else
  `lake exe cache get`. `lake exe cache …` and `LEAN_GUARD=off` pass; so does everything else, and
  any failure of the hook. Paper II's mathematician started a source build in a checkout with
  unbuilt copies of the packages (2026-12-04), and the author reported it happening every now and
  then. `docs/PLUGIN.md` § "The Lean guard", `tests/test_lean_guard.py`.

- **The scaffold ignores what the blueprint build writes** (2026-12-01). `linkage init` seeds a
  `.gitignore` listing exactly what `scripts/build-blueprint.sh` writes: `.manifest-preview.json`,
  `blueprint/src/print.` with `aux`, `fdb_latexmk`, `fls`, `log`, `out`, `toc`, `pdf` and
  `synctex.gz`, and `blueprint/web/`. Where a `.gitignore` exists, `init` and `--sync` append the
  lines it lacks and leave its own lines alone; a repository without a blueprint is skipped. Paper
  II's dispatcher had committed nine of these files (about 1.6 MB). Existing repositories get it
  from `linkage init --sync`; the build script is unchanged.

- **The AI figures' method is written down and rerun first** (2026-12-01). `PROCESS.md` § 8
  pass 5 states the rule for a derivation of the AI statement's figures: the module's process
  account names the cut, the core and the ceiling (by rule, exceptions by session id), the typed
  turns taken out by how they open (notices, briefs, pasted blocks) and what active time is, with
  the script saved beside it; the next derivation reruns that method at the previous cut and
  checks it reproduces the record before computing the new cut. § 10, `RELEASE.md` item 1 and
  `WRITING.md` § 6 point to it. It also says where the affine and pyramids records differ. From
  the pyramids computation paper's release, whose provisional 14.5 to 90.4 to 1 came from a
  method rebuilt from a loose description (12.9 to 75.6 once it reproduced the earlier cut). The
  archivist's agent definition is the hub's and is left for the author. `WRITING.md` § 6 rule 2
  no longer says the figures have only ever moved upward (the pyramids range fell from 20–81 to
  13–76): they are lower bounds that move as material is recovered and as the work changes (the
  author's choice, review finding 3).
- **The seeded `article.yml` builds the web blueprint only from `skeleton`** (2026-12-01). Its
  `parts` job outputs `build_web` from the phase and the `docs` job passes it on, so a new
  repository listing `blueprint` no longer fails `docs.yml` ("the dependency graph has no nodes")
  at `draft` or `blueprint` until `build_web: false` is set by hand. `docs.yml` is unchanged;
  existing repositories get the line from `linkage init --sync` or the next pin move.

- **`.mcp.json` comes from the scaffold** (2026-11-30). `linkage init` seeds it (`lean-lsp-mcp`
  on `Formalization/`), and `--sync` writes it once `Formalization/` exists, as it does the Lean
  session rules. Claude Code treats `.mcp.json` as a sensitive file, so an unattended session
  cannot write it: Paper II's Lean project, opened on the queue's VM (hub Q-0916), was refused it
  in two rounds and an interactive session had to write it. `PROCESS.md` § 1 step 4 now says
  `linkage init --sync` after making `Formalization/`.

- **"For every x" about a Lean identity between integrals needs the hypothesis** (2026-11-30).
  `WRITING.md` § 3: a printed statement transcribed from a Lean identity between integrals,
  `tsum`s or divisions with no integrability hypothesis says "at every x where either side
  converges absolutely, and then both do", because Lean gives the divergent case the value 0. From
  the external review of the pyramids computation paper (round 2, 2026-11-28), where "at every
  point" for a convolution failed at the origin for $r^{-1}1_{r<1}$. The fidelity-review card is
  left for the author (`.claude/` is not writable unattended).

- **An introduction names its reader, its aim and how far it gets** (2026-11-28).
  `PUBLICATION-TEMPLATE.md` § B.2's contract opens with the reader who would use the results and
  their problem, and asks for a passage, separate from the contributions, on what the paper set out
  to do and how much is done, each limit in a sentence; each contribution is a plain claim a reader
  of § 1 alone can follow, and a question is judged in context, not banned.
  `REVIEWER-CONTRACT.md` adds the introduction's two checks, both filed as `CONTRACT`: a
  blind-reader test (read only § 1, say what each contribution means for the named reader, flag
  each one you cannot) and a flag for no aim-and-reach passage; `PROCESS.md` pass 2 runs them.
  From the author's pass-6 review of the pyramids computation paper (2026-11-25). The hub's
  `draft-reviewer.md` runs them when a review declares `B.2` (item 9 of the contract's adoption
  list; notes-wiki#391).

- **The scaffold's `cloud-setup.sh` follows the hub's Drive MCP change** (2026-11-28). It installs
  `gwscli` (from `dl.google.com`, which the cloud environment must allow, with
  `drivemcp.googleapis.com`), documents `GDRIVE_SA_JSON` as the `drive.readonly` user grant, and
  writes `LIBRARY_CONVERT_KEY_JSON` to `convert-sa.json`, named in `config.json` as
  `convert_credentials`. `docs/CLOUD.md` lists the two hosts and the new variable. Article repos
  pick the script up with `linkage init --sync`; article-kit's own `.claude/cloud-setup.sh` is
  the scaffold's copy again.

- **Release fixes from `pyramids-v0.1`** (2026-11-25). `RELEASE.md` says that a multi-module
  repository's module `tag` is the prefixed one (what `changelog_date` matches), that a module
  names `response_plans`, and where the Lean build of a large closure runs. The export's dry run
  prints the response plan it would export, and says when it is the default. `--build` checks the
  export's place against the main checkout (read from a worktree's `.git` file), so it works from
  a session worktree, and calls `lake-store.py` through Python when no `lake-store` or
  `lake-store.cmd` is on `PATH`.

- **`linkage check` resolves dotted Lean names and namespaces** (2026-11-25). A declaration is
  recorded under its full name (`theorem SymLevyData.hasTriplet` inside `namespace Pyramids` is
  `Pyramids.SymLevyData.hasTriplet`; `section` and `mutual` blocks nest, `end` closes them), and
  check 1 compares full names: a tag matches a declared name it equals or is a dotted suffix of
  (or the reverse), and falls back to the last segment only for a tag of at most two components
  whose last segment is unique. A tag naming another namespace's `knot_data` is now undeclared.
  `boundary` (pins, shadows) and `closure` read names the same way
  ([ADR-0003](adr/0003-lean-tags-compare-full-names.md)). Wanted by the pyramids article
  (PR #96 there).

- **`linkage release export` takes an appendix chapter** (2026-11-25). A module whose `chapters`
  include `A1` exports: `content.tex` gets one `\appendix` and the counter at the letter's index
  (`A` is 0) before each new letter, and the README names the blueprint's chapters and
  appendices instead of "the article's sections N–M". The dry run lists the declarations of
  `paths.lean_packages` / `shared_namespaces` as "in a shared package", not as found in no module.
  Wanted by the pyramids repository, whose `scripts/release_export.py` wrapper this replaces.

- **`linkage citations --inventory`; pass 7 says how the checkers report** (2026-11-24). The
  citation audit's list is now a command: JSON, one row per citation (file, line, key, form,
  locator, paragraph with comments stripped, zone, blueprint node of a shared statement), over
  `\cite[loc]{key}`, `[\sscite{key}, loc]` (several to a bracket too), `\prog` and `\progpaper`
  (keyed by the citekey the paper maps the module to) and the bare forms. `PROCESS.md`
  pass 7 adds that checker subagents return a table as text and the session files it as
  `findings-<group>.md`, and that a page range must cover the item while a single page is where
  the cited part is. Wanted by the pyramids theory paper's audit.

- **The plugin's version is the commit** (2026-11-22). `plugin.json` and the marketplace's plugin
  entry no longer carry `version`. Claude Code moves an installed plugin only when its version
  changes, so the pinned `0.7.1` kept every machine on the copy it first fetched, and the writing
  rules merged after v0.7.1 reached no session. Without a version string Claude Code uses the
  commit, and `claude plugin update` brings an install to `main`; the hub runs the update on the
  laptop and the queue VM. `tests/test_plugin.py` now holds the two files free of a version, and
  `docs/PLUGIN.md` says how an installed copy stays current.

- **An announced count is overused, not forbidden** (the author, 2026-11-22). `WRITING.md` § 3 now
  says counts are announced sparingly, and § 5 says when one costs the reader: a count followed by
  bare questions the reader must hold open, a wrong count, a count at every opening. A count whose
  items follow at once stays. A new surface tag, `TALLY`, in `REVIEWER-CONTRACT.md` gives the
  evidence: the question form on one sighting unless each question is answered at once, a bare
  count by density. `linkage prose register --enumerations` marks each hit by form (`questions`,
  `count`) and says where bare counts recur in a file (two or more). § 3 also drops a clause that
  repeated its sentence, which keeps the write skill within its budget (about 4,790 tokens).
- **Section openings that motivate, and a named class is a numbered definition** (hub Q-0869; the
  author on the pyramids paper's first theory section, 2026-11-19). `WRITING.md` § 3: the
  motivation-first rule covers every section and subsection opening and the prose between
  statements, in the approved introduction's register, with no announced count ("Four results
  carry it."); a class the paper names and uses throughout is a numbered definition. Both are one
  line each in § 3, to keep the write skill within its budget; § 5 states them at length.
  `PROCESS.md` § 8: the readability pass judges each opening against the approved introduction, and
  a blind reviewer is given it as calibration. `linkage prose register` gains an `enum` column,
  `--enumerations` (a count of questions followed by bare questions, or a bare count and a verb of
  carrying) and `--terms` (an `\emph` term defined in prose that three or more later statements
  use), both advisory. Why: the readability pass shortened that section's sentences and left it
  "very dense, no storytelling or motivation". The hub names the tic in `wiki/ai-prose-patterns.md`
  § 1, and its `draft-reviewer` agent and `review-draft` skill take the approved introduction as
  `calibration` (hub pull request 376).
- **An introduction that motivates, and "require", not "ask"** (hub Q-0861; the author on the
  pyramids paper's introduction, 2026-11-18). `WRITING.md` § 3: what an axiom system or a definition
  demands is "required", not "asked"; `linkage prose register` gains an `ask` column and `--asks`
  to locate each one, tuned on `prose-baseline.json`'s sources so the question sense ("asks which
  stencils") is not counted. `PUBLICATION-TEMPLATE.md` § B.2: each question follows from the setting
  and says why its answer matters, no announced count of questions, the answers and contributions
  told in sentences that introduce what they use, and an LLM check counting each paragraph's terms
  used before they are explained; § B.1: the abstract uses no term the paper defines later, checked
  by listing the abstract's defined terms. Why: passes 1–3 and a blind register review passed an
  introduction the author found "close to unreadable".
- **`linkage init --sync --check --rev <ref>` reads the article at a git revision** (hub Q-0862). The
  article's framework-owned copies and its sync stamp come from `git show <ref>:<path>`, not the
  working tree, so a checkout that has not been pulled no longer reports drift that origin already
  synced. Output and exit codes are unchanged; an unknown ref exits 2. `drift`, `last_sync` and
  `drift_directions` take an optional reader.
- **Four writing-review rules from an evaluation of anti-AI-writing skills** (Weinmeister 2026, on
  Medium; the hub's source page `@weinmeister2026can`). The evaluation found three things that apply here:
  rules that fire on every sighting rewrite clean human prose, agents skip rules they are only
  linked to, and banned-word lists go stale.
  1. `REVIEWER-CONTRACT.md` § "The prose-surface tags" defines the nine surface tags inline, each
     with how much evidence a flag needs (one sighting, a condition, or density). It adds three
     rules: stacked signals are one flag, a phrase that is quoted or discussed is not an instance,
     and a section with no surface flag is a valid result. Before, these tags were only named, and
     the definitions sat in the hub's `ai-prose-patterns.md`.
  2. A new structure tag, `SYNONYM`: one object, two names, the converse of `NOTATION`. Its rule is
     in `WRITING.md` § 3 ("One name per object"). `linkage review` accepts the tag.
  3. In `WRITING.md` § 5, the word-level diff after each fix is read for a changed quantifier,
     negation, hypothesis or modal strength. Such an edit changed a claim, not the style.
  4. `WRITING.md` § 2 points to the contract for the tag definitions, not to the hub.

  The `write` skill is regenerated (about 4,690 of its 4,800 tokens). The evaluation's list of words
  current models overuse appears in none of the October–November papers, so no word list is added.

- **The per-module "beyond the default" rows move to `docs/AUDIENCE.md`** (hub Q-0841). `WRITING.md`
  § 0 keeps the rule and the default list and names the file; the drafting gate (item 5) and the
  scaffold's `rules/writing.md` point at it. The pyramids theory paper's row is added; `AUDIENCE.md` is the only place a module's row lives. Why: one
  more row took the generated `write` skill over its 4,800-token budget.

- **`linkage paper` reads a macro that prints a reference.** A `\ref` argument containing `#` (a
  macro parameter in a definition, `\newcommand{\ledger}[1]{Theorem~\ref{thm:cited-#1}}`) is no
  longer reported as a label that does not exist; the macro's call sites are expanded instead, so
  `\ledger{x}` counts as a reference to `thm:cited-x` (fatal when that label is missing, and the
  result is no orphan). The macros are `[paper] ref_macros` in `linkage.toml`, default
  `["ledger"]` (`docs/LINKAGE.md` rule 4). The pyramids theory paper can drop its
  `\csname ref\endcsname` workaround; that is the pyramids repository's own pull request (Q-0840).
- **A session and the hub's queue see each other** (hub ADR-0034). `PROCESS.md`, "Opening and
  closing a session": at the opening, `wiki queue list --repo <slug>` shows what the queue holds
  for this repository, and a pull request that does an entry's work says `Settles Q-NNNN`, which
  closes it at the hub's next `sync`; at the close, the handoff's `**The queue:**` line says
  `held — <why>` while the next step is the author's or a session's, which stops the night's runs
  here, or `open`; later work goes under a heading that says so ("Open, and not this phase"). The
  scaffold's `HANDOFF.md.in` carries the line, `open`. Why: the queue read only `main` and filed
  work a session's open pull request had done (pyramids, 2026-11-17).

## v0.7.1 — 2026-11-15 — notes on the drafts page

A patch: one workflow addition, no input changed, nothing that passed fails. To adopt: move the `docs.yml` pin to `v0.7.1` (the other pins and `linkage_ref` may move with it).

- **`docs.yml` puts `notes/` on the drafts page.** For a repository with an `[article]` table,
  each `notes/**/*.md` is rendered with the pinned pandoc to `notes/<path>.html` and listed under
  "Notes" on the landing page, titled by its first heading; other files under `notes/` are
  copied beside them. The development head only, never a release channel, which is public. A
  repository without the table builds as before, and no input changed. This retires the last
  hand-written docs workflow (spatial-hemigroup-pyramids). `tests/test_docs_workflow.py`.

## v0.7.0 — 2026-11-15 — an article declares its parts and its phase

A minor bump: a new table, two commands and new workflow behaviour. Nothing that passed fails; every repository without an `[article]` table gains one advisory, and its CI builds and deploys as before. To adopt: move the three workflow pins and `linkage_ref` to `v0.7.0`, add the `[article]` table (docs/LINKAGE.md, "Parts and phase"), and run `linkage init --sync`.

- **The reusable workflows follow the `[article]` table (ADR-0002).**
  - **`docs.yml`.** A first step reads `linkage.toml`. A repository without the table builds and
    deploys exactly as before. One with it:
    - builds the listed parts that exist, the markdown draft among them (`draft/*.md`, pinned
      pandoc, MathJax);
    - lists only what was built on the landing page, and validates only that;
    - deploys when at least one part built and none failed, so a repository at its draft or
      blueprint phase has its drafts page without a workflow of its own;
    - deploys only to a slug the table declares, and never for an anonymous repository.

    No input changed.
  - **`manifest.yml`.** It writes the declaration into the hub as `article-<slug>.json` (the
    projection plus `source_commit`, under the same stamp-excluding diff guard). It emits the
    blueprint manifest only where there is a blueprint, and runs `linkage check` either way.
  - **`linkage init`.** It seeds `.github/workflows/article.yml`, one caller of all three,
    pinned to the release that wrote it, with the Lean job started at `skeleton`.
    `tests/test_docs_workflow.py` runs the new steps.

- **An article declares its parts and its phase: the `[article]` table (ADR-0002, accepted).**
  `linkage.toml` gains `[article]`. It holds `parts` (draft, blueprint, lean, paper: the ones the
  repository will ever have), `phase` (PROCESS.md's, `draft` … `released`), `anonymous`, `site`,
  `cites`, and for an anonymous repository `identity`. `[[modules]]` may carry `phase` and `site`
  instead. What `linkage check` now does with it:
  - It fails on a part the phase requires and does not find (`[phase]`).
  - It fails on a directory or `[paths]` key of an unlisted part (`[parts]`).
  - On an anonymous repository it scans the paper for identifying text (`[anonymity]`). The
    patterns come from the repository's own `linkage.toml`, never from the framework.
  - A repository without the table gets one advisory to declare. Its parts are still inferred,
    as in the previous entry.

  New commands:
  - `linkage parts [--json]` prints the projection that the CI, the hub (`article-<slug>.json`)
    and the research site read.
  - `linkage phase [--advance] [--record PATH]` says what the next phase lacks and moves there
    once nothing is lacking.

  `linkage init` writes the table at `phase = "draft"` and a `draft/README.md`. The draft is now a
  part (`paths.draft`, default `draft/`). `docs/LINKAGE.md`, "Parts and phase"; PROCESS.md, "The
  phases"; `tests/test_article_table.py`. Nothing that passed fails; every undeclared repository
  gains the one advisory.

- **`linkage check` reads a part that `linkage.toml` leaves out as absent, not as missing.** A
  paper-only repository (a conference version whose blueprint and Lean are the long paper's)
  leaves the blueprint and Lean paths out on purpose, and `config.load` filled them with their
  defaults and then exited 2 because they did not exist. A part (blueprint, Lean, paper) is now absent when
  its anchor key is left out and nothing exists at the default path. `linkage check` names the
  absent parts and skips the checks that would read them; a path that is written and does not
  exist is still an error. Commands that need an absent part stop with a config error naming it.
  `linkage init --sync` reads the parts the same way. `docs/LINKAGE.md`, "Absent parts";
  `tests/test_absent_parts.py`. Nothing that passed fails.

## v0.6.0 — 2026-11-14 — a Lean log of the article's own warnings, and the status words

- **`lean.yml`'s build log shows the article's own Lean warnings only (new input
  `own_warnings_only`, default true).** Lake prints the warnings of every module it builds or
  replays, and a pinned dependency is compiled from source in CI: spatial-hemigroup-pyramids' run
  43583992727 printed 645 warnings, 250 of them from `AffineHemigroup` (the affine module's
  export) and `ScaleSpaceCore`, which no consuming repository can fix. lean-action now stops before
  `lake build` and the workflow builds through a filter it writes from a heredoc. A Lake job block
  is the article's own when the file its messages name exists in the package's tree outside
  `.lake/`; a dependency names its files relative to its own root, so no list of module roots has
  to follow the lakefile. A dependency's block is hidden and counted on one closing line unless it
  holds an error; every error, from any package, is printed in full. The own warnings are printed
  as Lake wrote them, counted by kind (`sorry`, the linter, `other`) and by file in the job
  summary, and the first ten that are not a `sorry` become `::warning` annotations on the pull
  request. The unfiltered log is the job artifact `lake-build-log`. The step's exit status is
  still `lake build`'s, and the filter cannot fail or truncate the build (`tee -p`, and a raw
  pass-through on an internal error). On that run's log it keeps all 395 own warnings (259 of them
  the skeleton's `sorry`) and hides the 250. `own_warnings_only: false` hands the build back to
  lean-action. `tests/test_lean_workflow.py` runs the heredoc's text and the two steps on an
  excerpt of the real log; `docs/PROCESS.md` step 5 names `lean.yml` and says what its log shows.
  A minor bump, as a new input; nothing that passed fails.
- **The control-character gate lets a `.bib` indent with TABs.** Better BibTeX's export indents
  every field with one, and the gate, scanning `paper/*.bib` since the previous entry, rejected
  every line of the affine module's two bibliographies. A TAB that only indents is allowed in a
  `.bib`; one after a line's first other character (a `\t` swallowed from `\textit`) is still
  caught, and in every other file type any TAB still is.
- **The control-character gate leaves captured tool output alone.** A file named `*-output.txt`
  is what a command printed, kept as a record: the affine module's freeze-gate logs keep the
  terminal's bold escape around "done.", and two PDF text dumps keep TeX's large-delimiter glyph
  codes. The default scan skips them, so the first sync that scanned `records/` no longer fails
  the blueprint build on eighteen archived logs; a file named on the command line is still checked.
- **The control-character gate scans what the articles' local copies already did; a repository
  without a `blueprint/` gets a sync stamp.** At its next `linkage init --sync` an article's
  `scripts/check-control-chars.py` also scans every paper directory `linkage.toml` names (`.tex` at
  any depth, `.bib`, `.md`; `paper` without a config), `notes/` and `records/` (`.md`, `.txt`) and
  `adr/*.md` (the incidents of 2026-08-24 and 2026-09-19), which three articles had patched by hand.
  `--sync` writes its stamp at `.linkage-scaffold.json` in the repository root when there is no
  `blueprint/`, and `--check` reads either place, so a paper-only article's drift is no longer all
  `unrecorded`.
- **"Frontier" is narrowed to its proper meaning; status is marked with the right word (the
  author's ruling of 2026-11-10).** The rules called anything research-stage "frontier": an unproved
  [T], an unpinned [A], a `budding` note. Drafts followed them and marked results already proved in
  a record or another module, and questions nobody had tried, as frontier (spatial-hemigroup-pyramids
  § 7 had about ten such marks). A statement is now frontier only when a recorded prior-art search
  found no proof of it elsewhere and a recorded serious attempt to prove it failed. The rest take
  their own words and marks: proved elsewhere (a reference, ⟨proved in …, printed in § k⟩), open
  (⟨open⟩), out of scope (⟨not treated here⟩), conjectured (⟨conjectured: the evidence⟩). A missing
  Lean proof is a § 1.1 trust-base fact, never an inline mark. Changed: `WRITING.md` §§ 1 and 4,
  `DRAFTING-GATE.md` items 2, 3 and 6 and the note on un-pinned [A] nodes, `REVIEWER-CONTRACT.md`
  (the `FRONTIER` flag becomes `STATUS` and also covers the wrong word; `linkage review` still reads
  `FRONTIER` as `STATUS`), a gloss in `LINKAGE.md` on the hub's wider `frontier` claim flag, the
  `tighten` skill's wording, and the `write` and `gate` skills re-rendered.

- **`linkage init --sync --check` lists the framework files an article's copy differs in, and whose
  change it is (hub Q-0698, E-0022 part 1).** A scaffold change reaches an article only at its next
  `init --sync`, and nothing said when one was due; `linkage check`'s `[scaffold]` advisory says
  "differs" without saying which side moved. `--check` writes nothing, prints each differing
  framework-owned file with `scaffold` (the framework changed since the last sync), `article` (the
  article edited its copy), `both` or `unrecorded`, and exits 1 on any difference. It reads only the
  scaffold's file list, so a broken `linkage.toml` does not stop it. The direction comes from the hash
  `init` already records in `blueprint/.linkage-scaffold.json`, so no article needs a new sync first;
  a repository without a `blueprint/` has no stamp and reports `unrecorded`.

- **The Tectonic and pandoc downloads retry.** `docs.yml` fetched Tectonic, and `manifest.yml`
  pandoc, from GitHub's release servers once. On 2026-11-08 those servers answered `504` for over an
  hour, and five articles' `main` went red on merges that changed nothing in their builds. The
  downloads now retry five times, ten seconds apart (`curl --retry-all-errors`,
  `wget --retry-on-http-error`), and so does the Tectonic download in `scaffold/claude/cloud-setup.sh`.
  An article gets it when it moves its pin to the tag that carries this entry.

- **`zenodo publish` checks the default preview, not the API's file order (hub Q-0622).** The check
  refused every deposit: the records API lists the zip first with `order` empty on all six released
  records, while the public pages preview the PDF. `publish` now refuses when `default_preview` is not
  the paper's PDF; the file order is printed by `status` and `publish`, labelled as the API's.
  `--allow-file-order` is kept and overrides the preview check. `upload`, `metadata` and `preview`
  are unchanged (`upload` still writes `files.order`); `WISHLIST.md` keeps the sandbox experiment and
  that step.

- **`scaffold/claude/rules/core.md`: a finished pull request opens ready for review.** A cloud session's
  environment told it to open pull requests as drafts, and two finished ones (spatial-hemigroup-affine
  #170, notes-wiki #269) sat as drafts with CI skipped. A draft means unfinished work, the queue
  dispatcher's mark, so "Close a session" now says so. An article gets it at its next `linkage init --sync`;
  the entry in `WISHLIST.md` that asked for it is deleted.

- **`docs/RELEASE.md`: a Zenodo deposit's file order, corrected.** The rehearsal checklist said
  `iso-v0.1` listed the zip first and told a reader to reorder the draft when `status` showed that.
  On the real deposit of the affine paper's `v0.1`, `upload`'s write of `files.order` did not hold
  and `publish` refused a good record: the records API lists the zip first on all six of the
  programme's records, while the two public pages read (`iso-v0.1`, the affine paper's `v0.1`)
  preview the PDF and list it first. The section now says so, and the entry under v0.5.0 stands as
  what was believed then. The check itself is unchanged; `WISHLIST.md` asks for its repair.

- **`linkage release export`: a blueprint chapter may be several files.** `05` in a module's `chapters`
  now takes every `05-*.tex`, in the order the development's `content.tex` inputs them, and the export's
  `content.tex` sets the chapter counter once for the chapter. It refused such a chapter; the affine
  paper's chapter 5 is six files, whose alphabetical order is not their reading order.

- **The plugin's local pilot, recorded (hub Q-0545).** `docs/PLUGIN.md` § "Verifying it — the
  pilot" records the author's install in `spatial-hemigroup-affine` at 0.5.0 and why two lines of
  `claude plugin details` are not faults: `Agents (0)` miscounts an explicit `agents` field (the
  runtime loads `article-kit:mathematician`), and the write skill's ~6.5k on-invoke is the real
  tokenizer's cost, while compaction cuts at `round(len / 4) > 5000`, the unit `linkage.skills`
  budgets in. The budget's comment in `linkage/skills.py`, which assumed the reverse, is corrected.
- **Step 6 closed (hub Q-0545).** The cloud check passed (the `github` source resolves through the
  proxy; affine lists the five skills and the agent), the user-level `mathematician` and
  `fidelity-review` copies are gone, and the hub syncs the mathematician no more. Recorded in
  `docs/PLUGIN.md` with the one thing left unverified: whether a fresh session installs the
  plugin from project settings alone.

## v0.5.0 — 2026-10-24 — the standards as skills, an instruction budget, and a close ritual that matches the hub

- **The version moves with the release (hub Q-0545).** `pyproject.toml`, `linkage/__init__.py`,
  `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` say `0.5.0`. They had said
  `0.1.0` through `v0.2.0`, `v0.3.0` and `v0.4.0`, and the plugin's version is what makes Claude Code
  update an installed copy, so no release since the first had reached a machine that already had
  the plugin. `docs/RELEASE.md` § "Versioning the framework" now names the four files, and
  `tests/test_plugin.py` holds `linkage.__version__` to the same version.
- **The writing, release and drafting-gate standards become plugin skills; a log of what
  instructions load (hub Q-0544, from the engineer office's E-0018 and E-0020).** An invoked skill's
  body is re-attached after a compaction (its first 5,000 tokens). A document the session merely
  read is summarised away, and over 5,000 tokens it returns as a path only. `writing.md`'s "read
  `WRITING.md` in full" (about 6,100 tokens) was therefore lost at the first compaction of a
  drafting session. Three new skills, rendered from `docs/` by `linkage.skills` (the documents stay
  the text of record):
  - `/article-kit:write`: `WRITING.md` §§ 0–4 verbatim, the restraint budget first (~4,700 tokens);
  - `/article-kit:release`: `RELEASE.md`'s rules and checklist (~3,100 tokens). The commands
    would have taken it over the cap, so they stay in `RELEASE.md`, read at their step;
  - `/article-kit:gate <section>`: `DRAFTING-GATE.md` with `context: fork` and
    `background: false`, so the gate runs in a subagent and returns only its verdicts.

  `tests/test_skills.py` fails when a `SKILL.md` drifts from its document. The pointers change to
  match:
  - `writing.md` now says to invoke `/article-kit:write` before drafting and again after a
    compaction, and keeps its digest;
  - `core.md` names the three skills;
  - `PROCESS.md` §§ 7, 8 and 10 and its agents table name them;
  - `blueprint.md` and `ledger.md` call `LINKAGE.md` "the checker's reference", which
    `linkage check` enforces.

  `linkage check` gains a `[plugin]` advisory when the article's `.claude/settings.json` (or
  `settings.local.json`, which overrides it) does not enable `article-kit@article-kit`, so a skill
  pointer with no plugin behind it is reported. The plugin gains `hooks/hooks.json`, run
  asynchronously on `InstructionsLoaded` and on `SessionStart` with the source `compact`.
  `hooks/log_load.py` appends one JSON line per event (session, event, file path, load reason,
  cwd, time; no content) to `${CLAUDE_PLUGIN_DATA}/instructions.jsonl`, and exits 0 on any failure.
  The Q-0542 guard test now holds the scaffold's read-first pointers at none, with a planted
  pointer showing that it can still fire. Articles see the skills once their settings enable the
  plugin (hub Q-0545). `plugin.json` pins a version, so the new skills reach an installed plugin
  at the next framework release.
- **The close ritual stops moving the pin and writing `wiki/log.md`; an instruction budget, checked
  by `linkage shape` (hub Q-0542, from the engineer office's E-0019).** `core.md` § "Close a
  session" and `PROCESS.md` § "Opening and closing a session" step 7 told every article session to
  move the pin in `constellation.json` and write one `wiki/log.md` line, both of which the hub
  forbids ("Session closes do not move it", hub `RELEASES.md`; "a branch never touches `log.md`",
  hub ADR-0031). Both now say a `wiki/log.d/` fragment and a pin moved only at a release, and
  `PROCESS.md` § 1 step 6 says the same for the log line. `PROCESS.md` § "Where each kind of text
  lives" gains the instruction budget, stated from how Claude Code loads files and citing its
  documentation:
  - the resident layer, `CLAUDE.md` plus every unscoped rule, at most 200 lines and 2,000 words
    summed;
  - a path-scoped rule at most 900 words;
  - a file a rule says to read "before" or "in full" at most 5,000 tokens, or made a skill;
  - no inline dated rationale in a resident file;
  - the handoff at most 1,500 words.

  `linkage shape` gains three advisories: the resident sum, a read-first pointer whose target is
  over 5,000 tokens, and inline dated accounts in a resident file. A dated bold opener stays the
  record-block check's, three tolerated as before. `linkage check` prints the resident sum on every
  run. Measured on affine (`6c9fe54`): 2,182 resident words in 208 lines; seven lines of inline
  dated account in `CLAUDE.md`; `writing.md`'s pointer to `WRITING.md` at about 6,100 tokens. A test
  holds the scaffold's own read-first pointers to that one known case, which the skills entry (hub
  Q-0544) removes. Articles get the fixed `core.md` with `linkage init --sync`, which is the
  author's (hub Q-0545).
- **Release checklist: run the export's dry run early where the Lean serves two papers (hub
  Q-0487).** `docs/RELEASE.md` checklist item 1 gains `linkage release export --dry-run`, its
  closure read against the printed statements; `docs/PROCESS.md` § 5 says where a helper lemma goes
  and that the witness, probe and axiom-guard files name the paper's own modules, not the library
  root. The scaffold's rules text holds neither passage, so no `scaffold/claude/` change is needed.
  The WISHLIST entry is removed.
- **`linkage init` writes `LICENSES/`; the export's dry run warns when it is absent (hub Q-0488).**
  Every Lean header names `LICENSES/Apache-2.0.txt`, and the export copies `LICENSES/` — and
  copied nothing, silently, from a repository without it (found by the affine repository's first
  export). `init` now writes both texts (`Apache-2.0.txt`, `CC-BY-4.0.txt`) when absent; `--sync`
  does not, so existing repositories are untouched. `release export` prints a warning naming a
  missing text, under `--dry-run` too. `RELEASE.md` at `extra_files` says that a script exported
  to be run finds the paper's directory under either name (`paper-iso/` or `paper/`).
- **CI runs on `ubuntu-latest` for pull requests (hub Q-0511).** The `check` job was
  `windows-latest`; Linux is now a platform the queue's VM runs (ADR-0028) and costs half as much.
  No test exercises the Windows-only facts (cp1252 console, uv-tool trampoline), so the full suite
  runs on Windows only on push to `main`; the workflow's comment says why.
- **`docs.yml` builds a paper of several TeX roots, so a paper with a supplement is served as
  its two PDFs (hub Q-0485).** Paper VII's isotropic paper is `main.tex` and `supplement.tex`,
  which refer to each other through `xr-hyper`; built alone, `main.tex` leaves every reference
  into the supplement unresolved, so the export's `docs.yml` built a `paper/full.tex` and the
  site served that, while the deposit holds two PDFs. Now `paper_tex` may name several roots
  separated by spaces (`paper/main.tex paper/supplement.tex`), and an extra paper's `tex` may
  be a JSON list. The roots are built in order with their `.aux` kept, then all once more, so
  that each finds the other's `.aux`; the first is published as `paper.pdf` (`<name>.pdf`), each
  further root as `paper.<stem>.pdf` (`paper.supplement.pdf`), and the artifacts README, the
  landing page and the validation of `dist/` list every one. **Why this shape and not the
  other the request offered** (a frozen export publishing its committed `<stem>-<tag>.pdf` and
  `<stem>-<tag>.supplement.pdf` instead of building): it fits the inputs a caller already
  passes, serves a development repository's draft site too (whose `iso.pdf` had the same
  fault), and keeps one path for every PDF the site serves. Publishing the committed bytes of a
  frozen export can still be added after; nothing here precludes it. **What a caller changes:
  nothing** unless it wants this: one root builds exactly as before (one Tectonic run, no kept
  intermediates), every input keeps its type and default, and the per-run artifact `paper-pdf`
  holds `paper.pdf` as it did (and the further roots beside it). New refusal: two roots that
  would be published under one name (`paper.x.pdf` from `a/x.tex` and `b/x.tex`). A caller
  gains this by moving its pin to the release that carries it; the export of `iso-v0.1` can
  then drop `paper/full.tex` from its `docs.yml`, and `research-site` the `paper_label` and
  `files` work-around of `research-site#12`. `tests/test_docs_workflow.py` runs the workflow's
  helper and its two site steps, and builds `tests/fixtures/supplement/` with Tectonic where it
  is installed; the WISHLIST entry is removed.

- **`zenodo status` prints the file order and default preview; `publish` checks them (hub Q-0486).**
  In affine's `iso-v0.1` the published record listed the zip first, and a published record's files
  cannot be reordered. `upload` now writes `files.order` (paper PDF, supplement, zip) beside
  `default_preview` through the records API draft; `status` reads both back by name; `publish`
  refuses when the first file is not the paper's PDF (`--allow-file-order` overrides).
  `docs/RELEASE.md` lists the two lines as a sandbox-rehearsal step. The `order` write follows the
  records API's shape and has not been run against live Zenodo. `tests/test_release.py`; the
  WISHLIST entry is removed.

- **`linkage release export` removes the files it no longer writes (hub Q-0484).** An export over
  an earlier one kept the earlier one's files: in affine's `iso-v0.1`, 81 Lean files the second
  export no longer wrote would have been built and committed, and a renamed supplement PDF stayed
  beside the new one. The export now records what it writes and removes the rest of its tree and
  the directories that leaves empty, keeping `.git/`, `.zenodo-deposition.json` and any `.lake/`.
  A symlink or junction is never followed or removed: it is named and left, and the run exits 1
  without building. It refuses, listing the files, when `--out` is or holds the repository or
  held no earlier export (no `README.md`). `--dry-run --out DIR` lists what would be removed.
  `tests/test_release.py`; the WISHLIST entry is removed.

- **`docs.yml` builds in one job (hub Q-0496).** GitHub bills each job rounded up to a whole
  minute, and the six jobs (`paper`, `extra_paper`, `blueprint`, `web`, `publish`, `deploy`) each
  took 15–60 seconds, so a docs run that did about a minute of work billed five or six. In
  affine (private, billed), 1–17 October, 311 runs did 733 minutes of work and billed 1,856. The
  pieces are now steps of one job `docs`, in the same order and under the same conditions: the
  extra papers are a loop over `extra_papers` in place of the matrix, and Tectonic is installed and
  its package cache restored once. **What a caller gains:** a docs run bills about the minutes it
  works, rounded once, not once per piece; a public caller is not billed and notices only that a run
  is a little shorter. **What a caller changes: nothing.** Every input, secret and default of
  `workflow_call` is as it was, so no `with:` changes. A caller gains this only by moving its pin
  to the release that carries it; callers pinned to an earlier tag keep the six jobs.
  Behaviour kept: a failed build still fails the run and still does not push or deploy; a failed
  PDF build does not hide the other builds' errors; a failed web build still blocks the deploy
  but not the artifacts push; `build_blueprint: false` still deploys nothing. Differences a
  caller can see: the job is one (`docs / docs` in the checks list); the job holds
  `contents: write` (the push token reaches only the push step; checkout no longer persists it);
  the extra papers' per-run artifacts are one `extra-papers-pdf`, not one `<name>-pdf` each.
  `tests/test_docs_workflow.py` pins the single job and the interface.

- **`lean.yml` and `manifest.yml` install `linkage` from a tag, a branch or a full commit sha
  (hub Q-0483).** `docs/RELEASE.md` rule 4 and `linkage pins` allow a `linkage_ref` that is a sha,
  but `git clone --branch` takes a branch or a tag only, so the first `linkage` step failed. Both
  workflows now `git init`, `git fetch --depth 1 <url> <ref>` and `git checkout FETCH_HEAD`; the
  token handling and the error message are unchanged.

## v0.4.0 — 2026-10-14 — a supplement in a release, two probe files, and what the first export of a two-paper repository found

- **`linkage release`: a supplement, and what Paper VII's first export found (hub Q-0451).** The
  isotropic paper is the first release with a supplement, the first whose witness file imports
  its library root, and the first with its abstract and its figures beside `main.tex`. Nothing
  here changes an export that has none of these. New module keys: `supplement` (the export
  carries its PDF in `paper/` and as `<stem>-<tag>.supplement.pdf`, the release gate reads its
  first page, and `zenodo upload` sends it after the paper's PDF, which stays first for the zip's
  name and the default preview: `zenodo.release_pdfs`) and `extra_files` (files exported at their
  own path). Faults repaired, each with a test:
  - a module that imports the library root entered the closure alone, and the generated root then
    imported it back, a cycle: `closure_of` follows the root's imports, `root_file` leaves out
    what imports the root, and the exported guard keeps the development guard's own imports;
  - `theorem Datum.lemma` counted as a declaration of the tag `Datum`, which made every module
    with a lemma in that namespace a root of the closure (`decl_pattern`);
  - the deposit's description was empty when the abstract is in a file of its own
    (`plain_abstract` reads the other sources after `main.tex`); `abstract_macros` now also
    expands a bare `\name`, so that mathematics can be given a plain-text reading; the
    description is HTML-escaped;
  - a figure beside the sources was exported to `figures/`, where the exported paper does not
    look for it; it stays in `paper/`;
  - the generated `content.tex` input `theorems-extra.tex` in an article that has none;
  - the README gave, for a block of several declarations, their names and the words between
    them as the headline's axioms; it reads the headline's own line;
  - local paths in an exported `.py` file were not replaced; `__pycache__` was exported.

- **`[boundary] probes` may be a list, and a qualified tag is found in its own namespace (hub
  Q-0452).** Both for a repository that holds the Lean of two papers of which one is released
  first, so that the release's export holds none of the other's results.
  - `[boundary] probes` is a path, as before, or a list of paths (`Boundary.probes` is a tuple).
    Each file is held to the probe rules, and a headline declaration needs a probe in one of
    them; a file that is missing is reported, and its headline results are not then listed as
    unprobed. With one file per paper, a paper's probe file imports that paper's Lean alone.
    **An article that sets a list needs a `linkage` with this change**: an older one refuses the
    list ("must be a path"), in `linkage boundary` and in every other command, since all of
    them read `linkage.toml`.
  - `find_modules` narrows a tag with a namespace (`Lib.OriginDatum.exponentL`) to the modules
    that declare the qualified name or open that namespace, when several modules declare the
    short name; `def exponentL` under another namespace in another file had made that file a
    root of the release's closure. If the narrowing leaves nothing, the hits stand as before.

- **`PROCESS.md` § 7 says what "page anchors printed before the `[A]` nodes" meant (Q-0413).** The
  clause read as a per-node sentence on which cited facts the statement rests on, which
  `WRITING.md` § 3 assigns to the trust-base subsection. It now reads: each cited fact is stated
  once as a numbered theorem with its page anchor before its first use; which statement rests on
  which fact is § 1.1's table. Wording only; no rule or tool changed.

## v0.3.0 — 2026-10-10 — the trust base read from Lean, and a home for every shared statement

Everything since v0.2.0. Cut for Paper VII (`spatial-hemigroup-affine`), which waits on it for the
cross-module `\ledger{}` (Q-0379), for dropping its hand-made `lean-uses.json` (Q-0389) and for
rule 15's citations (Q-0395), and for Paper V's adoption of rule 15 (Q-0396). A minor bump under
the `v0` rule. **One thing here makes a passing article fail, and it is meant to:**
- the reusable `lean.yml` now runs `linkage check --fresh-axioms` after the build. A marked
  trust-base section that names a ledger entry its statements' axioms do not reach, or leaves out
  one they do, fails the Lean job; before this tag the comparison read nothing in CI.

Nothing else does:
- check 14 (interface nodes) and rule 15 (homes) are advisory;
- a committed `lean-uses.json` fails only when it carries a stamp that no longer matches; an
  unstamped one is an advisory;
- `\ledger{<package>:<id>}`, `\statedin{}` and `\restates{}` are new syntax, used by nobody until
  an article writes them. The two macros arrive with `linkage init --sync`.

A module moves to this tag when it next runs (`docs/RELEASE.md`, "Versioning the framework").

- **`linkage check`, rule 15: a node that tags a shared-library declaration is the declaration's
  home, cites the home, or is reported (Q-0392).** The shared library has no blueprint (hub
  ADR-0026, amended 2026-10-10); a statement's prose is the blueprint node of the article that
  first needed it, and nothing checked that a later article cites that node instead of stating
  the lemma again. `linkage/homes.py` reads the library's `site/library/data.json` (Q-0391) with
  `git show` at the revision the lake manifest pins and classifies each tagging node as home,
  citation, standard material, owed or uncited use. Two macros in the framework's
  `linkage-macros.tex`, both no-ops in the PDF and stripped from the statement text:
  `\statedin{<article>:<label>}` cites a home, `\restates{<article>:<label>[@<sha12>]}` marks a
  repeated statement, which is compared with the home's text where a required package ships it
  and reported as uncompared where none does. Advisory throughout, with one summary line; an
  article that requires no package with a record sees no change. New: `library_article` in
  `linkage.toml` (default `slug`), `--library-record PATH` and `--library-article NAME` on
  `check` (and `$LINKAGE_LIBRARY_RECORD`, `$LINKAGE_LIBRARY_ARTICLE`) for a run against a record
  no article pins yet. **An article picks the macros up with `linkage init --sync`**; until
  then `check` reports its `linkage-macros.tex` as differing from the framework's.
  `docs/LINKAGE.md` rule 15; `tests/test_homes.py`.
- **The reusable `lean.yml` runs `linkage check --fresh-axioms` after the build, and a
  committed `lean-uses.json` export with no stamp is no longer dated by mtime (Q-0388).** Q-0383
  made rule 13's ledger comparison read `#print axioms` under `--fresh-axioms` or a
  `#guard_msgs` pin, but assumed the articles are pinned; none is, and the reusable
  workflows never ran `linkage check` where Lean exists, so the comparison read nothing
  anywhere and "named but not read" was always an advisory. `lean.yml` gains a guard —
  gated the same way as the neighbouring linkage steps (`axiom_guard_file` set, the
  default) — that runs the whole check with `--fresh-axioms` right after the build and
  the axiom guard, so a ledger entry a statement's axioms do not reach, or reach and
  never name, now fails CI. The export's modification-time fallback is gone: CI is
  always a fresh clone, where checkout order rather than edit history sets every file's
  mtime, so it could never honestly answer "is this export current" there. An unstamped
  export is now an advisory (`[lean-uses]`) naming `linkage closure --stamp-export`: its
  currency is unknown, not wrong, and nothing fatal reads it (the author, 2026-10-10); a
  stamped one is still compared by digest and fails when stale, unchanged. The advisory
  for an unpinned, unread declaration now names `--fresh-axioms` and the Lean CI job
  first, pinning second. `docs/LINKAGE.md` rules 11 and 13; `tests/test_trust_base.py`.
  The default (offline) `linkage check` and `linkage closure`'s advisory audit are
  unchanged.
- **`linkage check`, rule 13: a `\leanok` statement's ledger entries are read from `#print axioms`,
  not the source scan (Q-0383).** The trust-base comparison read the `linkage closure` constant map,
  whose source scan resolves identifiers textually and reported Paper VII's affine statements as
  resting on A2, which `#print axioms` shows they do not (Q-0377). It now reads Lean's output under
  `--fresh-axioms`, else the boundary harness's `#guard_msgs` pin; an unpinned declaration is an
  advisory, and the section's named entries are then not compared against it. A committed
  `lean-uses.json` export, still read by `linkage closure`, fails `linkage check` when it is
  stale (see the Q-0388 entry above for exactly how staleness is decided). An article that kept
  the export only for rule 13 can delete it.
- **`\ledger{<package>:<id>}`: a node cites an entry of a required module's ledger (Q-0374).**
  Resolved through the `include <package> @ <revision>` line of `blueprint/trust-boundary.txt`
  against that module's own `AXIOMS.md` at the pinned revision, failing closed when the package is
  not included or the entry is absent there; the manifest projects it with its module. The
  own-module `\ledger{AXX}` is unchanged. `docs/LINKAGE.md`; `tests/test_ledger_module.py`.
- **`linkage check`, check 14: a fully proved node that rests on a ledger entry `\uses` the
  entry's interface node (Q-0356), read from the status line only (Q-0378).** leanblueprint
  paints a node fully proved when it and its `\uses` ancestors have proofs, so an `[A]` node whose
  Lean calls an axiom rendered as proved unless the axiom is itself a node without a proof (Paper
  VII: 41 nodes, fixed there in its #82). `docs/PROCESS.md` § 5 states the convention; the check
  advises (`[iface]`). It reads the `\ledger{}` tokens on the status line (`Node.status_ledger`,
  not projected into the manifest), so an entry an Assignment clause mentions as *not* spent is
  not taken for a spend. `docs/LINKAGE.md` rule 14; `tests/test_checks_interface.py`.
- **`linkage paper` checks every paper's main document in a multi-paper repository (Q-0354).**
- **Process and writing rules** (documents only): a blueprint proof change is mirrored into the
  paper in the same pull request (`docs/PROCESS.md`, Q-0355); the rules from the author's
  pass-6 review of Paper VII (`docs/WRITING.md`, `docs/PUBLICATION-TEMPLATE.md`,
  `docs/REVIEWER-CONTRACT.md`, Q-0375).

## v0.2.0 — 2026-10-06 — a required module's trust boundary by reference

Everything since v0.1.0. Cut for Paper VII (`spatial-hemigroup-affine`), whose axiom guard reads a
`trust-boundary.txt` with an `include` line: `linkage axioms --check` at v0.1.0 reads that line as
an axiom name and fails, so the guard needs this tag's `linkage_ref`. A minor bump under the `v0`
rule. Nothing turns a passing article's advisory into a failure:
- the reusable workflows gain only an optional input (`docs.yml`'s `push_artifacts`, default true)
  and run `linkage boundary` as a no-op without a `[boundary]` table;
- `linkage paper`'s fatal checks run only where an article calls them.

A module moves to this tag when it next runs (`docs/RELEASE.md`, "Versioning the framework").

- **`linkage axioms`: a trust boundary includes a required module's boundary by reference
  (Q-0298).** A line `include <package> @ <revision> [<path>]` in `blueprint/trust-boundary.txt`
  admits exactly the names that file lists in the required package (default
  `blueprint/trust-boundary.txt`), read with `git show` at the commit `lake-manifest.json` pins —
  never the working tree. A package the manifest lacks, a revision other than its `inputRev` or
  resolved sha, an unfetched package or a missing path is refused and admits nothing. Included
  names are reported apart from the article's own and are not looked for in its `AXIOMS.md`; a
  nested include resolves against the consumer's manifest. From Paper VII, which requires Paper V's
  `SpatialHemigroup @ v0.1` and whose first guarded theorem through it would print
  `SpatialLine.fourier_toolbox_levy_unique`. `docs/LINKAGE.md` rule 5,
  `scaffold/claude/rules/ledger.md`, `tests/test_trust_include.py`. The WISHLIST entry is removed.
- **`linkage check` matches a proof moved to an appendix to its shared statement by
  label (Q-0297).** Check 3d (Q-0234) only ever looked directly after a `% shared with
  blueprint` statement for its proof, so Paper VII's move of most §3–§5 proofs into
  appendices (`spatial-hemigroup-affine` PR #45) silently dropped coverage from 18
  compared proofs to 4. A proof with no adjacent match is now looked up elsewhere in the
  paper by an explicit `% proof of <label>` comment, or a single `\ref` in its own
  optional heading (`\begin{proof}[Proof of Proposition~\ref{label}]`) — or, with
  neither, a single `\ref` on the line introducing it with no blank line in between, to
  avoid filing a proof under an unrelated label its introductory paragraph happened to
  cite. A matched proof is compared exactly as the adjacent case, `--pin-shared`
  included; a shared statement whose node has a proof of record but whose paper proof is
  neither adjacent nor matched is now reported `[proof] unmatched` (advisory, counted in
  the summary), with `% proof omitted` as the opt-out for a paper that deliberately
  prints none. Read-only runs: `spatial-hemigroup-affine` went from 4 compared proofs to
  39 compared + 24 unmatched (of 64 proof environments); `spatial-hemigroup-scale-space`
  from 25 compared to 25 compared + 73 unmatched (that paper does not yet use the moved-
  proof convention, so the gain is entirely newly-surfaced unmatched findings). Advisory
  only in both; neither article's exit code changed. `docs/LINKAGE.md` rule 4;
  `tests/test_checks_moved_proof.py`, `tests/test_checks_shared_proof.py`. The WISHLIST
  entry is removed.
- **`linkage check --pin-shared` rewrites a stale statement pin (Q-0296).** The advisory for a
  stale statement pin (a pinned node has moved since the paper was written against it) has told
  the reader to re-pin with `--pin-shared` since Q-0234's proof pins landed, but the stale marker
  was never added to `f.unpinned` — only a never-pinned one was — so `--pin-shared` left it
  untouched and the advisory fired on every run. Fixed to match the proof pin's behaviour, which
  already collects both the stale and the never-pinned case. `tests/test_checks_shared.py`.
- **`fidelity-review` § 5: a card reads an annotation's hypothesis side too** (Q-0236's companion
  line, which its unattended session could not write under `.claude/`). Four delivered WISHLIST
  entries removed again: the scope audit (Q-0108), the drifted shared proof (Q-0234), the deposit
  sentence (Q-0237) and the annotation's hypotheses (Q-0236). Their deletions were undone on
  2026-10-01 when GitHub's "Update branch" merge of `main` into `queue/q-0236` (`749e395`)
  resolved `WISHLIST.md` on the old side.
- **`scaffold/scripts/build-blueprint.sh` tolerates an article with no Lean (Q-0258).** The
  leanok statement/proof-agreement step now runs `scripts/audit-leanok.py --check` only when
  that script exists, rather than unconditionally; a plain `Formalization/` is not the signal,
  since `linkage.toml` requires that path to exist even where there is no Lean development, as
  an intentionally empty placeholder. The web-theorem-list step (`scripts/check-web-thms.py`,
  web.tex's theorem list against theorems.tex) is likewise guarded, and now runs under `--web`
  as well as the default and `--quick` builds, matching `check`. `linkage init --sync` into
  `spatial-hemigroup-affine` (hub Q-0153) had overwritten that article's own copy, which has
  neither script, with the framework's unconditional one, so `bash scripts/build-blueprint.sh
  --quick` exited 2 there.
- **`linkage check` advises on a shared proof that has drifted from its blueprint (Q-0234).**
  A marker's ref may now carry a proof pin, `<label>[@<sha12>]+<sha12>`, over the node's
  `shared_proof` (the proof without its machine-check bookkeeping, reference style reduced). The
  `proof` environment directly after a shared statement is verbatim, tracked by that pin, or a
  `[proof]` advisory (stale pin, or unpinned and different, with where the texts part company);
  `--pin-shared` writes the pin. Advisory under every flag, `--strict-shared` included. From Paper
  V module C, where a referee was sent a circular proof the blueprint had repaired five days
  earlier. `docs/LINKAGE.md` rule 4; `tests/test_checks_shared_proof.py`. The WISHLIST entry is
  removed.
- **The reviewer contract adopted, with a scope-audit mode and the `QUANTITY` tag (Q-0108).**
  `docs/REVIEWER-CONTRACT.md`: the hub's `draft-reviewer` now emits the contract's JSONL records
  (returned as its final message, since it is read-only, and saved by the caller) instead of a
  prose report; a new § "The scope-audit mode" restates every summary surface of a paper (abstract,
  introduction results, conclusion, tables, captions) from the statement it cites and flags the
  mismatches, which `WRITING.md` § 5 and `PROCESS.md` § 8 require before a frozen build; the review
  record gains an optional `mode`; and `QUANTITY` is the tag for a number that does not name the
  object computed. `linkage review` knows the tag and carries the mode (`tests/test_review.py`).
- **`fidelity-review`: a row that repairs an inference pattern says which siblings it checked
  (Q-0235).** `SKILL.md` § 2 and the `REVIEW-fidelity.md` template: a finding that diagnoses a
  pattern rather than a local slip ends its resolution with **Siblings checked:** (the node's
  other clauses and the chapter's other instances, with outcomes) or "none". A labelled clause in
  the resolution cell, not a seventh column, so existing six-column ledgers stay valid. From Paper
  V module C, where R123 and R83 each repaired one clause and left the same defect beside it.
  The WISHLIST entry is removed, with the one for Q-0105, whose rule (admitting a name re-opens
  its card) was delivered on 2026-09-21 (`08bac11`) and whose entry had outlived it.
- **`docs/RELEASE.md` item 8 and "The commands": the site step as `research-site` now runs it
  (Q-0181).** The routing table and generated pages are no longer a manual `npm run routes` /
  `npm run verify` pair: the hub's `notify-site` workflow dispatches `research-site`'s
  `site-sync` on the push that changes `constellation.json` (and daily as a safety net), which
  regenerates, commits, deploys and verifies on its own — the earlier text omitted `npm run
  pages`, which Paper I's `v1.1.0` needed on 2026-09-27. The manual fallback (`npm run routes`,
  `npm run pages`, commit, push, `npm run verify`) stays, for when the workflow cannot run.
- **`linkage lean clones`: the trunk's second-demand rule, observable (Q-0189, E-0010).** A new
  verb finds the Lean members through the hub's `constellation.json` (`--wiki`, else
  `$WIKI_VAULT`), compares every pair that is checked out, and reports the declarations that are
  the same text up to renaming, anchored on the **statement text** rather than the name, with the
  count of matches under different names (the number a rename would move). It exits 1 above
  `--max-clones` (default 0) except for names in `--allow` / `--allow-file`, 2 when it could not
  answer, and has `--json`. The parser is the engineer's survey's, with one repair (a declaration
  ends at the next top-level command, not only the next declaration; the survey missed 6 of 86
  clones at the end of a namespace) and three guards that anchoring on the statement needs
  (definitions anchor on their whole text; a theorem statement under `--min-tokens` tokens does
  too; a declaration's own name is blanked). Config-free, like `prose` and `review`. See
  `docs/LINKAGE.md` § "The trunk's second-demand rule".
- `linkage release zenodo metadata` restores the records API's `pids.doi` when the legacy
  metadata PUT left it empty: it reads the draft back (`Accept: vnd.inveniordm.v1+json`) and, if
  `pids.doi` is empty, reserves it through `POST /records/<id>/draft/pids/doi` (InvenioRDM's own
  REST API, the same call the draft page's "Get a DOI now!" button makes); it refuses, without
  writing further, if the DOI that comes back differs from the one the PDF already prints. Paper
  I's `v1.1.0` draft kept `prereserve_doi` (legacy) but not `pids.doi` after #32's fix, so
  `preview`'s guard still refused it; the author re-reserved it by hand on the draft page, which
  happened to derive the same DOI from the record id. `linkage release export`'s generated
  `.gitignore` now lists `.zenodo-deposition.json` and `*.zip`, which `reserve` and `upload` write
  at the export's root and which a plain `git add -A` there had put in the tagged tree and the
  public zip.
- `linkage release zenodo preview`: the write-back is labelled `application/json`. The draft
  endpoint reads RDM from plain JSON and answers 415 to its own media type, which #32 sent;
  only the read needs `Accept: application/vnd.inveniordm.v1+json`.
- **`linkage release zenodo`: setting the default preview no longer empties the draft.** It
  read the draft from the records API as plain JSON, which Zenodo answers in the legacy
  serialization, and wrote it back as RDM, dropping the DOI, resource type, creators and
  keywords of Paper I's v1.1.0 draft. Both requests now name the RDM media type, and a draft
  that reads without creators, a resource type or a DOI is refused rather than written back.
  A new `metadata` step sets the metadata again from `.zenodo.json` (then the preview) without
  uploading; `status` prints the reserved DOI, type, creators, title, version, keywords and
  licence; and `publish` refuses a draft missing the title, creators, type or reserved DOI.
- `linkage release export --build`: the exported lakefile's `defaultTargets` keeps only the
  libraries the export carries (a `Skeleton` target failed Paper I's v1.1.0 build, whose
  nodes are all proved); an export not beside its repository under a name of its own is
  refused before the build, and a failed `lake-store link` stops it, since either means
  cloning every package and compiling Mathlib (three and a half hours, and a tree that
  `lake-store gc` cannot see). `zenodo upload` names the source zip after the PDF, not the
  export's directory.
- `linkage release zenodo upload` makes the PDF the draft's **default preview**, through the
  records API's `files.default_preview` (the legacy deposit API has no such field); a new
  `preview` step sets it again on a draft uploaded before. The steps print the draft's own
  page, `/uploads/<id>`, not the legacy `/deposit/<id>`, which now redirects to a record page
  that exists only once published. Both found in Paper I's v1.1.0 sandbox rehearsal.
- `linkage release`: a three-part tag (`v1.0.0`, `v1.1.0`) now parses, so the rule 6 gate finds a
  later version's first release; it used to treat Paper I's `v1.1.0` as a first release and skip
  the date-line and version-history checks without a word. And a Lean declaration whose name ends
  in a prime (`sonine_conservation'`) is found, where the pattern's trailing `\b` never matched
  after `'` (and let `foo` match `foo'`). Both found by the first dry run of Paper I's v1.1.0.
- `linkage paper`'s item-count check (`\ref{p}(3)` past a statement's item count) is now
  module-aware (Q-0171): it resolves a label within the referencing file's own `paths.paper`
  module first, falling back to the repository-wide map only when that module defines the label
  nowhere itself. A repository with several paper modules may legitimately restate an earlier
  module's statement under the same label — an abridged copy, not drift, so each module's own
  `\ref`s resolve locally — and the old repository-wide map answered every module's pointers from
  whichever module's copy it read last, failing a correct `\ref{p}(3)`/`(4)` in the module that
  states the result in full against a shorter restatement elsewhere (seven such failures on
  `spatial-hemigroup-scale-space`'s `prop:thorin-subclass`). `linkage check`'s shared-statement
  comparison (rule 4) does not have this blind spot — see `docs/LINKAGE.md` "A label, once per
  module".

- `linkage check` reads a paper's **trust-base subsection** and compares it with the development
  (LINKAGE.md rule 13, Q-0170; requested by `spatial-hemigroup-scale-space` after Paper V's module C
  went stale twice in two days). The paper marks the subsection with `% trust base: begin` and
  `% trust base: end`. Inside it, a row calling a `\ref`'d statement machine-checked or prose-only
  must agree with the node's `\leanok`. The ledger entries the region names must equal those its
  statements read: through the `linkage closure` index for a `\leanok` node, through its `[A]`
  ancestors for any other. A printed `#print axioms` block must carry a `% printed at <commit|date>`
  stamp, may print only Lean core and declared boundary axioms, and must match its `#guard_msgs`
  pin where the boundary harness has one. `--fresh-axioms` also runs `#print axioms` through
  `lake env lean` and compares; the default run needs no Lean. A paper without the marker is not
  read and the check's output is unchanged; with one, the summary gains a `Trust base:` line.
  Fixtures in `tests/test_trust_base.py` cover a matching subsection and each drift.

- `scripts/build-blueprint.sh` is now framework-owned: `scaffold/scripts/build-blueprint.sh`, delivered
  to an article's `scripts/` by `linkage init --sync` (skipped in a repository with no blueprint) and
  reported by `linkage check` as scaffold drift when the copy diverges. Two article repositories had
  byte-identical hand copies; the copies are now deliveries, and the original is here. It also fixes
  the web step on Windows: plasTeX writes the `\lean`-tag declaration list in Python's default
  encoding (cp1252) and died on a non-ASCII Lean name such as `b₀`; the plasTeX command now runs
  with `PYTHONUTF8=1`. Linux CI was never affected. `init` also writes framework-owned files as
  bytes, so a shell script keeps its LF endings on Windows.

- `linkage init --sync` works in a paper-only repository. It reads the slug from `linkage.toml`
  without validating the artifact paths (`config.load(root, validate=False)`), so a repository with
  no blueprint, ledger or Lean directory no longer stops with a CONFIG ERROR. Chosen: the rules for
  artifacts the repository lacks are **skipped**, not copied — `blueprint.md` and `ledger.md`
  without the blueprint, `lean.md` without the Lean directory — and with no blueprint the
  `blueprint/` build files and the stamp are skipped too, so a paper-only repo gets only `core.md`,
  `writing.md` and the `.claude/` seeds. `init` without `--sync` and `linkage check` are unchanged.
- **article-kit is a Claude Code plugin** (ADR-0001 step 6, [`docs/PLUGIN.md`](docs/PLUGIN.md)):
  `.claude-plugin/plugin.json` ships the two shared skills and the `mathematician` agent, and
  `.claude-plugin/marketplace.json` publishes the plugin as the marketplace `article-kit`, which
  `scaffold/claude/settings.json` now declares (`extraKnownMarketplaces`) and enables
  (`enabledPlugins`) in every article scaffolded from it. The skills become
  `/article-kit:fidelity-review` and `/article-kit:tighten`. The manifest *points at* the files
  under `.claude/` rather than holding copies, so the framework's own sessions and every article
  session read one file (hub ADR-0008); `tests/test_plugin.py` fails on a component path that no
  longer exists and on a version that drifts from `pyproject.toml`'s. The hub-owned agents
  (`draft-reviewer`, `archivist`) and the librarian's are deliberately *not* in the plugin: they
  keep arriving through the hub's sync table and the scaffolded `SessionStart` hook, which is why
  that hook stays. Migration off the user-level junction and the synced `mathematician` copy —
  both of which outrank a plugin component — is `docs/PLUGIN.md` § Migration, and is the author's:
  it is under `~/.claude/` and in the hub.
- The release and register scripts are `linkage`'s (ADR-0001 step 5): `linkage release export`
  writes a module's verification export, `linkage release zenodo {reserve,upload,status,publish,
  discard}` deposits it through the Zenodo API with a reserved DOI, and `linkage prose register`
  prints the restraint-budget counts by zone. Every module-specific parameter — chapters, paper
  directory, tag, Lean roots, headline declaration, records directory, stem, title, export
  repository URL, keywords, related identifiers — is read from `linkage.toml`'s `[[modules]]`,
  with the creators, licence and copyright line in `[release]`. `docs/RELEASE.md` § "The commands"
  names these; `spatial-hemigroup-scale-space`'s `scripts/` held them before. Two new `[paths]`
  keys serve the export: `lean_libraries` (this tree's Lake libraries; inferred when absent) and
  `shared_namespaces` (the namespaces a shared package declares, where they differ from its name,
  as `ScaleSpaceCore` declares `ScaleSpace.*`; defaults to `lean_packages`).
- `linkage release export` carries the rule 6 gate: for a release after the module's own first
  tag, the date line must name that first release's version and date, and the version-history
  section must have an entry for the version exported; a first release is exempt from both.
- **`linkage paper`** — a deterministic lint over the paper sources themselves, sibling to
  `linkage check` and box 8 of [`docs/DRAFTING-GATE.md`](docs/DRAFTING-GATE.md). Fatal: a `\ref`
  naming no `\label`, a `\cite` key in no `.bib`, an item pointer past the target's item count
  (`Proposition~\ref{p}(3)` on a two-item statement), a hand-written `\tag{N.M}` carrying another
  section's number. Advisory: the four mandatory declarations, the abstract against
  `PUBLICATION-TEMPLATE.md` § A's 150–250 words, numbered results nothing refers to, cited entries
  with no DOI, and a bare `§`/`Thm.` with neither a citation nor a label nearby. The last three
  fatal checks are the pointer defects found by the blind reviews of Paper I, which no other check
  can see. Reads every directory `paths.paper` names; the declarations, the abstract and the `\tag`
  numbering need the main document (`\begin{document}`) and are skipped for a directory of section
  fragments.
- **The boundary harness — `linkage boundary`** ([`docs/LINKAGE.md`](docs/LINKAGE.md) rule 5), four
  checks the repository-wide axiom guard cannot do, because it reads the *union* of what the guard
  file prints: a `#guard_msgs`-pinned `#print axioms` per headline declaration (with the pinned
  axioms cross-checked against `trust-boundary.txt`, so a pin cannot be widened on its own say-so);
  a positive probe per headline result, `sorry`-free and not stated as `True`; adversarial goals
  kept as isolated `sorry`s and checked to stay `sorry`s; and a definition sharing its name with a
  standard notion. Source text only — no Lean, no toolchain. Opt-in per article through a
  `[boundary]` table in `linkage.toml`, and a no-op without one; `lean.yml` runs it as guard 3,
  with a new `boundary_strict_shadows` input.
- `linkage review <review>.jsonl …` — the aggregator of
  [`docs/REVIEWER-CONTRACT.md`](docs/REVIEWER-CONTRACT.md), which is no longer a draft. It validates
  the reviewers' records (anchor unique in its file, tag in the vocabulary and agreeing with its
  layer, a parseable `B.<n>` section-contract declaration, `refs` labels that resolve), pools flags
  from different reviewers about one defect under one key, proposes cross-section threads, and ranks
  both by the number of independent reviews that found them — severity is recorded and is only the
  last tiebreak. `--json` for the whole aggregate, `--top` to bound the worklist. Exit 1 on a
  malformed record. Adoption is the hub's step: `draft-reviewer` still emits prose, and what it has
  to change is listed at the end of the contract.

- `linkage closure` — the inferred half of the `\uses` edge ([`docs/LINKAGE.md`](docs/LINKAGE.md)
  rule 11). Per `\leanok` node it reads the Lean declaration the node points at — from the
  declaration source, or from an exported constant map (`paths.lean_uses`, default
  `Formalization/lean-uses.json`; `--export PATH`) when the article has a built environment to
  write one from — and diffs the constants it uses against the node's `\uses{}` both ways:
  `[declared]` (a `\uses` target nowhere in the declaration's transitive inferred closure),
  `[inferred]` (a declaration cited directly that no `\uses` path reaches), plus `[empty]` (a
  proved node whose declaration cites nothing of ours while its `\uses{}` names formalised nodes)
  and `[orphan]` (a `lem` nothing depends on in either graph). Advisory only and a separate
  command: it always exits 0, `linkage check`'s exit code is untouched, and nothing here writes a
  `\uses{}` edge — authorship stays blueprint-first. Supersedes the `\uses`-against-imports half of
  `f7sweep.py` for `\leanok` nodes.
- `linkage check` prints a `[uses]` advisory per shared node whose paper proof never `\ref`s (or
  `\cref`s) some of the node's blueprint `\uses{}` targets. Advisory only; the exit code is
  unchanged ([`docs/LINKAGE.md`](docs/LINKAGE.md) rule 4).
- `linkage axioms --check` requires the source's verbatim transcription (LINKAGE.md rule 5): an
  entry that grounds an admitted interface name and has neither a `**Verbatim:**` block nor a
  same-id section in the companion file is an error; an unadmitted entry gets an advisory. The
  companion is `paths.axioms_verbatim` in `linkage.toml`, default `blueprint/AXIOMS-verbatim.md`.

- The scaffold seeds `.claude/sync-agents-hook.sh` and a second `SessionStart` hook for it: it finds
  the hub (`$WIKI_VAULT`, then `/workspace`, siblings, `~/dev`, `~/Documents/Notes`) and runs its
  `sync-agents.sh`, so shared agents such as `draft-reviewer` stay current from an article session.
  Silent when current; exits 0 always. Seeded once: an existing article copies the file and the
  hook entry by hand.

## v0.1.0 — 2026-09-21 — the first pinned release

The framework as it stands after the process home (ADR-0001) and its own test suite and CI. Before
this tag nothing was versioned: `hemigroup-causal-scale-space-kernels`,
`spatial-hemigroup-scale-space` and `scale-space-foundations` called the workflows at `@main`.

**The `linkage` package** (`linkage --help`; a CLI installed with `uv tool install`):

- `linkage check` — every in-repo edge between blueprint, Lean, ledger and paper: `\lean{}` names
  (also those of a shared Lake package), ledger references and `[A]` assignments, paper
  shared-statement markers checked verbatim against the blueprint (optionally pinned by sha, and
  `--strict-shared` to fail on drift), the dependency closure (no proved node may rest on a
  statement proved nowhere), `\leanok` on statements and proofs and the agreement of the two graph
  flags, stray control characters, the render allowlist, scaffold drift; several paper directories
  in one repository. Exit codes 0 (holds), 1 (a defect), 2 (the tooling could not answer).
- `linkage manifest` / `check --emit-manifest --require-render` — the blueprint manifest the wiki
  hub reads (manifest v2: per-label statement text and sha, `\uses` edges, transclusion fields
  rendered by the pinned pandoc, ledger projection, freshness stamp).
- `linkage demand` — the unproved nodes the hub is asking for.
- `linkage axioms --check` — the trust boundary against the ledger; `linkage packages` — shared
  Lake packages.
- `linkage prose extract|baseline|stats` — prose measurement over the paper sources against two
  baselines.
- `linkage shape` — advisories on instruction files that hold records (ADR-0001).
- `linkage init [--sync]` — scaffolds a new article (`linkage.toml`, the LaTeX and plasTeX
  scaffolding, the templates of `CLAUDE.md`, `README.md`, `CHANGELOG.md`, `HANDOFF.md`) and
  refreshes the framework-owned files.
- `linkage pins` — fails when an article repository calls an article-kit workflow, or passes
  `linkage_ref`, at a branch instead of a release. New in this release; the check that keeps the
  pins from drifting back to `@main`.

**The process** (`docs/`): the phases and gates (`PROCESS.md`), the writing standard and use-of-AI
rules (`WRITING.md`), the release rules and checklist (`RELEASE.md`), the linkage spec
(`LINKAGE.md`), the drafting gate, publication template and reviewer contract, the interactive
Lean review tour, cloud sessions; `adr/` holds the framework-wide decisions.

**The session rules and agents** (`scaffold/claude/rules/`, `.claude/`): `core`, `writing`,
`blueprint`, `ledger` and `lean` rules copied into each article by `init --sync`; the
`mathematician` agent; the `fidelity-review` and `tighten` skills.

**The reusable workflows** (`.github/workflows/`, `workflow_call`): `docs.yml` builds the paper and
blueprint PDFs and the dependency-graph view and publishes to the one research site (inputs
`source_ref` and `channel`, `extra_papers` for further papers of a multi-module repository);
`lean.yml` builds the Lean library with a Mathlib cache and authenticated fetch of private
dependencies; `manifest.yml` runs `linkage check` and projects the manifest to the hub. The
framework's own `ci.yml` runs ruff, the pytest suite, the entry point and a scaffolded article.

**Known limits.** `linkage_ref` still defaults to `main` in `lean.yml` and `manifest.yml`; a caller
must pass it (`linkage pins` enforces that). SSF's references are not pinned in this release
(Q-0012: they wait).
