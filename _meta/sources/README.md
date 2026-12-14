# _meta/sources

Seed list: one `<state>.yml` per state (see `_meta/CLAUDE.md`). The header below is the
key reference the single manifest carried before it was split.

```
# Every upstream source this corpus consumes. Human-approved via PR BEFORE any
# ingestion (review gate #1).
#
# WHICH KEYS THE TOOLKIT ACTUALLY READS (corpus_toolkit/sources/changes.py):
#   url     REQUIRED. Missing it raises KeyError mid-run, not a clean error.
#   format  Strongly recommended. Without it the format is INFERRED FROM THE URL
#           EXTENSION — and an extensionless URL that actually serves a PDF is
#           inferred as html, so drift detection runs an HTML-to-text converter
#           over PDF bytes and reports a change EVERY RUN, FOREVER. Declare it
#           whenever the URL does not end in a real extension.
#   id      Used to name the snapshot and report which source drifted.
#
# Everything else below is for humans and for this repo's own ingester; the
# toolkit ignores it. That is fine — record what your reviewers need.
#
# sources:
#   - id: ""                # -> _meta/snapshots/<id>.<format>
#     url: ""               # REQUIRED
#     format: pdf           # html | pdf | json | xlsx | ... declare it explicitly
#     citation: ""
#     title: ""
#     doc_type: ""
#     recheck: monthly | quarterly | annual | biennial
#     sha256: ""            # filled at first fetch
#     why_relevant: ""
#     references_out: []
#     identity_text: ""     # optional, PDF policies/standards only: a phrase the document itself
#                           # prints, which the ingester requires before it writes anything. Used
#                           # when the printed title differs from `title` and the policy number is
#                           # not printed. Without it: the citation's policy number, else the title.
#     slice: {}             # optional: the document is part of the file at `url` (several entries may
#                           # share one url when their slices differ). Three shapes:
#                           #   any state:  {section_start: "34.43", section_end_before: "34.44"}  (a section range)
#                           #   colorado:   {article: "73"} or {article: "33.5", part: "19"}
#                           #   california: {code: GOV, path: "3.3.1.8"} or {code: GOV, section: "7405"}
```

The header's "Human-approved via PR BEFORE any ingestion" is the rule as it stood; since the owner's ruling of 2026-12-14 the owner's merge approves the seed list and its documents together (CLAUDE.md, Hard rule 2).

**Section-range slice (any state).** Where the official site serves a whole chapter or title per file, a document may be
the provision, not the chapter: `slice: {section_start, section_end_before}`, both required, non-empty strings, no other key.
The check accepts it on an entry of any state (not California, which keeps its own shape); the state's `to_text` hook cuts it
and its identity check confirms it, test-first. A state whose hook does not cut a slice is refused by the ingester (a sliced PDF
or HTML source is never read whole), and the check refuses another state's shape (an `article` slice on an Oklahoma entry).
Where the site serves one page per section, seed the section pages and no slice is needed. Oklahoma is the worked example: the
Legislature serves each title as one PDF (`os62.pdf`, `os74.pdf`), which is the snapshot;
`section_start` is the printed number of the first section (the heading line `§62-34.43. ...`) and `section_end_before` the
number of the section whose heading ends the slice (that section is not in it). Both are strings, and the ranges of two
entries of one title must differ. The state module cuts the text from the title's body headings (contents entries, with their
dot leaders, are skipped), requires both headings to be there, requires the slice to open and close on the sections the
`citation` names, and refuses a slice that prints an amendment note whose effective date is after the day it is run (the
Legislature prints a section once, as it will read, when an act takes effect later: that is not the law in force).
