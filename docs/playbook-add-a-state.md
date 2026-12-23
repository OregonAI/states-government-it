# Playbook: adding one state

How a state is added to this corpus, as the states that are in it were actually added. It is written to replace the
procedure text of issue #13 ("Playbook: how to add a state"), which was written on 2026-11-11 after the pilot and has
not been edited since. Each step can be checked. Each claim about practice cites the PR or issue it comes from; where
practice and #13 differ, the difference is in the table at the end. Three of those differences were ruled by the owner on
2026-12-14 (PR size, approval, the done-check); the table says how.

The rules this repo holds as rules are in `../CLAUDE.md` (Workflow, Hard rules), `../src/CLAUDE.md`,
`../_meta/CLAUDE.md`, `../.claude/rules/documents.md` and `spec.md` (Corpus rules). This file does not restate them; it
says in what order they are applied and what the states taught. A step marked **PROPOSAL** is the author's, not established
practice, and is not a rule until the owner says so. One is left (a 404 is not a withdrawal, section 5); the done-check
that was a proposal here was adopted as the rule on 2026-12-14 (section 9).

**Why a file and not the issue.** `docs/CLAUDE.md` says "Work items are GitHub issues, not files here". A procedure that
38 tickets point at (#14 to #51 each say "following the playbook in #13") is not a work item. A file changes in the same
PR as the gate or rule it describes; an issue body cannot. `docs/CLAUDE.md` has no rule that procedures live in issues,
so this is a file. Issue #13 is untouched and stays the pointer until the owner decides.

## 0. Where the rollout stands

Measured on `main` at `dbd8692` (2026-12-13): 42 seed files in `_meta/sources/`; 2,860 seed entries, which are 2,331
documents, 238 stubs and 291 watch-only entries; 452 `left_out:` items. All 38 state tickets (#14 to #51) are closed;
the open issues are #11, #13 and #69 (drift run; this playbook; the first drift run's failure). #61 names the eight
states with no ticket: Arkansas, Georgia, Mississippi, Tennessee, Alabama, Indiana, Illinois and Connecticut. Adding one
of them, or finishing a thin one, follows the steps below.

## 1. Before any fetch

- [ ] **The state has a ticket** (`Add <State>: seed list and ingest`) holding its leads. The leads come from
  `research/02-source-availability.md` and say "Treat each as a lead to confirm" (#14, #24, #51). A lead is never a
  title, citation or URL to copy.
- [ ] **The owner's merge approves the seed list and its documents together (owner ruling, 2026-12-14).** An agent may
  fetch what its proposed seed list names, through `make_fetcher` (section 2), before the merge. Nothing enters by
  crawling, and a refusal becomes a stub. This is `../CLAUDE.md` Hard rule 2 and `../_meta/CLAUDE.md`.
  - Before the ruling the rule read "The owner approves the seed list before any fetch", and practice did not meet it:
    every state PR carried the seed list and its documents together and said "Merging this PR approves <state>'s seed
    list" (#54, #55, #56; #57, #59, #60, #61 for several states each). The pilot says the owner "waived prior approval
    for the overnight run" (#12). See the table at the end.
- [ ] **A scope ruling from the owner is recorded where it is given, with its date.** The 2026-11-13 decisions on
  sections of non-IT law are in the note of #66 and are acted on in #67, which quotes them (see section 4).
- [ ] **A key the source needs stays out of the repo.** New York's Open Legislation API needs one; the state module adds it
  to the request, strips it from the response and scrubs it from errors, and the build and the reviewer each searched
  the branch history for it and found none (#55). The seed URLs are the keyless form (#55).

## 2. Fetch

- [ ] **Only through the toolkit Fetcher, by `make_fetcher` in `src/ingest.py`.** Its User-Agent is the crawler form
  `Mozilla/5.0 (compatible; OregonAI-CivicCorpus/<version>; +repo)` (toolkit ADR-0019, #52) and it paces requests per
  host (`../src/CLAUDE.md`: "the toolkit's User-Agent and per-host rate limit, as shipped"). `make_fetcher` turns on the
  curl transport for a host that challenges the Python client (toolkit ADR-0018; California's `cdt.ca.gov` and
  `gov.ca.gov`, #52). The ingest primitives (`Fetcher`, `record_snapshot`, `write_document`) are the toolkit's and the
  orchestration is this repo's (toolkit ADR-0016, quoted in `src/ingest.py`).
- [ ] **No browser User-Agent, no challenge solving, no other client, no unofficial mirror.** Colorado's firewall refuses
  a User-Agent that does not begin `Mozilla/5.0`; the crawler form is accepted, which is why no browser string is
  needed (#52). A web search or a summarising tool is for discovery only: California's first pass took stub titles from a
  summarising tool and had to be redone (#52).
- [ ] **Titles, citations, dates and URLs are copied from bytes fetched in this run.** Where a state's own index and its
  file disagree, the document carries what the file prints and the entry says so (Virginia's SEC530 and OTH703, #54;
  New York's truncated library titles, #55).
- [ ] **A refusal, a challenge page, a script shell or a sign-in wall is recorded, not worked around.** What the waves
  met: HTTP 403 on every `michigan.gov` address (#59), on Kansas's ITEC site and Governor's site (#59), on every `nh.gov`
  host (#60); a CAPTCHA served as a page (Minnesota's `mn.gov`, #57); a script shell with no list (South Dakota's BIT
  portal, #60; the Texas Administrative Code portal, #56); sign-in only, HTTP 401 (Alaska's OIT library, #59); a
  Cloudflare challenge (Arizona's DHS library, #59). Each became a stub or a `left_out:` item with the measured reason.
- [ ] **An address no fetched page prints is not requested.** Pennsylvania's 50 file addresses and Kentucky's regulation
  addresses were built from a URL pattern, then confirmed by fetching and matching the file's own title block; each
  entry says so (#57, #59). A state that cannot show an address gets a stub or left-out item that says so (Arizona's two
  search-derived stubs say "not from fetched bytes", #59).
- [ ] **No call to a site's internal endpoint.** Two requests to a ServiceNow internal endpoint were made in the
  recovery pass and a third was stopped by the permission check; nothing from them is in the repo (#52). Minnesota's build
  tried one internal feed address, was denied and did not retry (#57). Wisconsin's statute search was not used because it is an
  internal endpoint (#61). Report such an attempt in the PR; do not repeat it.
- [ ] **`robots.txt` and no-scrape terms are set aside for this corpus** (`spec.md`, Corpus rules 7); fetches still
  identify themselves and are rate-limited. A host that rate-limits (HTTP 429, DIR's library, #56) is read slowly, not
  hammered.
- [ ] **Do not run a drift job or edit a drift file.** No state PR made a drift run (the state PR bodies #12, #52, #54 to #61 each list "No
  drift run was made" under Not verified). The seed entry's `sha256` baseline is written by the toolkit's
  `record_snapshot` at ingest, never by hand, and `tests/test_manifest_baselines.py` requires each baseline to equal the
  detector's hash of the committed raw file (#81, which found one that did not).

## 3. Layout: new files only

A state PR adds these and edits no other file (`../CLAUDE.md` Workflow; layout since #53):

| What | Where |
|---|---|
| Seed entries and the left-out record | `_meta/sources/<state>.yml`; the file name is the `jurisdiction` (#53). Ids start with the state's code, watch pages with `<code>-watch-` (`va-watch-vita-psg-library`, #54) |
| State hooks | `src/states/<state>.py`, found by name, no registry, only the hooks the state needs; never imports `src.ingest` or another state (`tests/test_states.py`, #53) |
| Tests and fixtures | `tests/<state>/`, `tests/fixtures/<state>/`; fixtures cut from real bytes with the page furniture kept (#13 as written; the RCW footer leak) |
| Documents | `<type>/<state>/<id>.md`, written by the ingester, with their snapshots in `_meta/snapshots/` |
| Changelog | `changelog.d/<state>-<slug>.md`, first line `type: <Type>` (the types are listed in `CHANGELOG.md`'s header; an unknown type raises in `src/build_changelog.py`) |
| Research note, if any | `docs/research/<state>-<slug>.md`, unnumbered (`docs/CLAUDE.md`) |

- [ ] **`_meta/domain.yml` is not edited.** The states are the files in `_meta/sources/` (#53). Tickets #14 to #51 still say
  "add `<state>` to `states` in `_meta/domain.yml`"; the Virginia build did not, and said why (#54).
- [ ] **A state with nothing to clean up has no module.** The shared PDF, Word and OCR readers take it (#53). Texas, Virginia
  and New York each needed one for their own sources (#54, #55, #56).
- [ ] **Generated files are rebuilt, never edited:** `_meta/graph.json`, `STATUS.md`, `llms.txt`, `CHANGELOG.md`, all by
  `scripts/regen.sh`, committed last (`../CLAUDE.md`). After a rebase run it again; it is the whole resolution of a
  conflict in any of them. Git can merge a generated file cleanly into stale content (#53: `graph.json` merged to 408
  nodes where 410 were right), which `scripts/gates.sh` catches.
- [ ] **`_meta/eval/baseline.json` is not rebuilt by `regen.sh`.** It is a ratchet, rewritten only by
  `python3 src/eval_questions.py --write-baseline`, on purpose (`../src/CLAUDE.md`; #63).

## 4. Find the instruments

Apply the inclusion test and the tag list in `_meta/domain.yml`. The order of search, from #13 and `_meta/CLAUDE.md`:
the enabling statute for the central IT agency and CIO; the cybersecurity statute; any statute on state-agency AI; the
IT agency's rules; the governor's orders in force; every item of the statewide policy and standards library; then the
index pages as `watch_only` entries.

- [ ] **Every official index row ends as a document, a stub with a true reason, or a `left_out:` item.** The seed check
  requires a non-empty `left_out:` and refuses a URL that is both seeded and left out (`src/check_seed_list.py`). The
  reviewers counted rows: Virginia's library "67 links = 25 documents + 1 stub + 41 left out" at review (#54, reconciled
  at the end as 23 + 1 + 43); Texas's 1,367 library rows by type (#56); New York's 64 rows as 57 documents, 1 stub, 6 left out (#55).
- [ ] **A listing that was not read as a list says so.** Minnesota's policy library pages answered with a CAPTCHA, so its 26 PDFs
  were found by search and confirmed in their own bytes; the left-out record and the PR body say the set may be incomplete (#57).
- [ ] **In force only.** Read the status column and the instrument's own text. What the waves removed or refused: New York's
  State Technology Law article 5, marked repealed by the API (#55); Texas's `1 TAC 202`, moved to chapter 477 effective
  2026-08-01 (#56); four Oklahoma sections that the Legislature prints only as amended by an act effective 2027-01-01 (#65);
  Idaho's three policies resting on a lapsed executive order (#66, #67). The governor's list is read with every filter
  open (#13 as written; Florida's default view shows 2026 only, `changelog.d/florida-first-pass.md`).
- [ ] **Text of record comes from the state.** A state-run host, or a file the agency itself publishes elsewhere (Colorado
  OIT and West Virginia use Google Drive, #52, #61). Where the host itself calls its copy unofficial (Vermont's
  Legislature pages, Massachusetts's General Laws), the document says so (#61, #57).
- [ ] **Identity checks per entry.** The ingester refuses bytes that are not the cited instrument. Where the file prints a
  different title or number than the index, set `identity_text` to a phrase the file prints (WaTech, #12; Minnesota and
  Arizona state hooks, #57, #59). The first identity checks accepted another document's text for 55 of 144 California
  entries; now 0 (#52).
- [ ] **Whole-chapter sources** are either sliced or taken whole with the out-of-scope sections recorded as riding along
  (Florida chapter 282, #57; Oregon chapter 276A, #12). Slice shapes are in `_meta/sources/README.md`.
- [ ] **A provision of non-IT law is in scope when its own focus is the governance of state IT,** as a section slice. This
  is the owner's decision of 2026-11-13, first for procurement and records retention, then widened to "the other adjacent
  subjects as long as its focus is regarding the governance of IT" (#67, quoting the decision; #66 for the first form).
  Most candidates were declined after the official text was read: general law that merely also applies to IT, repealed,
  or not yet in force (#67). A section held only because it was named in a candidate list, with no held document citing
  it, was removed (#67: Minnesota 16C.145 and 16A.81, Oregon ORS 291.042).
- [ ] **Forms, templates, workbooks, strategy documents and reports are not instruments.** They go in `left_out:` or, if the
  state's index lists them as library items, are stubs that name what they hold (`../.claude/rules/documents.md`; Virginia's
  Enterprise Data Standards workbook, #54; California's 14 Word forms, #52). The boundary is still open (`spec.md`, Open).

## 5. Stubs, left-out items and watch pages

A stub is a seed entry with `stub: true` and a non-empty `stub_reason`, and no document file; `ingest.py --check` fails a
stub that has one (`src/ingest.py`; `src/check_seed_list.py`). `stub` and `watch_only` are never both set.

- [ ] **A stub's reason is measured, not assumed, and re-measured by the reviewer.** The reviews corrected false reasons
  again and again: Texas's `1 TAC 202` (#56), New York's ITS-P20-004, which was said to be an image page but whose page 1
  alone lacked a text layer and could be read by `ocr: [1]` (#55), Virginia's "no Administrative Code agency has 'Information'
  in its name" (#54), North Carolina's EO 249 reason (#57).
- [ ] **True reasons the states met:** a host that refuses, challenges or needs sign-in (section 2); a script shell
  (Texas Administrative Code, South Dakota; #56, #60); a legacy `.doc` nothing reads (Florida's six rule chapters, 60GG-1 to 60GG-5 and 60FF-3, #57);
  a scan the two OCR engines disagree on, or whose figure agreement is under the bar (New York EO 95 at 83%, #55; Idaho's
  manual at 50%, #59); an embedded OCR layer the shared OCR path refuses (North Carolina EO 249 and 276, #57; Iowa, #59);
  a numbered work instruction that answers 404 (17 North Carolina items, #57); a blank form or template (`../.claude/rules/documents.md`).
- [ ] **A scan is OCRed only by the shared two-engine procedure and the document says so.** `ocr: true` or `ocr: [pages]`,
  `text_source: ocr`, a body warning and conversion notes ending `NOT human-verified`, no dates (`../.claude/rules/documents.md`;
  #52, #55). The ingester refuses any PDF page with no text unless the entry lists it (#52).
- [ ] **A page 404 is not a withdrawal.** The check that settled this in the sibling corpus is not stated in this repo's rules;
  see the PROPOSAL in section 9.
- [ ] **Every found-and-not-seeded instrument is in `left_out:` with its reason,** and the ones that are the owner's call say
  "owner decision" (#55, #56, #57). Left-out lines never start `id:` or `sha256:` (the toolkit edits those lines by regex,
  `../_meta/CLAUDE.md`).
- [ ] **Watch pages:** every policy library, order list or contents index is a `watch_only` entry so a drift run can report
  additions and removals (`../_meta/CLAUDE.md`).
- [ ] **`last_verified` and `verified_by` stay empty** (Hard rule 5). **Names are committed as published** (Hard rule 6).

## 6. Shared code and state code

- [ ] **State code is `src/states/<state>.py`.** It may import `src.ingest_common` and `src.ingest_ocr`;
  `tests/test_states.py` fails any state module that imports `src.ingest` or another state (#53).
- [ ] **A reader problem that two states share goes to the shared module, not into a private copy.** Cleanup two states need
  moves to `src/ingest_common.py` (`../src/CLAUDE.md`). Word and OCR reading were built in #52 and split into shared modules in #53 (Word reading is the toolkit's since corpus-toolkit#267); the section-range slice
  became available to every state in #67.
- [ ] **A state PR does not edit shared code; the state says what it would like.** The PR bodies list "Shared changes this
  state would like (not made here)": Virginia's executive-order identity check (#54), New York's `slice` key set, keyed
  drift fetches and the 80 to 90% OCR band (#55), Texas's refused Secretary of State page (#56).
  - Shared code did change inside two PRs that also seeded documents: Oklahoma's slice (#65, three files) and the any-state
    section slice (#67), which also edited 20 states' `src/states/*.py` and `tests/test_states.py` although Layout item 7
    forbids editing another state's files. Both say what changed and why. See the table at the end.
- [ ] **A shared change is test-first with a fixture cut from bytes already in the repo,** and says which documents' text it
  changes (#80: "No document or data file changes").
- [ ] **A change in what the toolkit does is a toolkit issue.** `../CLAUDE.md` Hard rule 3; the PR bodies end with "Toolkit
  issues to file" (#12, #52).
- [ ] **CI-level changes are shared files.** The one state PR that changed one was #57: CI installs pandoc 3.11 with a pinned checksum
  because Ubuntu's 3.1.3 dropped one Word file's cover page. The committed text depends on poppler 24.02 (CI job on Ubuntu 24.04, #12),
  pandoc 3.11 (#57), tesseract and ocrmypdf (#52). A re-ingest on another machine can change text.

## 7. Build, review, gate

- [ ] **Branch `state/<state>` off `main`, in its own worktree** (#54, #55, #56). One state per branch even when several go
  in one PR; a PR holds at most five states (owner ruling, 2026-12-14). Rebase to update; the org squash-merges (`../CLAUDE.md`).
- [ ] **Test first** (`../src/CLAUDE.md`). Hooks are built with fixtures cut from real bytes (Virginia 12 tests, Texas 9, #54, #56).
  A check must be able to fail: prove it against a broken input once (`../src/CLAUDE.md`; #81 lists the mutations that fail its test).
- [ ] **A separate review re-derives the documents.** Opus reviews what Sonnet built; Sonnet fixes. The reviewer re-fetches through
  `make_fetcher`, re-derives the text with the branch code, compares raw bytes, identity phrases, citations and effective
  dates, reads each official index row by row, retries every stub and left-out reason, and reports findings as must-fix
  and should-fix (#54, #55, #56). How many it re-fetched is stated: all documents for some states, 26 of 77 for Maryland (#57),
  12 to 22 for others (#59).
- [ ] **A fix pass follows and is, per the PR bodies, usually not reviewed again.** Say so under Not verified (#54, #55, #56, #59, #60).
- [ ] **Run the gate yourself on the final tree:** `env -u PYTHONPATH scripts/gates.sh` prints `ALL GATES PASSED` and exits 0
  (`../CLAUDE.md` Hard rule 4, `scripts/gates.sh`). It checks: placeholders, `llms.txt`, `CHANGELOG.md`, frontmatter,
  provenance, graph, status, seed list, analyst questions, `ingest --check` (every document re-derived from its snapshot),
  CODEOWNERS paths, "ingester loads", and the unit tests. It does not run the link check (CI only). Quote the last lines as printed,
  failures included.
  - When the gate prints different document counts on two runs of one tree, say so (#55 reports 424/545 then 470/597 and could not explain it).
- [ ] **`regen` is the last commit.** `scripts/regen.sh`, `git add -A`, commit (`../CLAUDE.md`; #59: each state is one commit, plus one commit
  that regenerates the shared files).
- [ ] **Commit identity and trailers:** repo-local identity; an agent-assisted commit carries an `Assisted-by:` trailer
  (`../CONTRIBUTING.md`, `../CLAUDE.md`).

## 8. The PR

- [ ] **Branch off `main`; the PR body has these sections** (#13 as written, followed from #54 on): counts per type (documents,
  stubs, watch pages); every stub grouped by reason; every left-out item, with the owner decisions marked; what was verified and
  what was not; time taken and what was hard; text for any toolkit issue; what the state would like changed in shared code.
  The body names the conduct incidents (denied requests, a mistaken overwrite, a tamper test that edited snapshots, #57, #59).
- [ ] **A PR holds one state, or up to five (owner ruling, 2026-12-14): one commit per state plus a final regenerate commit.**
  A group PR is built from the state branches combined on `main`, with the gate run on the combined head and quoted
  (made before the ruling: #57, 7 states; #59, 12; #60, 12; #61, 4; #57, #59 and #60 exceed the cap of five). The second of two group PRs conflicts on the four generated files only; rebase
  and run `scripts/regen.sh` (#60).
- [ ] **The PR says what merging does.** "Merging this PR approves <state>'s seed list" (#54 on). A merge to `main` starts the
  image build once `ci` passes (#72) and the deployment repo, not this one, carries it to the cluster (#71, #85); the Dockerfile's `MIN_DOCS` floor is 2000 and
  changes in the same diff as a deliberate drop in documents (#74).
- [ ] **Do not close the ticket from the body.** Every state PR here used `Closes #N` (#54 to #61); under the done-check
  adopted on 2026-12-14 (section 9, item 4) the owner closes the ticket, not the merge.

## 9. What is the owner's

- [ ] **Seed-list approval, which is the merge (owner ruling, 2026-12-14; section 1),** and every item marked "owner decision" in a `left_out:` record
  or a PR body (#54 to #61 each list them).
- [ ] **The corpus-toolkit pin.** It moves in its own PR: the first by hand (#58, v1.37.1), later ones by the toolkit's
  `propagate-pin` after its release gate (#76, #77, #79, #82, #84; toolkit ADR-0014). A state PR does not move it. When a toolkit release changes
  what the keyword leg returns, the pin PR re-records the eval baseline (#84 re-recorded the baseline, 12/76 to 57/76).
- [ ] **Toolkit releases and tags**, not this repo's.
- [ ] **Closing tickets.** All 38 state tickets were closed by their PRs' `Closes` lines. Since 2026-12-14 the owner closes
  the ticket after the closing comment of the done-check (below).
- [ ] **`last_verified` and `verified_by`,** at review (Hard rule 5).
- [ ] **Scope that is a decision:** section-level slicing of non-IT law (decided 2026-11-13, #66, #67), forms and templates
  (`spec.md`, Open), what a repo going public must disclose (#54 on Virginia's footer; #12 on a restricted-marked memo).

### The done-check for a state (adopted by the owner, 2026-12-14)

The owner ruled on 2026-12-14 that the check below, which this playbook first proposed, is the rule. #13's "Done when" has four conditions: every seed entry is a document, a stub with a true reason or a
watch page; every instrument left out is in `left_out:` with its reason; `scripts/gates.sh` prints `ALL GATES PASSED` on a clean
tree; and the PR body has the listed sections. Every state PR met them, and some states closed thin: Michigan 12 documents,
Kansas statutes only, New Hampshire 4 statutes, South Dakota 3 documents and 6 stubs (#59, #60), each flagged under "Read these
first". The rule adds to those four. A state is done when:

1. (the four conditions of #13, as now); and
2. for each of the seven items in section 4, the seed file holds a document or a `left_out:` or stub entry that says why not; and
3. every stub's reason names what would lift it (a host to ask, a reader gap with its issue number, an owner decision); and
4. the ticket's closing comment lists the stubs and open owner decisions, and the owner closes the ticket, not the merge.

Still a **PROPOSAL**, not part of the 2026-12-14 rulings: before a document is removed or a source declared gone, read the listing of record, the number, and what the
replacement says it supersedes; a 404 alone is not a withdrawal. This repo has removals on stronger grounds (#52 removed two Colorado
documents because OIT's live pages no longer list them, and its body says their Drive files still download, so withdrawal was not shown),
which is the case the check is meant for.

## 10. Differs from #13 as written

| #13 says | Practice was | Evidence |
|---|---|---|
| "One PR per state"; "Not allowed: one PR covering two states" | Three single-state PRs (Virginia, New York, Texas), then PRs of 7, 12, 12 and 4 states, one commit per state plus one regen commit. **Ruled 2026-12-14:** a PR holds one state or up to five, one commit per state plus a final regenerate commit; `../CLAUDE.md` says so | #54, #55, #56; #57, #59, #60, #61 |
| "The owner approves the seed list by reviewing the PR"; Hard rule 2 "before any fetch" | Documents were fetched and ingested before the PR; "Merging this PR approves" the seed list. The pilot was fetched on a waiver for the overnight run. **Ruled 2026-12-14:** the owner's merge is the approval; an agent may fetch what its proposed list names, through the repo's fetcher, and the merge approves the list and documents together. Hard rule 2 now says so | #12; #54 to #61 |
| Layout item 7: shared files "not edited by a state PR", shared change in its own PR | Held for the state PRs. Shared code did change in PRs that also seeded documents | #65 (3 files), #67 (`check_seed_list.py`, `states/__init__.py`, `_meta/sources/README.md`, `tests/test_states.py`, 20 other states' `src/states/*.py`), #57 (`ci.yml`) |
| "Add `<state>` to `states` in `_meta/domain.yml`" (in the state tickets #14 to #51; #13 Layout item 7 already says `domain.yml` is not edited by a state PR) | The state list is derived from the seed files; `domain.yml` is not edited. Virginia's build did not, and said so | #53, #54 |
| Layout is numbered from 2; item 1 is absent | The layout table above is the full list | #13 text |
| "Regenerate `STATUS.md` in the same commit as any seed-list change" | Wave PRs regenerate in one last commit; the gate checks the final tree, so commits before it are not each green | #57, #59; `../CLAUDE.md` |
| "One ingester. Extend `src/ingest.py` test-first; do not fork" | One flow in `src/ingest.py`, state hooks in `src/states/<state>.py` (Virginia, Texas, New York, ...) | #53, #54 |
| "Statute sections inside non-IT chapters are left out ... pending an owner decision on section-level slicing" | Decided 2026-11-13: in scope as a section slice when the provision's own focus is IT governance. 68 documents added, 166 candidates declined | #66, #67 |
| "The repo still pins v1.36.4 and feature-detects the newer Fetcher" | Pin is v1.41.0 (`requirements.txt`); `make_fetcher` still feature-detects `curl_on_challenge` | #58, #84; #58 notes the feature-detect was left |
| "Blocked by: the recover-missing-content PR and the toolkit release with the curl transport" (all 38 tickets) | Both done: recovery #52 and v1.37.1 pin #58, before the first state PR | #52, #58 |
| Stop conditions: "Keep going; do not wait for the owner" | Matches. States stubbed and kept going, and listed owner decisions in the PR | #55, #56, #59 |
| Review: "re-fetch and re-derive at least 12 documents across source types" | Reviewers re-fetched all documents for some states and a sample for others; the counts are stated per state. no PR body read states a minimum | #57, #59 |
| Done: four conditions (entries resolved, left-out recorded, gate passes on a clean tree, PR body sections) | Met by every PR; thin states closed on them. **Ruled 2026-12-14:** the fuller check in section 9 is the rule, and the four conditions remain part of it | #13, #59, #60 |
| Waves, parallelism | #13 says "built in parallel and merged one at a time". No issue in this repo read for this playbook (#13, #14 to #51) names a wave size, "waves of three" or a layout refactor. The layout refactor is #53, which preceded the state PRs; the state PRs were made in groups of 3, 7, 12, 12 and 4 | #13, #14 to #51, #53, #54 to #61 |
