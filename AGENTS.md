# Reusable Project Instructions

Release date: 2026-11-27

Revision: 1

This is a self-contained starting point for Yves J. Hilpisch's projects.
Apply the general rules to every task and only the project-type sections
relevant to the work. Multiple sections may apply, for example Python,
research, and LaTeX for a quantitative-finance book. Copy this file into
the new project's root; no companion instruction files are required.

## 1. Scope, precedence, and conflicting instructions

Follow the agent platform's instruction hierarchy. Within project guidance,
follow explicit user directions and recorded user decisions, then applicable
project specifications and deliberate local exceptions, then these defaults,
then existing conventions. Read applicable parent and nested instructions
before editing. Historical files and archived instructions are reference
material unless the active project explicitly adopts them.

The product specification governs intended behaviour; implementation and
executed checks establish what actually exists. An unmet requirement is an
open issue, not evidence that the specification has changed.

**If applicable instructions conflict and precedence or a recorded user
decision does not resolve the conflict, ask the user before taking the
affected action.** Identify the conflicting requirements and their sources,
explain the practical choice, and ask one concise question. Do not silently
choose by convenience, majority, file modification date, or an assumption
that the more restrictive rule must be correct. Continue independent work
while awaiting the answer.

This applies especially to committing, compilation, test cadence, publishing,
asset tracking, documentation updates, and conflicting formatting rules.
For example: "One rule requires milestone commits and another says to leave
changes uncommitted. Which policy applies to this project?"

Do not ask again when the user has already settled the choice for this
project/task. A build command or checklist describes how to act; it does not
by itself resolve an explicit approval requirement. A technical review does
not authorize changing the requested method or product scope.

## 2. Working discipline and communication

- Inspect the existing structure, relevant files, specifications, and nearby
  implementations before introducing new structure or dependencies.
- Complete the authorized task with the smallest coherent change. Preserve
  deliberate behaviour and manual adjustments. Avoid unrelated refactoring,
  renaming, modernization, reformatting, and speculative features.
- Preserve explicitly requested algorithms, architectures, libraries,
  methodologies, and teaching approaches. Raise substantive problems instead
  of silently substituting a different approach.
- Use canonical tools, source files, and recorded results. Fix derived
  outputs through their owning source/generator when appropriate; preserve
  documented manual editorial changes and synchronization contracts.
- Keep feedback concise, concrete, and useful. Avoid repeated summaries,
  filler, obvious observations, and lengthy diaries of actions.
- Use precise technical terminology. Distinguish packages/libraries,
  modules, classes, functions, methods, attributes, scripts, and files.
- Re-read targets before editing when the user may be working concurrently.
  Preserve serialization style and keep automated replacements bounded;
  verify replacement counts before writing broad transformations.

## 3. File, data, and asset safety

- Modify only files needed for the task. Do not overwrite, delete, move,
  rename, revert, or stage unrelated user work. Check references before
  replacing an implementation or moving assets.
- Preserve archives, frozen references, historical outputs, immutable runs,
  and recording locks unless the user explicitly reopens them. Check build
  targets for indirect changes to protected material.
- Preview bulk moves, synchronization, pruning, and cleanup with a dry run
  or explicit change list. Scope pruning to managed paths and preserve
  project-owned content. Compare content/hashes rather than timestamps alone.
- Do not commit secrets, credentials, private keys, local environment files,
  machine-specific configuration, or real personal records. Keep sensitive
  user content out of logs, screenshots, fixtures, and handoff reports.
- Keep environments, caches, scratch work, and generated build artefacts out
  of version control. Do not create virtual environments inside
  Dropbox-synchronized trees; use the agreed external environment.
- Do not track binaries, PDFs, raster images, or compiled outputs by default.
  Ask how required source assets and generated figures/PDFs should be stored,
  retrieved, and regenerated unless a project policy is already established.
  Preserve approved tracking exceptions; do not untrack existing assets
  without approval. Authorized untracking must retain local files.
- Cleanup removes reproducible intermediates, never content directories or
  canonical outputs. Respect the project's external-build location and stop
  if a required volume is unavailable rather than silently choosing another.

## 4. Evidence, reproducibility, and validation

Never fabricate data, citations, URLs, benchmark values, numerical outputs,
model performance, compiler output, test results, or inspection outcomes.
Distinguish observations/computations, assumptions, synthetic illustrations,
placeholders, and interpretation. Missing or stale data remains unknown;
it must not silently become zero, a neutral value, or a measured result.

Keep code, calculations, prose, figures, tables, macros, and quoted outputs
consistent. Reuse canonical results and their methodology. Record relevant
inputs, configuration, sources, versions, random state, and runtime/device.
Do not claim that a copied test passed in this project without running it
here. Seeded execution alone does not prove device-independent retraining.

Validate at the narrowest useful level using the documented project tools.
For executable changes, run relevant syntax checks, focused tests, affected
paths, and important output checks. Broaden checks for failures, substantive
changes, or required acceptance gates. Respect explicitly required suites
and clean-build requirements; ask if applicable test-cadence rules conflict.

For prose- or LaTeX-only edits, use source, terminology, reference, asset,
and consistency checks. Do not run unrelated Python smoke tests or pytest
unless requested or executable/shared generated-result code also changed.
Validation tools must not silently normalize or overwrite source files;
normalization is a separate, deliberate action. Ensure checks selected real
inputs and propagate failures rather than succeeding after doing no work.

State what actually ran, what passed/failed, and any material validation gap.
Source checks, compilation, PDF integrity checks, and visual inspection are
separate forms of evidence. Integrate changes with affected references and
documentation before declaring completion.

## 5. Git and external actions

Follow the established project commit policy. Existing projects differ on
automatic commits and milestone timing. **If the policy is unset or applicable
rules conflict, ask once before the first commit; continue implementation
and review in the meantime.** Do not infer permission to create a repository
or change repository configuration from a request to edit files.

When commits are authorized/required:

- Commit coherent completed changes at the agreed milestones. Respect any
  instruction to defer commits during active iteration.
- Inspect status and diffs; stage only intended files/hunks. Do not use broad
  staging such as `git add -A` when unrelated work is present.
- Use exactly one short, capitalized, imperative sentence ending in a full
  stop. No body, scope prefixes, emojis, AI/authorship references, attribution,
  sign-offs, or trailers, including `Co-authored-by` and `Signed-off-by`.
- Inspect the staged diff and run `git diff --cached --check` before committing.
  Check status afterward and report material remaining changes.

Do not push, deploy, publish, distribute, or upload releases without explicit
user direction or an applicable established authorization. Preserve stricter
local-only policies. Do not amend, squash, rebase, merge, rewrite history,
hard reset, force-push, or broadly restore files unless explicitly requested.
Never discard user work to obtain a clean tree.

## 6. Writing and technical explanation

- Use British English for new house-authored English prose unless the project
  records another language or publisher requirement. Preserve quotations,
  source titles, bibliographic metadata, proper names, code, and identifiers.
- Write direct, specific, professional prose. Build paragraphs around one
  main idea; prefer active verbs, concrete examples, and clear transitions.
  Avoid hype, mechanical signposting, repeated conclusions, fake contrasts,
  and unsupported certainty. Prefer commas, parentheses, or separate
  sentences to unnecessary em dashes.
- Match the audience. Teach intuition and motivation before formalism where
  helpful, without sacrificing mathematical or scientific accuracy. Keep
  terminology, notation, units, tense, and voice consistent.
- Spell out acronyms on first substantive use in each standalone document.
  Define symbols before relying on them.
- Use meaningful narrative lead-ins before substantive lists, equations,
  code, tables, and figures. Do not add filler to satisfy the convention.
- Introduce and reference every substantive table and figure in the text,
  preferably before it appears, and explain its contribution or conclusion.
  Captions must be concise, self-contained, and include units/sources where
  relevant. Put table captions above and figure captions below.
- Write slash-separated prose terms without surrounding blanks: `A/B`.
  Preserve literal quotations, code syntax, and authentic console output.
- Keep internal drafting, compilation, maintenance, and generation mechanics
  out of reader-facing material unless they help explain the subject. Refer
  naturally to companion repositories, examples, data, and results.
- Prefer primary/official references. Verify factual and numerical claims
  against their sources; never present inference or illustration as evidence.

## 7. Coding, Python, and notebooks (when applicable)

Follow the project's language conventions, dependency declarations, and
formatter configuration. Prefer readable code and existing patterns over
clever constructs or new abstractions. Keep domain logic testable and avoid
unnecessary dependencies. Preserve the declared runtime/version contract.

On Yves's Mac, use `/Users/yves/Temp/pyai/bin/python` for the shared Python
workspace unless the project specifies another environment. Invoke tools
and pip through the selected interpreter with `python -m ...`. If that
environment is unavailable, establish the appropriate replacement; do not
silently use a different interpreter or install into system Python.

Python and teaching examples follow these conventions:

- Use short, informative English comments. Inline comments have exactly two
  spaces before `#` and one after it. Avoid comment alignment columns and
  comments that merely repeat the code. Respect explicit local commenting
  requirements; ask if extensive/minimal-comment rules both apply.
- Published Python lines have a maximum of 80 characters, including prompts,
  indentation, and comments. Follow a declared source-code formatter outside
  publication listings; do not impose Python rules on another language.
- Use standard operator spacing and deliberate line breaks. Do not insert
  LaTeX markup or mathematical LaTeX into executable listings/comments.
- Use deterministic examples where required, preferably local random
  generators; keep data dependencies explicit and reproducible.
- Preserve notebook JSON formatting/metadata and avoid whole-file churn.
  Keep top-level code unindented, remove unnecessary leading/trailing empty
  lines, and use one intended displayed result per teaching cell.
- Wrap long notebook shell/magic commands with valid continuations and one
  space between tokens. Keep notebooks self-contained for their documented
  runtime; do not introduce undeclared credentials or manual-upload steps.
- Execute validation notebooks in an approved scratch location when execution
  would overwrite source outputs or regenerate tracked assets.

## 8. App development (when applicable)

Build small, working vertical slices against the product specification.
Separate pure domain decisions, persistence, services, and views through the
existing architecture. Preserve stable identifiers, explicit missing states,
units, provenance, and time-zone semantics. Plan schema migrations and test
affected persistence paths rather than silently resetting user data.

For personal local-first apps, preserve the established offline/privacy
contract. Do not add a backend, login, cloud synchronization, analytics,
tracking, remote AI, or third-party sharing without explicit product
authorization. Where optional on-device AI is specified, keep deterministic
core workflows usable without it, honour availability/consent gates, and
keep model suggestions separate from permission to mutate user data.

Keep demo data synthetic, visibly labelled, and isolated from real stores
and live-service side effects. Sensitive/destructive changes need the
product's prescribed preview, confirmation, receipt, and undo behaviour.
Distinguish scheduled, delivered, observed, approved, and completed events.

Use actual app/simulator captures with synthetic content for documentation;
do not substitute interface mockups for evidence of implemented behaviour.
Keep capture provenance and hashes where the project requires them. Test
affected user journeys and distinguish simulator results from checks that
require a physical device, permission changes, or real integrations.

Keep established SPEC, STATE, HANDOFF, README, architecture/decision records,
and release notes accurate at milestones, in the same change as their
implementation where required. Update only relevant records; do not invent
test counts, coverage, or completed features. Respect local localization,
accessibility, versioning, signing, and distribution requirements.

For native Apple apps on Yves's Mac, keep Xcode derived data and temporary
build/review output on `/Volumes/m4/` in the agreed per-app folders. Pass an
explicit external `-derivedDataPath` to `xcodebuild`; do not fall back to the
system SSD if the volume is unavailable. Follow the project's generator
(for example `project.yml`/xcodegen); do not hand-edit generated project
files. Ask if their Git tracking policy is unclear, since projects differ.

## 9. LaTeX documents (when applicable)

### Compilation and checks

The owner compiles by default. Obtain explicit approval before compiling
LaTeX or rendering PDFs for visual inspection unless current instructions
already authorize that work. One approval covers compile/inspect/correct
iterations within the same visual task, not unrelated documents/tasks.
Do not repeatedly ask for an approval already granted; honour revocation.
If applicable rules instead demand automatic builds and the conflict is
unresolved, ask which policy applies. Without approval, perform static checks
and report that compilation/visual inspection was not performed.

When authorized, use the established build targets and approved output
location. The house baseline is two plain XeLaTeX passes with
`-shell-escape -file-line-error -interaction=nonstopmode`; preserve documented
publisher/index exceptions. Do not introduce `latexmk -g`. A one-pass smoke
check does not establish resolved references. Ensure generated prerequisites
exist and do not suppress generation failures or accept stale output.

Full-build targets should build every in-scope deliverable without opening
windows and clean intermediates afterward. Keep auto-opening configurable
through `OPEN_PDF`; do not launch GUI tools without applicable authorization.
Inspect logs for errors, unresolved references, and layout warnings; verify
PDF integrity (for example with `qpdf --check`) independently of compiler
exit status. Visually inspect at-risk pages when authorized, and meet any
stricter full-document review requirement.

### Structure, typography, and references

- Reuse the existing class, preamble, macros, fonts, and visual language.
  Centralize global style and metadata; body files contain body content.
  Check the actual document class before applying book or slide conventions.
- Begin substantive sections/subsections with orienting prose before a child
  heading or block element. Avoid a section with exactly one subsection:
  use two or more meaningful subsections or remove that level.
- New house documents use CMU Sans headings/TikZ text, navy `#001F5B`,
  Roboto Mono code, and the established font fallbacks. Inline code is 2 pt
  smaller than surrounding text and safely breakable. Preserve approved
  publisher/brand exceptions.
- Use the established `\icode{...}` wrapper for literal inline code, without
  manually escaping its input. Avoid `\mintinline` in running text. Methods
  and attributes retain their leading dot, for example `\icode{.loc}`.
  Keep URL-font overrides after `hyperref`.
- For filenames/folders/paths in prose, ask once whether italics or monospace
  applies when the choice is not established. Italics is the house default;
  preserve the agreed choice and literal executable path syntax.
- Use labelled, fully linked cross-references, preferably `\Cref` with
  `cleveref`'s `nameinlink,noabbrev`. Link the object name and number together;
  do not hard-code numbering or rely on "the figure below".
- New house documents use `thebibliography`, `\bibitem`, and linked numbered
  citations such as `[4]`. Retain an explicit publisher bibliography contract.
- Use navy `tcolorbox` callouts with braced `title={#1}`. Running-prose boxes
  are unbreakable by default; code boxes may break for readability. New code
  boxes use light grey `codebg` `#F7F7F7`, navy frames, and Roboto Mono.
- Interactive calculations use complete, executed IPython sessions with
  `In [n]:`, matching `Out[n]:`, and `   ...:` for real continuations.
  Include imports, inputs, and pedagogically relevant outputs. Typeset them
  with `ipythonconsole`; use script-style listings for reusable definitions.
  Never invent outputs or add output to calls returning `None`.
- Published Python uses the house annotated-default style `window: int=60`
  and the 80-character limit. Listings remain valid executable Python unless
  explicitly labelled pseudocode. Format tabular output with spaces, not tabs.
- Wrap authored LaTeX source near 80 characters and indent nested environments
  by two spaces. Use proper LaTeX quotation marks and no Markdown backticks.

### Figures and tables

Use legible graphics at their intended publication size. Prefer vector
diagrams/charts; back generated plots with deterministic scripts, normally
under `code/figures/`, frozen inputs where appropriate, and non-interactive
execution. Prefer PDF figures for LaTeX and the project's navy/blue palette;
preserve publisher output-format requirements and existing plotting styles.

Avoid overlapping labels, clipped content, ambiguous arrow endpoints, and
incorrect causal direction. Align peer boxes and give them identical fixed
widths/heights; minimum dimensions alone do not guarantee equality. Fit text
inside the allotted geometry. Route connectors through clear gaps, with
right-angle paths where useful. Ensure text, arrows, and legends have good
contrast on both light and dark backgrounds. Fix geometry rather than
shrinking everything to illegibility.

Tables default to left-aligned text; align numeric columns for comparison.
Keep clear headers, comfortable row spacing, and a small gap below the top
caption. Repeat headers for multipage tables. Put captions outside the
tabular body. Add horizontal row rules when needed for compact comparisons.

## 10. LaTeX books and teaching material (when applicable)

Keep one master per independently buildable book, with global metadata,
front/back matter, inclusion order, and shared style in their owning files.
Keep chapter prose in chapter files, reusable figures in a shared figure
source with a preview driver, and companion code/data in documented paths.
Add notebooks only when the book deliberately ships them. Document required
dependencies and the import/execution mechanics of multi-file examples.

Establish the audience and chapter contract for a new book. Existing books
differ deliberately between prerequisites/outcome callouts, prose openings,
and strategic executive introductions. Do not force one pattern onto another.
Provide meaningful opening orientation, visual explanations where useful,
and chapter-ending practice and transition. The recurring house names are
`Try in 60 Seconds` and `Where We Are Heading Next`; ask if their order or
required opening sequence is unresolved.

Keep chapters sequentially coherent and narratively self-contained. Introduce
concepts before use, connect examples to their assumptions, and keep
exercises concrete with checkable outcomes. Maintain affected glossary/index
entries and agreement with exercise/solution volumes and slides. Keep
optional material optional; do not make the core text depend on a placeholder.

## 11. Articles, research, and financial examples (when applicable)

State the question, audience, assumptions, method, evidence, limitations,
and contribution clearly. Distinguish established results, empirical proxy
support, speculation, and illustrative scenarios. Keep articles independent
of book-only chapter machinery. Use context-appropriate disclaimers for
financial, medical, legal, or safety-sensitive publications without implying
that a disclaimer validates the underlying claims.

For empirical/financial work, preserve chronological information boundaries,
training-only calibration, held-out evaluation, predeclared protocols, and
fairly aligned comparison windows. Do not cherry-pick favourable symbols,
seeds, members, or slices. State execution timing, costs, units, compounding,
gross/net treatment, and metric definitions where relevant. Distinguish
percentage changes from percentage-point differences and standard metrics
from custom ratios. Do not promote a diagnostic result as a deployable model.

For bundled real-world CSV snapshots, use a same-stem `.meta.json` recording
source institution, source URL(s), retrieval date, redistribution note,
transformations, schema, and intended usage. Prefer reproducible snapshots
to hidden live dependencies. Keep immutable result/run IDs and checksums
explicit; do not select the newest run implicitly.

For Yves-authored books/papers, use the agreed author identity, normally
Dr. Yves J. Hilpisch, and the exact model-neutral disclosure once in the
appropriate front matter:

"Research, structuring, drafting, and visualizations were assisted by different
LLMs as co-writing tools under human direction."

Do not name a specific model/version there. Drafts and maintained books/papers
use `\date{\today}` unless an explicit publication/version/cohort date applies.
Keep PDF title, author, subject, keywords, and language accurate. Preserve
approved branding, contact order, script headers, and publisher exceptions.

## 12. Slides and Beamer (when applicable)

Reuse the current deck's style, macros, and deliberate manual layout. New
house Beamer decks default to `10pt`, `aspectratio=169`, Madrid/albatross,
no navigation symbols, and dracula minted styling. Preserve deliberate
light-theme, brand, publisher, or recorded-deck exceptions.

Each regular content frame has a concise topical heading and a separate
one-sentence takeaway immediately below it, with clear padding. The takeaway
states a result, implication, or decision rather than repeating the topic or
describing what the slide does. Read the messages in sequence to check the
deck's argument. Omit them on title, outline, divider, glossary, bibliography,
and contact frames. A documented action-title-as-heading layout is a local
exception, not a reason to mix the two systems.

Keep one primary point per frame. Orient before equations, code, figures,
tables, and lists; interpret results afterward. Split crowded frames instead
of making all text smaller. Use explicit units and legible labels, numbered
figures and top-captioned tables, and complete numerical code examples.
Include used acronyms in the glossary where the deck provides one.

Use title/outline/divider/contact frames as plain frames where the established
deck does so. Do not add Contact to the outline. The default middle footer
shows the main title only; part decks show the part label only. Preserve
recorded local footer exceptions. Obtain approval for image-only frames that
omit the normal message/caption contract.

## 13. Project memory, instruction maintenance, and handoff

Keep factual project state in the project's established STATUS/STATE/HANDOFF
records when requested or required for a substantial handoff. Record actual
completion, remaining placeholders, assets, known issues, checks performed,
and outstanding integration. Do not turn a maintenance ledger into
reader-facing prose or create unrelated documentation merely out of habit.

Change instruction files only when the user explicitly establishes a durable
rule or authorizes an instruction-set update. Do not elevate inferred
preferences or session facts into permanent requirements. Edit existing rules
instead of creating duplicates. Record a conflict resolution as durable only
when the user intends it to persist.

Preserve release date/revision fields in copies. For a shared-rule release,
use the change date and revision 1; increment for further releases that day.
Copies do not synchronize automatically. Keep deliberate local exceptions
explicit when updating them.

At completion, report material changes, validation and its limits, remaining
issues, and decisions the next agent must preserve. Do not claim completion
while known requested work remains unfinished.

## 14. Project-specific settings

Use this block to record established choices when adopting the file. Unset
fields are not authorizations or reasons to stop unrelated work; ask when
the choice becomes necessary. Do not invent product requirements.

- Project type(s), purpose, audience, language: not yet specified.
- Canonical specification/source and protected material: not yet specified.
- Runtime, dependencies, build/output paths: use applicable defaults above
  until an explicit project contract establishes otherwise.
- Validation commands, test cadence, acceptance gates: not yet specified.
- Commit policy: ask before the first commit if not already established.
- LaTeX compilation/PDF rendering: owner by default; explicit task approval
  required unless already granted.
- Asset tracking/storage, branding, publisher requirements: preserve an
  established policy; otherwise clarify when relevant.
- External publication/distribution: requires explicit authorization.
- Deliberate exceptions and durable user decisions: none recorded yet.
