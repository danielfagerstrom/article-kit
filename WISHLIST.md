# Wishlist — requests to the framework from other constellation members

Inbound feature requests from other members of the research constellation — the wiki hub, the
librarian, and **any article repo** — for things they want *from this repo*: `linkage` checks and
CLI behaviour, manifest/emitter capabilities, blueprint scaffolding, reusable CI, the shared
mathematician agent, the process docs.

**The pattern.** A member working in its own repo, when it finds it needs something from the
framework, records the need here instead of context-switching to build it — then keeps going with
its own work. The maintainer triages these into [`ROADMAP.md`](ROADMAP.md) on its own schedule.
Same one-way principle as every cross-member reference: the requester states a need; the owner
decides whether and when to fulfil it. The mirrors point the other way: `notes-wiki/WISHLIST.md`
(requests *to the hub*), `library/WISHLIST.md` (requests *to the librarian* — where this pattern
began), and each article repo's own `WISHLIST.md`.

**What belongs here rather than in an article's wishlist.** Anything a *second* article would want
too. A request for a blueprint node, a proof, or a ledger entry is that article's; a request for a
new check, a manifest field, or a scaffolding change is the framework's. When in doubt, ask whether
fulfilling it would mean editing `linkage/`, `scaffold/`, `.github/workflows/` or `docs/` — if so,
it belongs here.

**Format.** One `##` section per request: what is wanted, who wants it, why (what it unblocks on
their side), and — if the requester has one — a suggested shape. Date it. **A fulfilled entry is
deleted** in the commit that fulfils it, whose message names it: git and `CHANGELOG`-style commit
messages hold the history, and this file holds only what is still wanted (ADR-0001).

**`process` items.** A general lesson an article session learns about the process (a rule the
next article would need, a step that was missing, an instruction that was not found) is filed here
as a `process` item at the close of the session that learned it, with its evidence. The
maintainer turns it into a change to `docs/`, a session rule in `scaffold/claude/rules/`, an agent
or a skill, and deletes the item. A lessons file inside an article repository means this failed.

---

## process: skills and agents as a Claude Code plugin

**Wanted by** ADR-0001 step 6, 2026-09-21.

The shared skills (`fidelity-review`, `tighten`) reach an article session only through user-level
junctions (`tighten`'s is not installed on this machine), and the shared agents through the hub's
`sync-agents.sh`, which runs only when a hub session starts. **Suggested shape:** article-kit as a
plugin (`.claude-plugin/plugin.json`, `skills/`, `agents/`) in a marketplace declared by each
article's scaffolded `.claude/settings.json` (`extraKnownMarketplaces`, `enabledPlugins`). The docs
say this loads in single-repository cloud sessions too. Pilot on one repository, locally and in the
cloud, before any other depends on it; note that plugin agents rank below `~/.claude/agents/`, so
the synced copies must be removed when the plugin takes over, and that plugin skills are
namespaced (`/article-kit:fidelity-review`).

---

## Sync shared sub-agents from an article session, not only from a hub session

**Wanted by** the wiki hub, 2026-08-15. Falls out of closing your `draft-reviewer` wish.

**What.** A `SessionStart` hook in `scaffold/`'s `.claude/settings.json` that keeps the constellation's
**shared** sub-agents current in `~/.claude/agents/` — the job the hub's `.claude/sync-agents.sh` does
today, running only when a *hub* session starts.

**Why.** Claude Code registers agents when a session starts, so a shared agent is installed user-level
and the installed copy is derived from whichever repo owns it (hub `adr/0008`; the mechanism exists
because an installed `librarian` was once found 12 days and 228 lines behind its source). But the sync
fires from one repo's hook. That was fine while both shared agents — `librarian`, `mathematician` — were
dispatched *from* hub sessions: the session that needed them was the session that refreshed them.

`draft-reviewer` breaks that coincidence. It was project-scoped to the hub and therefore invisible from
an article session, which is exactly where prose review is now wanted, since with one repo per article
the author drafts in the article repo. The hub has made it shared (its `AGENTS` table gained a `.`
sentinel for hub-owned agents; ownership stays with the hub, as the reviewer also targets wiki notes).
So it is the first shared agent used **mainly from article sessions** — and an author who works in an
article repo for a week gets whatever their last hub session installed, with nothing announcing it. The
failure mode is a silently stale reviewer, which is the same failure `adr/0008` was written to end,
reappearing one repo over.

**Suggested shape.** Cheapest correct version: scaffold a hook that locates the hub (`$WIKI_VAULT`, then
the usual candidate sweep) and runs its `sync-agents.sh`, staying silent when everything is current and
never blocking a session start — the script already has both properties and a `--check` mode for CI. If
you would rather the framework not depend on a hub script, the alternative is to lift the ~60 lines of
table-plus-copy into `linkage` and have every repo, hub included, call that; then the table becomes
framework data, which may be where it belongs anyway.

**Not urgent, and the hub is not blocked.** `--check` still reports staleness, and the local failure is
a stale agent rather than a missing one. Recorded now because it is the kind of gap that is obvious
while the context is fresh and invisible six weeks later.

---

## Relabel the dependency graph's orange border for the statement-first workflow

leanblueprint's legend describes the orange border (`\notready`) as "the statement of this result
is not ready to be formalized; the blueprint needs more work". Under the constellation's
statement-first convention (`Formalization/Skeleton/`, the `notready` middle state), a `\notready`
node is one whose statement is typed and reviewed and whose proof is pending or whose interface is
unadmitted — the opposite of "needs more work on the blueprint". The colouring is right; only the
description misleads a reader of the published graph (raised on Paper V's graph, 2026-09-10).

leanblueprint lets a document redefine a colour and its description (its `blueprint.py` reads
`node_type`, `color`, `color_descr` from a command and extends the legend from them at post-parse),
so the fix is one line in the framework's scaffolding, not in any article: override the
`not_ready` description to read "statement typed and reviewed; proof pending, or an interface not
yet admitted". Keep the colour. Every article gets it on the next scaffold sync.

---

## `linkage paper` checks only one main document when a repository holds several papers

`paper.lint` takes the first source carrying `\begin{document}` across *all* of `cfg.papers`
(`linkage/paper.py`, `src.main = next(...)`), so in a repository with two papers only one main
document gets the declarations, abstract-length and `\tag`-numbering checks; the other paper's
front and back matter go unchecked while the run reports `PAPER LINT OK`. Seen in
spatial-hemigroup-affine after its split into `paper/` and `paper-iso/` (its ADR-0001, #53,
2026-10-04): the summary line names `paper/main.tex` only. Paper V's `paper-b/` and `paper-c/` are
fragments without a main document, so the gap did not show there. A second symptom of the same cause: the
declaration headings are counted across *both* directories, so `paper/main.tex` reported "4/4
declarations" while it had none and `paper-iso/` had all four. The affine repository checks its second
paper with a local script meanwhile (`records/affine/check-paper-iso-backmatter.py`, #54).

Suggested shape: group the sources by paper directory and run the main-document checks once per
directory that has a main document (a directory of fragments stays the normal "no main document"
case), printing one `main document …` line per paper and prefixing each finding with its directory.
The reference and cite-key checks can stay global, since `\ref`s across papers are already resolved
against the union.

---

## process: a proof change mirrors into the paper in the same pull request

Lesson from spatial-hemigroup-affine (Paper VII, 2026-10-05). The Lean session rewrote blueprint proofs
to the Lean route (`% CHANGED ... proof rewritten to the Lean route`) and merged them, while the papers
transcribe those proofs verbatim; each merge left the papers' copies drifted, and a separate mirror pull
request was needed four times in one day (#58, #62, #66/#67, #69), each racing the next Lean merge.
PROCESS.md § 7 says "changes the paper forces on shared text are made in the blueprint and
re-transcribed (the article mirror)", but not the other direction: who mirrors when the blueprint
changes for its own reasons (a formalization rewrite, a referee fix).

Done: PROCESS.md §§ 5 and 7 now each state the rule in both directions (Q-0355). Still open: a
session rule in `scaffold/claude/rules/` carrying the same wording as template content for every
article repository's `.claude/rules/` (the affine repository's own version stays local to its
`CLAUDE.md`, #69); and, optionally, a `linkage check --strict-proofs` that fails on drift introduced
by the branch (drift present on the base stays advisory), so CI enforces it.

---

## `\ledger{}` for an entry of a required module's ledger

From the same pull request (blind-review finding IFN-3). The affine module's Lean spends one interface
of Paper V's package (`SpatialLine.fourier_toolbox_levy_unique`, V's ledger A3), and it is included by
reference since Q-0298. Its blueprint interface node `prop:line-levy-unique` is `[A]` but has no form
to ground it in: `\ledger{A3}` would resolve against this module's own A3. Check 7 passes today only
because the prose says "entry A3 of [V]'s axiom ledger", which matches `A\d+`; a rewording would fail
it. The manifest also projects `ledger: []`. Suggested: `\ledger{V:A3}`, resolved through the
`include` line of `trust-boundary.txt` against the required module's `AXIOMS.md`, and projected into
the manifest with its module.

---

## process: writing rules from an author's section review (Paper VII, pass 6)

The author's first comments on the isotropic paper of spatial-hemigroup-affine (2026-10-06, PROCESS.md
§ 8 pass 6, its introduction), after passes 1–3 and two blind reviews had passed it. Each is a general
rule; the first two are not in `WRITING.md` or `PUBLICATION-TEMPLATE.md`, the third is and was not
enforced:

1. **Programme-internal labels never reach the reader.** "the line paper [V] [2] and its cone module
   [B] [3]": the roman numerals of the programme's papers and the letters of their modules mean
   nothing to a reader. A cited paper is named as any paper is (author and year, or the bibliography
   number with a word of what it is). Where shared statements carry such a label (`[V, Thm.~7.3]` in a
   blueprint statement transcribed verbatim), the label should be a macro the blueprint and the paper
   define differently, as `\ledger{A3}` already prints the paper's cited-fact name: the blueprint keeps
   its short form, the paper prints a real citation, and `linkage check` still compares source text.
   Suggested: a `WRITING.md` § 1 rule, a scaffold macro (`\prog{V}{Thm.~7.3}` or similar), and a
   `linkage paper` advisory on a bare `[V`/`[B`-style label in paper prose.
2. **The introduction poses the questions before the answers, in plain language.** The paper's
   "answer" paragraph summarized every result with its technical detail in one paragraph (classes,
   polar profiles, thresholds, Bessel functions, extreme rays), and its prior-work paragraphs did the
   same; the author found them unreadable. The introduction says what is asked and why, then what is
   found, at the level of a reader of the abstract; the technical statement of each result is its
   section's. Suggested: a line in `PUBLICATION-TEMPLATE.md` § B.2 and a reviewer flag
   ("introduction states a result in more technical detail than the question it answers").
3. **Every name carries a real reference, and a term below the reader's floor is cited where it is
   introduced** (`WRITING.md` § 3 has the second half). Missed by every pass: "due to Zolotarev and to
   Wolfe" citing only Sato's remark that names them, and self-decomposable laws and the Matérn
   covariance introduced without a source. Suggested: the register reviewer's vague-attribution tag
   extended to a named author without a bibliography entry of their own, and to the first use of a
   named class or family without a citation.
4. **A cited result is stated with its citation, not re-justified** (the author on § 2, same day): "if we
   cite something, we don't need to explain how it is proved or what axioms it is based on, it is the
   job of the cited paper." The papers had sentences retelling how a cited paper proves a fact and on
   which axioms it rests ("In [B] the existence of the delay law ..."), a habit carried over from the
   blueprint's annotations, which record exactly that for the trust base.
5. **No sentence whose only content is what is *not* used** ("No statement of this paper uses those
   facts ..."): it does not clarify anything for a reader; what rests on what is said once, in the
   trust-base subsection. Same origin: blueprint-annotation vocabulary leaking into paper prose.
6. **A concept a reader of the target venue does not know is introduced, not only defined**: the
   author asked for an introduction to subordination "for a computer vision reader" before its
   definitions — what it is in plain words, why it matters to the paper, one familiar example.

   Suggested for 4–6: a `WRITING.md` § 2 line on blueprint vocabulary in paper prose (provenance,
   non-use, axiom accounting belong to annotations and the trust base), and register-reviewer tags
   for each.

The author on § 3 of the same paper (2026-10-10):

7. **A result the paper restates is cited at its restatement.** § 2 restated the earlier papers'
   definitions and theorems, and § 3 still cited the earlier papers ("in the sense of [V, Def. 3.1]",
   with the axioms listed again inside a lemma). Once a statement has a number in this paper, every
   later use refers to that number; the original's number stays on the restatement only. The cause is
   again a blueprint statement transcribed verbatim: the blueprint has no § 2, so it cites the source.
   Suggested: a second macro beside the label macro of rule 1, taking the paper's own label
   (`\restated{V}{Def.~3.1}{def:line-family}`), which prints the located citation in the blueprint and
   `Definition~\ref{...}` in the paper; and a `linkage paper` advisory on an external located citation
   whose target the paper restates (the restatement's title names it).
8. **A subsection opens by saying what it does and why it works, before its first statement.** "Now it
   is basically a list of statements": two sentences and four lemmas. Rule 6 at the scale of a
   subsection: the idea in the reader's own terms (here a projection of a kernel onto a line, the
   projection-slice theorem), then the plan. Suggested: a reviewer flag on a subsection whose prose
   before the first numbered statement is under some length, and on a definition introduced with no
   sentence saying what it is for or how it relates to the notation already in use ("a reminder that
   `k_d` comes from (2.1)").
9. **Axioms are stated as a definition, at the level the programme states them, before any
   reformulation.** The paper defined its families on kernels and gave the operator axioms inline, in a
   paragraph and inside a lemma, because the kernel theory was proved first. The order of proof is not
   the order of presentation: the definition a reader of the series expects comes first, the
   equivalent working form second, and a lemma connects them. Suggested: a line in
   `PUBLICATION-TEMPLATE.md` on a paper in a series (same order of axioms, definition, representation
   lemma, classification as its predecessors).

The author on §§ 3.3, 3.4 and 4 of the same paper, having read it to the end (2026-10-10):

10. **A results subsection says why its result is interesting before it proves it.** "Very technical
    and I am not completely sure why the results are interesting": the two subsections stated correct,
    formalized theorems, with the tools before the theorem, and the author of the programme could not
    say what a reader gains. Two blind register reviews and a scope audit had passed them: no pass asks
    "so what". Each subsection opens with the question in the reader's terms, what turns on the answer,
    and the main result by number; the main theorem comes before the lemmas that are its tools; one
    example the reader knows carries the result (here the Matérn kernel). Suggested: a question in the
    drafting gate per results section ("what does the venue's reader do differently, or understand, for
    knowing this"), answered in one sentence in the records before the section is written, and a
    reviewer flag on a subsection whose first numbered statement is a tool.
11. **The last section is a conclusion.** The paper ended on "Open problems", as the blueprint's last
    chapter does. A paper ends by saying what it showed and what that means; open problems are a
    subsection of it. Suggested: `PUBLICATION-TEMPLATE.md` names the section and what it holds, and
    `linkage paper` gives an advisory when the last numbered section before the back matter is not a
    conclusion or discussion.

The author on the abstract, § 1 and § 1.1 of the same paper, after its rewrite (2026-10-12):

12. **Where a paper passes from its field's vocabulary to another's, it says so in a sentence for
    the field's reader.** "From 'So the kernels from scale zero are the dilations of one law.' and
    forward the language change from scale space theory to probability theory. That is of course
    necessary as the rest is based on results from there. But a sentence saying that would be helpful
    for the scale space audience, so that they understand why everything that follows is stated in
    terms of laws etc." The introduction had glossed each borrowed term at first use (rule 3) and
    never said that the vocabulary changes, nor why. One or two sentences at the point of change: what
    the object is in the other field, that the results the paper builds on are stated there, and the
    dictionary in a clause (here kernel: law; transfer function: characteristic function; which words
    stay). The same comment found a second letter for a frequency used before it was introduced: a
    notation that differs between the two settings is said where the second form first matters.
    Suggested: a line in `WRITING.md` § 0 beside "Teach", and a reviewer flag on the first paragraph
    in which three or more terms of another field's vocabulary appear with no sentence announcing
    the change.
13. **A statement that rests on a published theorem is presented as resting on it, never as a
    hypothesis or a condition.** "'which the cone paper leaves as a hypothesis and this paper does
    too.', what does that mean? Is it a conjuncture? Or does we prove it in terms of some cited
    theorem?" and, of the trust-base sentences on the same clause, "It gives the impression that we
    have just invented an hypothesis out of thin air. When we in fact have cited a published result."
    The clause was an implication in the blueprint because its Lean takes the premise as given, and
    the paper had carried the blueprint's accounting ("conditional", "assumes", "keeps it as a
    hypothesis") into the statement's title, its lead, the paragraph after it and § 1.1. The logical
    form of a formalized statement may stay an implication; the prose says where the premise is in
    print, once, and the trust-base subsection says that the formal statement takes it as given.
    No citation goes inside the clause itself where the node is `\leanok` (it would be an assertion
    no declaration states). Suggested: a `WRITING.md` § 3 line under "Borrowed facts are stated, not
    folded in", and a reviewer flag on "hypothesis", "conditional", "assumes" or "leaves open" within
    a sentence of a citation.
14. **The trust-base subsection says what is, and carries no sentence whose content is what was not
    done when another section owns that.** "'No human, the author included, has reviewed the formal
    statements (see the statement on the use of AI at the end of the paper).', Remove, we focus on
    what is not what isn't, and this is discussed in the AI statement." Rule 5 for the trust base
    itself: who compared the formal statements with the printed ones is said positively (AI agents,
    in a review the subsection describes), and who did not is the AI statement's. A boundary a reader
    needs in order to know what is checked stays, in the positive where one exists ("proved in print",
    "computed by scripts", "the formal statement takes the family as given"); the lists of what is
    machine-checked and what is not are such boundaries. Suggested: a sentence in `WRITING.md` § 4
    ("The trust base is owned by one subsection") and in § 6 rule 3, which already keeps the trust
    boundary out of the AI statement and does not yet keep the AI statement's content out of the
    trust base.

---

## process: the swallowed-prose gate is in the scaffold, but `linkage init` never copies it
## `linkage check` pairs a proof with the statement above it before reading its `% proof of` marker

Appendix C of the affine paper printed a broken sentence ("…where they name them.of the Fourier
transform…"). A `% CHANGED` marker in the middle of a line had made the rest of that line a comment,
and passes 1–3 and two blind reviews missed it. PROCESS.md § 5 and the `lean.md` session rule both
say "the scaffolded `scripts/check-swallowed-prose.py`" gates this. The affine repository has no
such script. The scaffold does hold it (`scaffold/scripts/check-swallowed-prose.py`, added in
f79c6fa, Q-0238). But `linkage/scaffold.py` lists it in neither `FRAMEWORK_OWNED` nor `SEEDED`, so
neither `linkage init` nor `linkage init --sync` ever writes it into an article. Its sibling
`scaffold/scripts/check-control-chars.py` is in the same position: articles have it only as hand
copies. The test (`tests/test_check_swallowed_prose.py`) copies the script into its fixture with
`shutil.copy`, which is why nothing caught the missing entry. And nothing runs it: no workflow in
`.github/workflows/` calls either script, and `linkage check` does not include it. So the gate
works only in spatial-hemigroup-scale-space, the repository it was ported from, which has its own
copy. **Suggested shape:** (1) add both scripts to `FRAMEWORK_OWNED`. Then `--sync` delivers them,
`linkage check` reports an edited copy, and a test can scaffold an article and check that both are
there. (2) Run the gate without anyone having to remember it. The script compares against a base
revision, so the natural place is a pull request: one of the reusable workflows articles already call
(`manifest.yml` or `lean.yml`) runs `python scripts/check-swallowed-prose.py <the PR's base sha>` and fails on a hit. Or
`linkage check` runs it against the default branch's merge base, and reports it as advisory when
that base cannot be reached.

**Wanted by** spatial-hemigroup-affine (Paper VII), writing-rules pass, 2026-10-14
(`records/affine/PASS-writing-rules-affine.md`, PR #138).

Writing rule 10 puts the main theorem first, so § 3.4 of the affine paper states
`thm:affine-rigidity` and `thm:rank-deficient-step` before the three lemmas that prove them. The
two theorem proofs follow the lemmas, each under a `% proof of <label>` marker. Where nothing
separated the last shared lemma from the first of those proofs, `linkage check` compared the
theorem's proof with the lemma's proof of record. The error went away only when a printed sentence
came between them ("With the three lemmas the two theorems are proved, the single step first.",
`paper/04-classical.tex:536`). The cause is in the code: `paper_markers` (`linkage/artifacts.py`)
first tries `PROOF_AHEAD` (`linkage/parse_latex.py:221`), and that pattern skips whitespace and
*any* comment line before `\begin{proof}`, including a `% proof of` line that names a different
label. It looks at the marker (`floating_proofs`) only when it finds no adjacent proof. So the
proof is filed twice: under the theorem, through its marker, and under the lemma, as the lemma's
adjacent proof. The lemma's report is then wrong (it shows drift against the wrong proof), and
`--pin-shared` would pin the lemma to that wrong text. LINKAGE.md rule 4 calls the marker "explicit"
and says a moved proof is "matched by label", but nothing in it says what happens when the marker
and adjacency disagree. **Suggested shape:** an explicit marker takes precedence over adjacency. If
the nearest non-blank line above an adjacent `\begin{proof}` is a `% proof of <label>` marker
naming a label that is not among this statement's labels, that proof is not adjacent to this
statement. The statement then falls through to the lookup by label, to `% proof omitted`, or to the
"neither adjacent nor matched" finding, exactly as if the proof were elsewhere. A
`[Proof of …\ref{x}]` heading naming another label could be given the same precedence. Add a
sentence to rule 4 ("a `% proof of` marker overrides position") and a test with the main-theorem-
first layout.

---

## `zenodo publish`: the file-order check refuses a good deposit

**Wanted by** spatial-hemigroup-affine (Paper VII), 2026-11-04, at the release of `v0.1`.

`publish` refused the deposit with `the first file listed is
spatial-hemigroup-scale-space-affine-v0.1.zip, not the paper's PDF`, and the author published with
`--allow-file-order`. Nothing was wrong with the record. The check reads the records API, and the
API's order is not the one a reader sees:

- **The API.** On all six released records of the programme (`causal-kernels` `v1.1.0`, the line
  paper's `v0.1`, `cone-v0.1`, `selection-v0.1`, `iso-v0.1`, the affine paper's `v0.1`), the public
  `/api/records/<id>/files` lists the zip first, with `order` empty and `default_preview` the PDF
  (read 2026-11-04).
- **The page.** The public pages of `iso-v0.1` (zenodo.org/records/23357468) and the affine paper's
  `v0.1` (zenodo.org/records/23963515) preview the PDF and list the PDFs before the zip (read
  2026-11-04). The other four pages were not read.
- **The origin of the check.** Q-0486 started from "the published record lists the zip first" in
  `iso-v0.1`. That holds of the API and not of the page as read now. What the page showed on the day
  `iso-v0.1` was published is not known.
- **The write.** `upload`'s write of `files.order` has now run against the real Zenodo once. The
  same `PUT` carries the default preview, which held; the order did not: `publish` read the zip
  first, and the published `files.order` is empty. The cause is not established. The written
  procedure has only `status` between `upload` and `publish`; `metadata` and `preview` each write
  the draft back without `order`, which may also clear it.

Both pages' order is also alphabetical (`.pdf`, `.supplement.pdf`, `.zip`), so the page may simply
sort by name. All six deposits have the same stem, so they cannot tell.

**Why it matters.** The check guards an irreversible step, and on this evidence it refuses every
deposit. An override taken every time is no check: a real fault would go through with it. The
refusal also sends the author back to `upload` or the draft page for nothing.

**Wanted.**

1. One sandbox deposit whose zip sorts before its PDF by name, to see what decides the page's order.
2. `publish` refuses on what is known to reach the reader: a `default_preview` that is not the
   paper's PDF, which it prints today and does not check. The API's order stays in `status`, labelled
   as the API's.
3. `upload` stops writing `files.order`, unless step 1 shows that it reaches the page; in that case
   `metadata` and `preview` keep it.
4. The docstrings of `file_order_fault` and `set_default_preview` in `linkage/zenodo.py` still state
   the old reading ("listed the zip first", "The record's page lists the files in that order"), and
   so does the refusal's advice. They change with the check, along with `tests/test_release.py`.

`docs/RELEASE.md` § "The commands" now says what is above; the check itself is unchanged.

---

## process: a printed proof may compress a checked step, with the checked route kept on record

**Wanted by** the pyramids theory paper (Paper VI), its length take, question (b), 2026-11-16.

`WRITING.md` § 4 ("proofs of record follow the machine-checked route") makes the paper print the
Lean route step for step. A wording pass over seven of the paper's longest proofs, with route and
steps unchanged, cut 981 lines to 919 (6%; words 8%). Of what remains, about 110 lines are steps the
formalization needs and a printed proof would not take, and 50-60 more re-derive facts that sit
inside other proofs but not in their statements. Evidence, by kind:

- *Transport between encodings.* `prop:grid-pyramids-infinitely-divisible` reads the line in
  $\mathbb{R}^1$ through $x \mapsto xe_1$ and a symmetric lift of folded measures in every clause
  (25-30 lines), and rebuilds on the line a family that `prop:ladder-knot-kernel`(2) already gives in
  $\mathbb{R}^d$ (about 20). A printed proof ("apply Proposition X at $d = 1$") would be 70-80 lines
  against 149.
- *Library facts re-derived with their hypotheses.* `prop:sampled-laplace-exact`: Poisson summation
  with explicit decay bounds, uniqueness of Fourier coefficients, linear independence of geometric
  sequences by induction, monotonicity of $\sinh u/u$ (about 30 lines). `prop:creation-plane`:
  Plancherel through tempered distributions, Faà di Bruno's bound for a Schwartz function (about 20).
- *Measure bookkeeping.* Equality of Lévy measures set by set, null-set identification of a polar
  profile (`prop:ladder-knot-kernel`, about 25).
- *Re-derivation of what another proof contains.* `prop:exact-masks` re-proves the symmetric data of
  an infinitely divisible law, Khintchine's null-array step and the knot data of
  `prop:ladder-knot-kernel`(1) (about 30), because those statements do not say what is reused.

**Suggested shape**, in two parts. (1) *Factor first*: a step that re-derives what another node's
proof contains is a defect of that node's statement, fixed by stating it there and citing it; an
advisory could flag a proof that repeats a display of another node's proof. (2) *A print form for
named devices*: the blueprint keeps the checked route as the proof of record and may mark a
contiguous step as a checked device with a print form, say `\checkedstep{<checked>}{<print>}`,
whose print text is a citation of a library theorem or a transport sentence. The blueprint renders
the checked text, the paper the print text, and `linkage check` compares the paper with the print
rendering and requires the node to be `\leanok`. The devices are a closed list in § 4 (encoding
transports, library facts with their hypothesis checks, measurability and null-set bookkeeping); a
step that carries an idea of the argument is never one. The trust-base subsection says once that
printed proofs compress these devices. Estimated saving on the seven proofs: 15-20% beyond
wording. Records: the pyramids repository, `notes/HANDOFF.md` and `CHANGELOG.md` of 2026-11-16.

---

## `release export`: the notes tree takes untracked files

**Wanted by** the pyramids computation paper (Paper VI), release `computation-v0.1`, 2026-11-28.

`copy_notes_tree` (`linkage/release.py`) copies every non-PDF file under the module's reviews
directory from the disk, whether git tracks it or not. The draft export, run from a session
worktree, took two untracked pastes of a review's raw output and two source archives of a review
build (`review-build-r3-source*.zip`) into `notes/reviews/`. They were removed by hand. The release
export, from the main checkout, happened to have none, but only because that checkout held no such
files. A public export should never depend on that.

- **Suggested shape.** Take the files `git ls-files <reviews>` lists (less PDFs, as now). Or warn on
  each untracked file and leave it out, so that the dry run names them.

Records: the pyramids repository, `records/pyramids/RELEASE-prep-computation-v0.1.md`, "The draft
export".

---

## process: the AI figures' method written down, so that a rerun is the same method

**Wanted by** the pyramids computation paper (Paper VI), release `computation-v0.1`, 2026-11-29.

The statement on the use of AI prints figures that are re-derived at every release. No script was
saved at the first derivation, and `PROCESS.md` "By the numbers" described the method only loosely.
At the release preparation the archivist rebuilt the method from that description and got 14.5 to
90.4 to 1. Rerun at the earlier cut, its typed words came to 1,866 against the record's 2,501, and
its ceiling counted a hub session of another paper in place of the coordinating session. At the
freeze a second rebuild reproduced the earlier cut to the word, and the figures became 12.9 to
75.6. A provisional figure drifted by 15 on the high end before anything was printed.

- **The rule.** A derivation of the figures states its method in the process account precisely
  enough to rerun: which sessions are in the core and the ceiling (by rule, with the exceptions
  named), which typed turns are excluded (the notices, the briefs, the pasted blocks, by how they
  open), and what active time is. The next derivation first reruns the method at the previous cut
  and checks it reproduces the record, before computing the new cut.
- **Where it belongs.** `PROCESS.md` (article-kit) at pass 5 and at the release's freeze, and the
  archivist's agent definition.

Records: the pyramids repository, `records/pyramids/PROCESS.md` "By the numbers" (the method as
now written), `records/pyramids/RELEASE-prep-computation-v0.1.md`, item 4.

---

## `linkage boundary`: the axiom guard does not have to print every tagged declaration

**Wanted by** Paper II (`hemigroup-causal-scale-space-classification`), external review round 2, 2026-12-07.

An external referee asked how the trust base of § 1.4 squares with a theorem restated from the
companion paper. The check found that the guard file (`CIAxiomGuard.lean`) printed 233 of the 323
names in the blueprint's `\lean` tags. One unprinted name, the companion's `main_characterization`,
rested on the companion's cited fact A18, so § 1.4's sentence that Lean names only the facts of
Table 1 was false, and the appendix's sentence that the guard prints every tagged declaration was
false too. Nothing in CI could see it, since the guard checks only what it prints. The article
proved the missing direction on Lean's core (PR 86) and added `scripts/axiom-guard-tags.py`, which
writes the tagged names into a generated block of the guard and fails `--check` when one is missing.

- **Suggested shape.** `linkage boundary` (or `linkage check --fresh-axioms`) reads every `\lean{}`
  name of the blueprint and fails when one is not printed by the guard, or prints an axiom outside
  the trust boundary, Paper I's and the trunk's names included. The article's script is a working
  model; the pyramids paper's declarations table (`scripts/paper_b_declarations_table.py`) reads
  the same tags.

Records: Paper II, `records/reviews/check-A-r2-structure.md` (finding iv) and PR 86.

---

*No other open requests.*

---

---

## `release export --build`: a build off the laptop when the reruns run out

**Wanted by** hemigroup-causal-scale-space-classification (Paper II), release `v0.1`, 2026-12-08.

On the Windows laptop the export's Lean build failed five times running on the same seven Mathlib
`.olean.private` files, "failed to read file", with the files intact in the shared store and every
other application closed. The four reruns of `BUILD_READ_RERUNS` did not get past it. The same export,
copied to the VM as a tarball and built there by a hand-written script (link the store, `lake build`,
then the guard into `axioms.txt`), passed on its first run in about six minutes. The guard's output was
then compared with the paper's printed block by `release.paper_axiom_lines` / `axiom_mismatches`, again
by hand. `RELEASE.md` item 5 already lets the author choose the VM; what is missing is the command.

- **Suggested shape.** `linkage release export … --build-on vm`: tar the export, copy it over
  `vm.sh`/IAP, link the store there, build, run the guard, copy `axioms.txt` back and run the same
  comparison `--build` runs locally. Or, smaller: `linkage release guard-check --export <dir>`, which
  runs that comparison and the trust-boundary check on an `axioms.txt` produced anywhere, so the
  hand-rolled half disappears.

Records: Paper II's `CHANGELOG.md` `v0.1` entry; the build script was a session's scratch file.

---

## `release export --dry-run`: the source checkout's `INDEX.md` shows as modified

**Wanted by** hemigroup-causal-scale-space-classification (Paper II), release `v0.1`, 2026-12-08.

The dry run regenerates `<lean>/INDEX.md` in the development checkout. On Windows with
`core.autocrlf=true` the file is stored LF and checked out CRLF; the regenerated file is written LF,
so `git status` reports it modified with no change in content, after every dry run. It had to be
restored by hand three times in one release, and a session that commits with `-a` would commit noise.

- **Suggested shape.** Leave the file alone when the regenerated text equals the old one up to line
  endings; or write it with the line endings the file already has.
