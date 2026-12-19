# The article process

How an article goes from an idea in the wiki hub to a released module, and where every kind of text
lives on the way. This is the map; each phase names the document or skill that runs it. The
decision behind this file is [ADR-0001](../adr/0001-article-kit-owns-the-article-process.md).

An article session does not need to be told any of this: the session rules that `linkage init`
copies into `.claude/rules/article-kit/` load it, and point here.

## Where each kind of text lives

This holds in every repository, the hub's included (hub ADR-0014 is the same table for wiki pages).

| kind of text | home | never in |
|---|---|---|
| **standing rules** of this article (notation, reference policy, a scope decision in force) | the repo's `CLAUDE.md`, short, present tense | — |
| **general rules** (any article would need them) | article-kit: `docs/`, the rules in `scaffold/claude/rules/` | a repo's `CLAUDE.md` or a per-project memory |
| **state**: where the module stands, in numbers that are true today | `README.md`, one short section, rewritten when it changes | `CLAUDE.md` |
| **next session**: what to read, what is open, what waits on the author | `notes/HANDOFF.md`, *replaced* at each session close | anywhere else |
| **history**: what happened when | git and `CHANGELOG.md` | `CLAUDE.md`, `README.md`, the handoff |
| **decisions**: what was decided and why | `adr/`, one file each, append-only; one line on the hub's thread page | the handoff, beyond a pointer |
| **records**: review archives, response plans, process accounts, audits, fix lists | `records/<module>/`, written once, never read as instructions | `notes/` |
| **knowledge**: mathematics learned on the way | the hub's concept note that owns it | the repo |
| **general lessons** | article-kit's `WISHLIST.md`, a `process` item | a lessons file in the repo |

Three consequences, checked by `linkage check`'s `shape` advisories: a `CLAUDE.md`, `README.md` or
handoff carries no dated record blocks and no heading that names a record (Status, History,
Progress); each stays under its word budget; and a finished session prompt is deleted, not kept.
When a file drifts from its purpose, it is rewritten to it; git holds the old text.

**The instruction budget.** How much a session must keep in mind is set by how Claude Code loads
files. `CLAUDE.md` and every rule without `paths:` frontmatter are *resident*: loaded at launch and
"re-injected from disk" after a compaction. A path-scoped rule loads when its files are touched,
and "compaction summarizes [it] away with everything else". Of the files the session read, Claude
Code re-reads at most five after a compaction, the most recently modified first, and "a file over
5,000 tokens comes back as a path reference without its content"
([context window, "What survives compaction"](https://code.claude.com/docs/en/context-window)). An
invoked skill's body is re-attached, "capped at 5,000 tokens per skill". The memory guide asks for
"under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence"
([memory](https://code.claude.com/docs/en/memory)). So a rule that must hold late in a long session
is resident or a skill, and the resident layer is kept small. In every repository:

| what | budget | about |
|---|---|---|
| **resident**: `CLAUDE.md` plus every unscoped rule, the framework's included, summed | 200 lines and 2,000 words | 3,400 tokens |
| a **path-scoped** rule | 900 words | 1,500 tokens |
| a file a rule tells a session to read **"before"**, **"in full"** or **"first"** | 5,000 tokens, its rules first; otherwise a skill | 2,900 words |
| the **handoff** (`notes/HANDOFF.md`) | 1,500 words; a "Decided" log is history and goes to `CHANGELOG.md` | 2,600 tokens |

A resident file carries **no inline dated rationale** ("the author's decision of 2026-10-04, after
…"): the rule stays as one sentence, and the account of how it came to be moves to `adr/`, where a
pointer finds it. These files run about 1.7 tokens per word, so a word budget understates the cost
by that factor; `linkage` estimates tokens as characters / 4. The resident sum counts everything
in the files, fenced code included, since all of it is in context; the per-file `CLAUDE.md` budget
above it counts prose only, so the two differ on a file with much code. `linkage check` prints the
resident sum on every run, and three `shape` advisories report the rest: a resident sum over
budget, a "read … before / in full / first" pointer whose target is over 5,000 tokens, and inline
dates in a resident file. A pointer in a framework rule is reported in every article with "the fix
is article-kit's".

A source read is a record with two parts, not one: the full read,
`records/<module>/READING-<citekey>.md` here, page by page with anchors, is this session's to write;
the wiki source page, `wiki/sources/@<citekey>.md`, is a synthesis of what the programme takes from
it — not a copy of the note — written in the hub, either by the session that closes or by a queue
entry that `wiki queue harvest` raises for a reading note left without one (hub `CLAUDE.md` §
"Session close", step 5).

## The phases

Each phase lists its entry condition, what runs it, and what it leaves.

A repository records its phase and its parts in `linkage.toml`'s `[article]` table, and the
checks, the CI and the research site follow that record ([ADR-0002](../adr/0002-an-article-declares-its-parts-and-its-phase.md);
[`LINKAGE.md`](LINKAGE.md), "Parts and phase"). The `phase` values are the section names below:
`draft` (§ 2), `blueprint` (§ 3), `skeleton` (§ 4), `proving` (§ 5), `fidelity` (§ 6), `article`
(§ 7), `passes` (§ 8), `external-review` (§ 9), `released` (§§ 10–11). `linkage phase` says what
the next phase still lacks, and `linkage phase --advance` moves the repository there in a pull
request once nothing does. A repository that will never have a part leaves it out of `parts`:
a paper-only version of a longer paper lists only `paper`, and goes from `article` on.

### 0. Idea development — in the hub

The idea is developed in the wiki (`$WIKI_VAULT`): a thread page, concept notes, sources through the
librarian. **Leaves** enough material for a draft, and the decision to start a repository.

### 1. A new article repository

Run from the hub or anywhere, once:

1. `gh repo create danielfagerstrom/<slug-name> --private`, clone to `C:\Users\danie\dev\<repo>`.
   The queue's machine reads private repositories through the fine-grained GitHub token
   `queue-github-token`, which lists repositories one by one: add the new repository to that token
   in GitHub's settings, or every read of it fails with a 403.
2. `linkage init --slug <slug> --title "<title>"`: the blueprint scaffolding, `linkage.toml` (its
   `[article]` table at `phase = "draft"`: set `parts`, and `site` once the hub gives the article
   a site slug), `draft/`, the session rules, `CLAUDE.md`, `README.md`, `CHANGELOG.md`, `notes/HANDOFF.md`, `adr/README.md`,
   `.claude/settings.json` and `cloud-setup.sh`.
3. Fill `CLAUDE.md`'s header (what the article is, where it sits) and nothing else yet.
4. The Lean project, when the blueprint has its first nodes: `Formalization/` with a
   `lakefile.toml` that pins `scale-space-lean` at a tag; link the shared package store
   (`python $WIKI_VAULT/lake-store.py link <repo>`); then `linkage init --sync`, which writes
   `.mcp.json` for `lean-lsp-mcp` once `Formalization/` exists. The file comes from the scaffold,
   never from a session: Claude Code treats it as sensitive, and an unattended session cannot
   write it.
5. CI: `linkage init` seeds `.github/workflows/article.yml`, the one caller of the reusable
   workflows (`docs.yml`, `manifest.yml`, `lean.yml`), pinned to the article-kit release that
   wrote it. What runs follows the `[article]` table. The drafts page (`/drafts/<site>/`) shows
   the draft and `notes/` from the first push once `site` is set, and the Lean job starts at
   `skeleton`. The
   repository needs the R2 and `NOTES_WIKI_TOKEN` secrets. Cloud sessions:
   [`CLOUD.md`](CLOUD.md). `lean.yml`'s build log
   shows the article's own Lean warnings only: a dependency's (Mathlib, a pinned export, the core
   library) are counted on one line and kept in the job artifact `lake-build-log`, the own ones are
   counted by kind in the job summary, and every error is printed. `own_warnings_only: false` prints
   everything; the workflow's header says how a file is recognised as the article's own.
6. The hub: the module in `constellation.json`, its thread page, one log entry as a fragment
   `wiki/log.d/<YYYYMMDD-HHMM>.md`, never a line in `wiki/log.md` (hub `CLAUDE.md`, ADR-0031).

### 2. The draft — `draft/<name>.md`

Written section by section in dialog with the author, from the wiki's notes. Statements numbered;
borrowed facts marked with their sources. **Leaves** a complete draft. **The draft is frozen at the
module's first release**: from then on the blueprint is the only text of record, and no "draft
mirror owed" note is written.

### 3. The blueprint — `blueprint/`

Written *from* the draft, node by node: every statement `[T]` (proved target) or `[A]` (analytic
interface), `% draft:` provenance on each node, proofs as publication-quality mathematics.
The axiom ledger `blueprint/AXIOMS.md` grounds every `[A]` node in a page-anchored citation read
from a held copy by the librarian, **with the source's wording transcribed verbatim from the page
image beside the paraphrase**; an anchor without the transcription is not verified. Spec:
[`LINKAGE.md`](LINKAGE.md). **Gate**: `linkage check` clean.

### 4. The statement skeleton — `Formalization/Skeleton/`

Every node's statement is typed in Lean with `sorry` before any proof is attempted; the node is
tagged `\lean{…}\notready`. The statements are then reviewed as a batch: faithfulness to the
blueprint, domain hypotheses, satisfiability by the named instances. The author approves the
decomposition before proving starts. **Leaves** a reviewed skeleton; a node may use a `sorry`'d
upstream node only if it is typed and reviewed.

### 5. Proving waves

Proofs proceed leaf-first along the dependency graph, each by a `mathematician` agent in its own
worktree. **One Lean-building agent at a time** on this machine (two ran it out of memory). Every
merge is gated by `lake build`, the axiom guard run to completion with its exit code checked, and
`linkage check`. A proved declaration moves out of `Skeleton/` and its node goes `\leanok`. Each
ledger entry the Lean declares as an axiom gets its own **interface node**: an `[A]` node stating
the entry as used, `\lean{<axiom>}\leanok`, `\ledger{AX}` and no proof (Paper V's
`prop:fourier-toolbox`). Every node naming the entry on its status line `\uses` that interface node.
Without it the graph paints a node resting on the axiom fully proved, since leanblueprint counts an
axiom against a node only through an unproved node (Paper VII had 41 such, fixed in #82);
`linkage check` advises on a `\leanok` `[A]` node whose `\uses` ancestors include no interface node
for an entry it names (check 14). When a
Lean proof takes another route than the printed one, the blueprint proof is rewritten to the checked
route, and the pull request that rewrites it re-transcribes the paper's copy of that proof or
statement in the same pull request, opening only once `linkage check` shows no new proof drift or
stale pin introduced by the branch (drift already on the base stays advisory). Statement changes
in the safe direction (narrowing, splitting, restating an interface at its source's letter) carry a
`% CHANGED` marker and a ledger row; a widening waits for the author. The marker goes on its own
line, before the changed text, never after it — appended after a replacement
that stopped mid-line, it turns the rest of that line into comment, which the scaffolded
`scripts/check-swallowed-prose.py` gates (the manifest workflow runs it on every pull request).

In a repository whose Lean serves more than one paper, a helper lemma goes in a file of the first
paper that needs it, or in a shared file that imports neither paper's results; never in a file of
a paper that does not need it, since the other paper's export would then carry that file and what
it imports. The witness, probe and axiom-guard files name the paper's own modules, not the library
root, for the same reason (`import MyLib` brings the whole library into an export's closure). Run
the export's dry run early ([`RELEASE.md`](RELEASE.md), checklist item 1) to see the closure.

### 6. The fidelity review

Does the Lean prove what the article states, or something weaker, vacuous or junk-valued? The
`/article-kit:fidelity-review` skill (`.claude/skills/fidelity-review/`). Run when the formalization phase
closes, and again for every interface admitted after it: admitting a name re-opens its card.
**Leaves** `blueprint/REVIEW-fidelity.md` with its verdict and the fixes landed.

What the review concludes by hand, the **boundary harness** then keeps true by machine: a
`[boundary]` table in `linkage.toml` naming the headline declarations, their per-theorem
`#guard_msgs` axiom pins, a positive probe apiece, and the adversarial goals that must stay
unprovable. Set it up as the review closes — its four findings are the review's own questions
asked on every push — and run `linkage boundary` beside `linkage check`. The rules and the
table's shape are in [`LINKAGE.md`](LINKAGE.md) rule 5, the adopting edit and a worked example in
[`templates/boundary-harness.md`](templates/boundary-harness.md); `lean.yml` runs it beside the
axiom guard, on source text alone, so it costs seconds and needs no toolchain.

### 7. The article — `paper/`

Before a section is written, the drafting gate: [`DRAFTING-GATE.md`](DRAFTING-GATE.md)
(`wiki gate --slot … --worklist` from the hub), run as `/article-kit:gate <section>`, a skill that
takes the gate to a subagent and brings back only the box verdicts.
Then, per section: one `.tex` file; statements
transcribed verbatim under `% shared with blueprint` markers (`linkage check` reports each
`verbatim`); the proofs of record; each cited fact stated once, as a numbered
theorem with its ledger page anchor, before its first use (`WRITING.md` § 3, "borrowed facts are
stated, not folded in"); the trust base in one subsection (§ 1.1) with the headline `#print axioms`
block and the table of which statement rests on which fact. That table is the only place the
dependence is said: no sentence before an `[A]` node lists the facts it rests on (`WRITING.md` § 3). The writing standard is
[`WRITING.md`](WRITING.md), its drafting rules (§§ 0–4) invoked as `/article-kit:write` before a
section is drafted and again after a compaction; the section contracts and the exposition rubric
[`PUBLICATION-TEMPLATE.md`](PUBLICATION-TEMPLATE.md). A module that follows another restates what it
uses of it. Changes the paper forces on shared text are made in the blueprint and re-transcribed
(the article mirror). The reverse direction binds too, under the same gate (§ 5): a pull request
that changes a proof of record or a shared statement for the blueprint's own reasons re-transcribes
the paper's copy in that same pull request, opening only once `linkage check` shows no new proof
drift or stale pin introduced by the branch.

### 8. The passes

In this order, each on the text as it then stands, with `/article-kit:write` invoked for every pass
that revises prose:

1. **Readability**, against `PUBLICATION-TEMPLATE.md` § B and § C: each section opens with its aim,
   terms at first use, figures where an object needs to be seen. Each section and subsection
   opening, and the connective prose between statements, is judged against the approved
   introduction's register (a motivated question, what follows, a list where the path is long),
   not only by sentence length and clause counts: an opening that condenses the section's content
   fails even when its sentences are short (Paper VI, pass 6). A blind reviewer of this pass is
   given the approved introduction as its calibration. `linkage prose register --enumerations
   --terms` locates the announced count and the class defined in prose (`WRITING.md` § 3).
2. **Register**, blind: one fresh `draft-reviewer` agent (opus) per section, flags only
   ([`REVIEWER-CONTRACT.md`](REVIEWER-CONTRACT.md)); triage per tag; fixes at exact anchors. The
   counts by zone (prose, shared statements, proofs) are the register script's. The review of § 1
   also runs the contract's two introduction checks: the blind-reader test of each contribution,
   and the passage on the aim and its reach.
3. **Scope audit**: restate every claim of the abstract, the introduction and the conclusion from
   its statement and compare. Every such pass so far has found a dropped hypothesis.
4. **Length**, only where there is a page limit: the `/article-kit:tighten` skill.
5. **The AI statement**, from the session archive through the `archivist` (sonnet), on the rules of
   `WRITING.md` § 6; numbers re-derived, never restated. The rule for every derivation, at this pass
   and again at the release's freeze (§ 10):
   - *The method is written down so that it reruns.* The module's process account
     (`records/<module>/PROCESS.md`, "By the numbers") states it, and the script that computed the
     figures is saved beside it (`records/<module>/ai-figures.py`). It names:
     the **cut**, the archive's sync and its last turn in UTC; the **core**, by rule (the sessions
     whose repository tag starts with the repository's name, its worktree sessions, the hub
     sessions named for the paper), with each exception named by session id and why (a CI session
     left out, a duplicate counted once, a run whose tag lacks the prefix counted in, with the
     figures without it); the **ceiling**, the core plus the hub's coordinating session and its
     shift sessions, counted whole, each by id and title; the **typed words**, the archive's
     `typed_words` (which already leaves out tool results) less the typed turns that are not the
     author's, by how they open: a notice opens with `<side-sessions-event>` or
     `<ci-monitor-event>`, a brief an agent wrote for a session it started with "Background (from
     the session", and the pasted text is each `<pasted_content>` block with its tags, counted
     both kept and out; a turn taken out by reading it (a report or terminal output pasted without
     the tags) is listed by session, timestamp and words. **Active time** is the archive's
     `active_s`: each gap between turns capped at fifteen minutes, subagents' time included, so not
     the author's hours. The agents' words are `assistant_words`, subagents included. The range
     quoted runs from the ceiling with the pasted text kept to the core with it out.
   - *Rerun first.* The next derivation first reruns the method of record at the previous cut and
     compares it with the record, figure by figure: the sessions, the active hours, both typed
     counts, the agents' words and the excluded words. A figure that does not reproduce is explained
     or the method fixed. Only when every figure reproduces the record, or each remaining
     difference is explained and named in the account, does it compute the new cut. Figures from a
     method that has not reproduced the record are not printed, and a provisional figure withdrawn is named as withdrawn. The pyramids
     computation paper's provisional 14.5 to 90.4 to 1 (2026-11-28) came from a method rebuilt from
     a loose description: rerun at the earlier cut, its typed words were 1,866 against the record's
     2,501, and its ceiling held another paper's hub session in place of the coordinating session.
     The rebuild that reproduced the cut gave 12.9 to 75.6.
   - *Where the two records differ.* The rule follows the pyramids method
     (`spatial-hemigroup-pyramids`, `records/pyramids/PROCESS.md` "By the numbers" and
     `ai-figures.py`, 2026-11-30), which extends the affine one (`spatial-hemigroup-affine`,
     `records/affine/ai-figures-2026-11-04/`, `rec3.py`). The affine script takes typed turns out
     from a hand-made table (`EXCL`: the external reports and terminal output, found by reading
     every typed turn of 100 words or more in the added sessions), has no rule for notices or
     briefs, and removes the pasted blocks only as a sensitivity row; its quoted low end keeps the
     terminal text. That row counts only the words inside each `<pasted_content>` block, where the
     pyramids script counts each block with its tags. Both take the sync whole: the affine script
     records its cut as `CUT`, the archive's last turn, and asserts no turn is later. Its core adds the sessions whose title or branch names the
     module, where the pyramids core uses the worktree path. Both ceilings count the same four hub
     shift sessions. The affine module's next derivation reruns `rec3.py` at its cut, then moves
     to this rule and says which figures moved.
6. **The author's section-by-section review.** The session applies the comments; a comment that
   states a general rule goes to the wishlist the same day.
7. **Citation audit**: every page-anchored citation in the prose read against the held copy, late,
   by an agent that did not write the sentence.
   - *The list:* `linkage citations --inventory` (JSON: file, line, key, form, locator, the
     paragraph with comments stripped, the zone, and the blueprint node of a shared statement)
     covers `\cite[loc]{key}`, `[\sscite{key}, loc]` (several to a bracket too),
     `\prog{module}{loc}` and `\progpaper{module}` (keyed by the citekey the paper's
     `progkey@<label>` map gives, the label kept as `module`) and the bare forms. Split the rows
     into checker groups by source; a later round re-reads only the rows that changed.
   - *The checkers return text.* A subagent's write into the repository is refused ("subagents
     should return findings as text"), so the brief asks for a table in the reply, one row per
     inventory id, and the session files it unchanged as `findings-<group>.md` under the module's
     records (`records/<module>/citation-audit-<paper>/`).
   - *Page ranges.* The brief says: a page range must cover the item, a single page is where the
     cited part is. In the pyramids theory audit four of six wrong locators were in the author's
     own released modules (a clause on the page after its theorem's first page, a remark on the
     last page of a section cited at its first page), and most minor rows were single pages that
     should have been ranges.

### 9. External review

A build is frozen at a named revision; the author runs the review prompt in other systems, the
first round in another vendor's system, and saves each output verbatim into
`records/<module>/reviews/` with the system in the filename. The prompt's template is
[`templates/external-review-prompt.md`](templates/external-review-prompt.md). Every finding is
verified against the text, the blueprint and the sources before anything is changed; the response
plan (`records/<module>/PLAN-review-response.md`, `-round<N>` for later rounds) sorts them into decisions for the author and
batches of work. A change to the paper after a build is frozen means a new freeze.

### 10. Release

[`RELEASE.md`](RELEASE.md): the rules, the checklist, and the order of the commands (the DOI
reserved first, the first page checked by the scripts, the verification export where the repository
stays private). The rules and the checklist are the skill `/article-kit:release`, invoked before
the first release step and again after a compaction; the commands are read from `RELEASE.md` at
their step. At the freeze the AI figures are re-derived to the archive's last sync, on the rule of
§ 8 pass 5: the method of record rerun at the previous cut first.

### 11. After the release

The librarian's deposit and its report of uncited holdings; the postdoc round (hub); the restored
draft date line; the general lessons filed to article-kit's `WISHLIST.md`; the records of the module
under `records/<module>/`; `notes/HANDOFF.md` rewritten for the next module.

## Opening and closing a session

**Open**: read `notes/HANDOFF.md`, then what it names. The rules in `.claude/rules/article-kit/`
are already loaded. `git status` first after any crash. Then what the hub's queue holds for this
repository, `wiki queue list --repo <slug>` (the member's slug in the hub's `constellation.json`;
`--vault` or `$WIKI_VAULT` names the hub): an entry whose work this session does is named in its
pull request, `Settles Q-NNNN`, and closes when that merges; one this session makes moot is the
author's to drop, said in the pull request.

**Close**, in this order:

1. `CHANGELOG.md` under Unreleased: what changed and why, statements renumbered or withdrawn.
2. A decision taken: one file in `adr/`, and its line on the hub's thread page.
3. `README.md`'s state section, if the state changed: rewritten, not appended to.
4. `notes/HANDOFF.md`: rewritten for the next session. It says what to read, what is open and
   what waits on the author, as of now. It does not say what this session did. Its line
   `**The queue:**` says whether the queue's night runs may work here meanwhile: `held — <why>`
   while the next step is the author's or a session's and a run would collide with it (the
   author's section review, a drafting pass, a Lean wave in flight), `open` otherwise. Work that
   belongs to a later phase goes under a heading that says so ("Open, and not this phase"), which
   the queue does not take up. The hub reads the handoff from this session's open pull request,
   before the author merges it (hub ADR-0034).
5. A general lesson: a `process` item in article-kit's `WISHLIST.md`.
6. A source read this session: its wiki source page, written in the hub (see "Where each kind of
   text lives" above) — if the session does not close it, `wiki queue harvest` picks it up.
7. The hub: pull; one log entry as a fragment `wiki/log.d/<YYYYMMDD-HHMM>[-<n>].md`, headed
   `## [YYYY-MM-DD] operation | Label`, since "a branch never touches `log.md`" (hub `CLAUDE.md`,
   "index.md and log.md", which gives the name and the header; ADR-0031); `wiki lint`; commit, push.
   A fragment in `wiki/log.d/`, never `wiki/log.md` itself.
   The pin in `constellation.json` moves only at a release: "Session closes do not move it" (hub
   `RELEASES.md`, "What a pin means").

## Agents, skills and models

| who | for | model |
|---|---|---|
| `mathematician` (article-kit) | blueprint nodes, Lean, the ledger | opus; fable for a node that resisted opus |
| `librarian` (library repo) | every source, every page anchor; dispatch is pre-authorized | sonnet |
| `draft-reviewer` (hub) | blind review of one section's prose | opus |
| `archivist` (hub) | the process record, the AI statement's numbers | sonnet |
| `/article-kit:write` skill | every prose draft or revision (§§ 7, 8) | — |
| `/article-kit:gate` skill | the drafting gate, in a subagent (§ 7) | — |
| `/article-kit:release` skill | the release (§ 10) | — |
| `/article-kit:fidelity-review` skill | phase 6 | opus reviewers |
| `/article-kit:tighten` skill | page limits | — |

Every `Agent` call sets `model`. Mechanical days run on opus, days that prove or draft new
mathematics on fable (the rubric: `~/.claude/CLAUDE.md`).

**How they reach a session.** article-kit's own — `mathematician` and the five skills — arrive as the
`article-kit` **plugin**, which is why the skills are namespaced. They arrive only once the
article's `.claude/settings.json` declares the marketplace and enables the plugin (`linkage check`
reports an article that does not), and only at a plugin version that ships them:
[`PLUGIN.md`](PLUGIN.md), with the migration off the user-level junctions. The hub's own (`draft-reviewer`, `archivist`) and the librarian's stay owned
by their repositories and are kept current by the `SessionStart` hook
(`.claude/sync-agents-hook.sh` → the hub's `sync-agents.sh`). No agent has two homes.
