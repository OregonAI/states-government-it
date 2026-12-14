# states-government-it

Full-text mirror of how state governments regulate their own IT, including government use
of AI, served to AI agents for cross-state comparison. Non-authoritative: every document
cites its official source. The states held are the files in `_meta/sources/` (listed in `llms.txt`).

- **What and why:** `docs/spec.md`. Scope, states and tags: `_meta/domain.yml`.
- **Work queue:** GitHub issues on `OregonAI/states-government-it` (`docs/agents/issue-tracker.md`).
- **Folder rules** load when you work there: `_meta/`, `src/`, `docs/`, and
  `.claude/rules/documents.md` for the five content folders.

## Workflow

Seed list proposed → ingest (only what the list names) → `scripts/gates.sh` green → PR → owner review.
Branch off `main`, one PR per issue (a PR may hold up to five state tickets, below), rebase to update (the org squash-merges). The owner
merges, and the merge is the approval.

**A PR holds one state, or up to five (owner ruling, 2026-12-14).** Each state is one commit of new files:
`_meta/sources/<state>.yml`, `src/states/<state>.py`, `tests/<state>/`, `tests/fixtures/<state>/`, the
documents and snapshots, `changelog.d/<state>-*.md`; a final commit regenerates the generated files.
No shared file is edited. Then run `scripts/regen.sh`: it rebuilds the generated files (`_meta/graph.json`,
`STATUS.md`, `llms.txt`, `CHANGELOG.md`). Commit them last, and after every rebase run it again: it is the whole
resolution of a conflict in any of them (`scripts/regen.sh`, `git add -A`, `git rebase --continue`), and git may
also merge them cleanly into stale content, which `scripts/gates.sh` catches.

A state is done by the check in `docs/playbook-add-a-state.md` section 9 (ruling, 2026-12-14); it includes the
four "Done when" conditions of issue #13.

## Hard rules

1. **Source or stop.** Every word of a document comes from the fetched official source.
   When a source is unreachable or unparseable, make the entry a stub and say so.
2. **The owner's merge approves the seed list and its documents together (ruling, 2026-12-14).** An agent may
   fetch what its proposed seed list names, through `make_fetcher`. Nothing enters by crawling; refusals
   become stubs.
3. **This repo holds content, not shared code.** A feature another policy domain would
   need belongs in `OregonAI/corpus-toolkit`. Code here is this domain's ingester and checks.
4. **Gates are scripts.** `scripts/gates.sh` is the gate. Report its output as it printed,
   failures included.
5. **Leave `last_verified` and `verified_by` empty.** The owner fills them at review.
6. **Names in mirrored records are public record.** Commit them as published.

## Found a defect? Fix it in the change you are making.

A defect is anything that gives a wrong answer: a check that checks nothing, a documented
command that fails, a stale claim, wrong or incomplete data, a workaround.

Open an issue only when one of these holds:

1. It needs a decision that is the owner's to make. Label it `ready-for-human`.
2. The fix would make this change's diff hard to review.
3. The fix is in a file this change does not touch, or in another repo. File it in the
   repo that owns the fix (toolkit defects go to `OregonAI/corpus-toolkit`).

An issue states what is wrong, how it was found (the command or the data), what it breaks,
what would fix it, and its **trigger**: the condition under which it starts to matter. With
no trigger, write a comment at the site instead. At most two issues per task: more than two
findings is one issue naming the pattern. A review finding fixed in the same change is
already tracked. If you cannot file, hand the owner the issue text in your final message.

## Commands

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # once
scripts/gates.sh                                                       # before every commit
```

Commit identity is repo-local (`git config user.email`); keep it.
