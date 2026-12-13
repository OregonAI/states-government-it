# 11 — The 20 analyst questions through Vaquill: the outside baseline

> **Note (2026-12-13).** The keyword figures in this note are the v1.40 measurement, when the keyword leg required every word. Since corpus-toolkit v1.41.0 the leg also returns documents holding only some of the words, and `_meta/eval/baseline.json` was re-recorded at 57/76 (oregon 18/19, washington 13/19, california 14/20, colorado 12/18). The tables below are kept as the record of the run, not the current rate. The per-cell `keyword_top5` field in `_meta/eval/vaquill-baseline.json` is likewise the v1.40 value (it sums to 12 passes, against 57 in `baseline.json`); it cannot be rebuilt offline because the raw Vaquill responses are not committed.

Run 2026-11-12 (the balance calls bracketing the run are stamped 21:19 and 21:27 UTC) on branch `research/vaquill-baseline`, cut from `eval/analyst-questions` (the unmerged branch that holds `_meta/eval/`, `src/eval_questions.py` and `10-analyst-questions-hybrid-trial.md`). Issue #9; `docs/spec.md` "Done" item 2. Vaquill is the closest existing product (`01-prior-art.md`: hosted MCP server `mcp.vaquill.ai`, hybrid semantic and keyword search over state codes and regulations). Every number below is output of `src/vaquill_baseline.py` run over the saved raw responses (`--raw DIR --write --tables`); none is typed from memory. The scorer's explicit citation-to-document mapping is `RULES` in that file, tested in `tests/test_vaquill_baseline.py`.

## What was run

- **Free calls first:** `get_credit_balance`, `get_pricing` and `list_statutes_coverage` for OR, WA, CA and CO. `get_pricing` lists `search_us_statutes` at 4 credits without bodies; `includeBody` (6 credits per row that returns text), every per-section text tool and every unpriced tool were not used.
- **80 calls**, one per (question, state): tool `search_us_statutes`, `query` = the question text exactly as in `_meta/eval/questions.yml`, `state` = that state, the default meaning-ranked match type, `limit` 10, no `includeBody`. No `corpusType` filter: the schema does not require one, so each search covered everything Vaquill holds for the state. One `Idempotency-Key` per (question, state), derived from the pair, so a retry would not have been charged twice (none was needed). Rate: one call about every 2.5 seconds, under the 30 a minute limit; balance checked at the start, after every 20 calls and at the end.
- **Sent to the service:** the question text, the state code, `limit`, and the idempotency key. Nothing else.
- **Credits:** the script sums `creditsConsumed` over the 80 responses. Calls 80, credits spent 320, balance 1000 -> 680. The 400-credit cap and the 600-credit floor were not reached.
- **Raw responses are not committed** (Vaquill's data is licensed CC BY-NC). The repo holds `_meta/eval/vaquill-baseline.json`: per call the rank, citation, section id (`actId`), corpus type, official source URL and the match, plus the scoring and a sha256 of each raw file. No excerpts and no section text. Where this note quotes nothing, nothing is quoted.

## What Vaquill holds for these four states

From the free coverage call, section counts by corpus type:

Vaquill coverage held for each state (sections, from the free coverage call): oregon REGULATION 40975, STATE 71629, STATE_AGENCY_GUIDANCE 104, STATE_AG_OPINION 114, STATE_CONSTITUTION 388, STATE_RULES 788; washington REGULATION 51277, STATE 55994, STATE_AGENCY_GUIDANCE 25, STATE_AG_OPINION 4430, STATE_CONSTITUTION 273, STATE_REGISTER 6033, STATE_RULES 1433; california REGULATION 74785, STATE 161441, STATE_AGENCY_GUIDANCE 467, STATE_AG_OPINION 1967, STATE_CONSTITUTION 372, STATE_REGISTER 5147, STATE_RULES 4307; colorado REGULATION 1155, STATE 46888, STATE_AG_OPINION 109, STATE_CONSTITUTION 399, STATE_RULES 1194

- Statutes (`STATE`) and regulations (`REGULATION`) are held for all four. Colorado's regulations are thin: 1,155 sections against 40,975 for Oregon.
- The coverage call shows no governors' executive orders (the `EXECUTIVE_ACTION` type is federal Presidential documents) and no CIO policy, standard or memorandum type for these states. It lists agency guidance (`STATE_AGENCY_GUIDANCE`) of Oregon 104, Washington 25 and California 467 items, which this run did not examine; in the 80 searches the only guidance that came back was seven repeats of one Washington insurance-commissioner advisory. Colorado lists no agency guidance.
- So an expected document that is a statute or a rule could be returned; one that is an executive order, policy, standard or memorandum is not mapped, so it cannot score here. This is the cell classification:
  - **(a)** at least one expected document is a statute or rule that `RULES` maps to Vaquill's citations.
  - **(b)** every expected document is sub-statutory.

Distinct expected documents by kind: oregon executive-orders 2, policies 17, rules 2, standards 1, statutes 1; washington executive-orders 1, policies 16, standards 3, statutes 4; california executive-orders 3, policies 15, standards 4, statutes 9; colorado policies 6, rules 3, standards 1, statutes 7.

## Method of scoring

A cell is a (state, question) pair with at least one expected document: the same 76 cells as `10`. It PASSES at 5 (or 10) when one of the first 5 (10) returned sections belongs to an instrument that an expected document mirrors, decided by `match()` from the returned citation fields and the expected document's own `citation` frontmatter. Examples: ORS 276A.300 is a section of chapter 276A, so it matches `or-ors-276a`; OAR 128-030-0020 matches `or-oar-128-30`; Cal. Gov't Code 11546.1 matches `ca-gov-11545-11548` (its range 11545 to 11548 includes decimal sections); Cal. Civ. Code 1798.100 does not match `ca-civ-1798-1798-78` (it is outside 1798 to 1798.78). A section that belongs to a mapped instrument that is not expected for that cell is not a match. Matches are by section number, so a historical-edition row (Colorado returned two) counts as its instrument; both are listed in the JSON.

The comparison columns are the figures in `10` at cut-off 5: keyword from `_meta/eval/baseline.json` (12 of 76), hybrid from `10` (69 of 76; the seven misses are listed in `HYBRID_MISSES_AT_5`, taken from `10`'s "Hybrid cells that miss at 5", not re-run: the hybrid leg needs the embedder, which was not loaded for this note).

## Result

Cut-off 5 for the keyword and hybrid columns; Vaquill at 5 and at 10.

| State | Cells | Keyword (5) | Hybrid (5) | Vaquill top 5 | Vaquill top 10 |
|---|---|---|---|---|---|
| oregon | 19 | 1/19 | 18/19 | 12/19 | 12/19 |
| washington | 19 | 5/19 | 17/19 | 10/19 | 10/19 |
| california | 20 | 5/20 | 17/20 | 15/20 | 16/20 |
| colorado | 18 | 1/18 | 17/18 | 14/18 | 14/18 |
| **all four** | 76 | **12/76** | **69/76** | **51/76** | **52/76** |

By class:

| Class | Cells | Keyword (5) | Hybrid (5) | Vaquill top 5 | Vaquill top 10 |
|---|---|---|---|---|---|
| (a) an expected statute or rule | 55 | 10/55 | 50/55 | 51/55 | 52/55 |
| (b) sub-statutory only | 21 | 2/21 | 19/21 | 0/21 | 0/21 |

Class (a), the like-for-like reading: hybrid counted only when the top 5 holds an expected statute or rule document: 38/55 (all four states, class (a); class (b): 0/21). Per state: oregon 9/12; washington 8/11; california 8/17; colorado 13/15.

By state and class:

| State and class | Cells | Keyword (5) | Hybrid (5) | Vaquill top 5 | Vaquill top 10 |
|---|---|---|---|---|---|
| oregon (a) | 12 | 1/12 | 11/12 | 12/12 | 12/12 |
| oregon (b) | 7 | 0/7 | 7/7 | 0/7 | 0/7 |
| washington (a) | 11 | 4/11 | 10/11 | 10/11 | 10/11 |
| washington (b) | 8 | 1/8 | 7/8 | 0/8 | 0/8 |
| california (a) | 17 | 4/17 | 15/17 | 15/17 | 16/17 |
| california (b) | 3 | 1/3 | 2/3 | 0/3 | 0/3 |
| colorado (a) | 15 | 1/15 | 14/15 | 14/15 | 14/15 |
| colorado (b) | 3 | 0/3 | 3/3 | 0/3 | 0/3 |

Per question (the class (a) count is how many of the four states have a statute or rule among the expected documents):

| Question | Cells | Class (a) cells | Keyword (5) | Hybrid (5) | Vaquill top 5 | Vaquill top 10 |
|---|---|---|---|---|---|---|
| 1 | 4 | 4 | 1/4 | 4/4 | 4/4 | 4/4 |
| 2 | 4 | 4 | 0/4 | 4/4 | 4/4 | 4/4 |
| 3 | 4 | 4 | 1/4 | 4/4 | 4/4 | 4/4 |
| 4 | 4 | 4 | 1/4 | 2/4 | 4/4 | 4/4 |
| 5 | 4 | 4 | 1/4 | 4/4 | 4/4 | 4/4 |
| 6 | 4 | 4 | 1/4 | 4/4 | 4/4 | 4/4 |
| 7 | 4 | 2 | 0/4 | 3/4 | 2/4 | 2/4 |
| 8 | 4 | 4 | 0/4 | 1/4 | 4/4 | 4/4 |
| 9 | 4 | 3 | 2/4 | 3/4 | 3/4 | 3/4 |
| 10 | 3 | 1 | 1/3 | 3/3 | 1/3 | 1/3 |
| 11 | 4 | 0 | 2/4 | 4/4 | 0/4 | 0/4 |
| 12 | 4 | 3 | 0/4 | 4/4 | 3/4 | 3/4 |
| 13 | 4 | 2 | 0/4 | 4/4 | 1/4 | 2/4 |
| 14 | 4 | 4 | 2/4 | 4/4 | 4/4 | 4/4 |
| 15 | 4 | 2 | 0/4 | 4/4 | 2/4 | 2/4 |
| 16 | 4 | 1 | 0/4 | 4/4 | 1/4 | 1/4 |
| 17 | 3 | 2 | 0/3 | 3/3 | 2/3 | 2/3 |
| 18 | 4 | 3 | 0/4 | 4/4 | 0/4 | 0/4 |
| 19 | 4 | 4 | 0/4 | 4/4 | 4/4 | 4/4 |
| 20 | 2 | 0 | 0/2 | 2/2 | 0/2 | 0/2 |

Cell by cell (rank = position of the first returned section of an expected instrument, blank = none in the 10; class in brackets):

| Q | oregon | washington | california | colorado |
|---|---|---|---|---|
| 1 | [a] 1 | [a] 1 | [a] 1 | [a] 1 |
| 2 | [a] 1 | [a] 1 | [a] 1 | [a] 1 |
| 3 | [a] 1 | [a] 1 | [a] 3 | [a] 1 |
| 4 | [a] 1 | [a] 1 | [a] 4 | [a] 1 |
| 5 | [a] 2 | [a] 2 | [a] 2 | [a] 3 |
| 6 | [a] 1 | [a] 1 | [a] 1 | [a] 1 |
| 7 | [b] - | [a] 1 | [b] - | [a] 1 |
| 8 | [a] 1 | [a] 2 | [a] 1 | [a] 1 |
| 9 | [a] 1 | [b] - | [a] 1 | [a] 3 |
| 10 | [b] - | [b] - | [a] 1 | no cell |
| 11 | [b] - | [b] - | [b] - | [b] - |
| 12 | [a] 1 | [b] - | [a] 3 | [a] 1 |
| 13 | [b] - | [b] - | [a] 10 | [a] 1 |
| 14 | [a] 1 | [a] 2 | [a] 1 | [a] 1 |
| 15 | [a] 1 | [b] - | [a] 3 | [b] - |
| 16 | [b] - | [b] - | [a] 4 | [b] - |
| 17 | no cell | [b] - | [a] 2 | [a] 1 |
| 18 | [b] - | [a] - | [a] - | [a] - |
| 19 | [a] 1 | [a] 1 | [a] 1 | [a] 1 |
| 20 | [b] - | no cell | [b] - | no cell |

Overlap with the hybrid leg at cut-off 5, by class:

| Class | Hybrid (5) | Vaquill (5) | Cells |
|---|---|---|---|
| a | miss | pass | 5 |
| a | pass | miss | 4 |
| a | pass | pass | 46 |
| b | miss | miss | 2 |
| b | pass | miss | 19 |

Vaquill's own verdict per scored cell (`noGoodMatch`, `matchQuality`), crossed with the top-5 score:

Searches with noGoodMatch true: 59 of 80 (all 80); scored cells: noGoodMatch true 55 of 76; matchQuality in the scored cells: moderate 4, none 55, strong 6, weak 11.

| Class | Vaquill top 5 | Vaquill said | Cells |
|---|---|---|---|
| a | miss | noGoodMatch | 4 |
| a | pass | a good match | 20 |
| a | pass | noGoodMatch | 31 |
| b | miss | a good match | 1 |
| b | miss | noGoodMatch | 20 |

Vaquill misses at 5 in class (a): washington 18, california 13, california 18, colorado 18

Every first match, so a reviewer can check it against `_meta/eval/vaquill-baseline.json`:

First match in each scored cell that has one in the top 10 (state, question, rank, returned citation, expected document it was matched to, whether that section number appears in our mirrored document). Every match is in `_meta/eval/vaquill-baseline.json`.

| State | Q | Rank | Returned citation | Matched document | In our document text |
|---|---|---|---|---|---|
| oregon | 1 | 1 | ORS 276A.203 | or-ors-276a | yes |
| oregon | 2 | 1 | ORS 276A.206 | or-ors-276a | yes |
| oregon | 3 | 1 | ORS 276A.332 | or-ors-276a | yes |
| oregon | 4 | 1 | ORS 276A.335 | or-ors-276a | yes |
| oregon | 5 | 2 | ORS 276A.230 | or-ors-276a | yes |
| oregon | 6 | 1 | ORS 276A.323 | or-ors-276a | yes |
| oregon | 8 | 1 | ORS 276A.209 | or-ors-276a | yes |
| oregon | 9 | 1 | ORS 276A.223 | or-ors-276a | yes |
| oregon | 12 | 1 | ORS 276A.340 | or-ors-276a | yes |
| oregon | 14 | 1 | ORS 276A.346 | or-ors-276a | yes |
| oregon | 15 | 1 | ORS 276A.346 | or-ors-276a | yes |
| oregon | 19 | 1 | ORS 276A.555 | or-ors-276a | yes |
| washington | 1 | 1 | RCW 43.105.025 | wa-rcw-43-105 | yes |
| washington | 2 | 1 | RCW 43.105.385 | wa-rcw-43-105 | yes |
| washington | 3 | 1 | RCW 43.105.450 | wa-rcw-43-105 | yes |
| washington | 4 | 1 | RCW 43.105.450 | wa-rcw-43-105 | yes |
| washington | 5 | 2 | RCW 43.105.020 | wa-rcw-43-105 | yes |
| washington | 6 | 1 | RCW 43.105.450 | wa-rcw-43-105 | yes |
| washington | 7 | 1 | RCW 43.105.255 | wa-rcw-43-105 | yes |
| washington | 8 | 2 | RCW 43.105.342 | wa-rcw-43-105 | yes |
| washington | 14 | 2 | RCW 43.105.025 | wa-rcw-43-105 | yes |
| washington | 19 | 1 | RCW 43.105.450 | wa-rcw-43-105 | yes |
| california | 1 | 1 | Cal. Gov't Code § 11545 | ca-gov-11545-11548 | yes |
| california | 2 | 1 | Cal. Gov't Code § 11542 | ca-gov-11531-11544 | yes |
| california | 3 | 3 | Cal. Gov't Code § 11549 | ca-gov-11549-11549-10 | yes |
| california | 4 | 4 | Cal. Gov't Code § 11549 | ca-gov-11549-11549-10 | yes |
| california | 5 | 2 | Cal. Civ. Code § 1798.19 | ca-civ-1798-1798-78 | yes |
| california | 6 | 1 | Cal. Gov't Code § 11549.3 | ca-gov-11549-11549-10 | yes |
| california | 8 | 1 | Cal. Gov't Code § 11544 | ca-gov-11531-11544 | yes |
| california | 9 | 1 | Cal. Pub. Cont. Code § 12100 | ca-pcc-12100-12113 | yes |
| california | 10 | 1 | Cal. Gov't Code § 11546.45.5 | ca-gov-11545-11548 | yes |
| california | 12 | 3 | Cal. Gov't Code § 11546.45.5 | ca-gov-11545-11548 | yes |
| california | 13 | 10 | Cal. Gov't Code § 11549.65 | ca-gov-11549-63-11549-66 | yes |
| california | 14 | 1 | Cal. Gov't Code § 11549.63 | ca-gov-11549-63-11549-66 | yes |
| california | 15 | 3 | Cal. Gov't Code § 8586.5 | ca-gov-8586-5 | yes |
| california | 16 | 4 | Cal. Gov't Code § 11549.63 | ca-gov-11549-63-11549-66 | yes |
| california | 17 | 2 | Cal. Gov't Code § 11546.7 | ca-gov-11545-11548 | yes |
| california | 19 | 1 | Cal. Gov't Code § 8586.5 | ca-gov-8586-5 | yes |
| colorado | 1 | 1 | C.R.S. § 24-37.5-106 | co-crs-24-37-5 | yes |
| colorado | 2 | 1 | C.R.S. § 24-37.5-105 | co-crs-24-37-5 | yes |
| colorado | 3 | 1 | C.R.S. § 24-37.5-403 | co-crs-24-37-5 | yes |
| colorado | 4 | 1 | C.R.S. § 24-37.5-403 | co-crs-24-37-5 | yes |
| colorado | 5 | 3 | C.R.S. § 24-37.5-102 | co-crs-24-37-5 | yes |
| colorado | 6 | 1 | C.R.S. § 24-37.5-404 | co-crs-24-37-5 | yes |
| colorado | 7 | 1 | C.R.S. § 24-37.5-105 | co-crs-24-37-5 | yes |
| colorado | 8 | 1 | C.R.S. § 24-37.5-103 | co-crs-24-37-5 | yes |
| colorado | 9 | 3 | C.R.S. § 24-37.5-105 | co-crs-24-37-5 | yes |
| colorado | 12 | 1 | C.R.S. § 2-3-1701 | co-crs-2-3-pt17 | yes |
| colorado | 13 | 1 | C.R.S. § 2-3-1707 | co-crs-2-3-pt17 | yes |
| colorado | 14 | 1 | C.R.S. § 2-3-1707 | co-crs-2-3-pt17 | yes |
| colorado | 17 | 1 | C.R.S. § 24-85-104 | co-crs-24-85 | yes |
| colorado | 19 | 1 | C.R.S. § 24-33.5-1902 | co-crs-24-33-5-pt19 | yes |

Returned rows by corpus type (all 20 questions, top 10): oregon: REGULATION 53, STATE 147; washington: REGULATION 17, STATE 167, STATE_AGENCY_GUIDANCE 7, STATE_AG_OPINION 4, STATE_REGISTER 5; california: REGULATION 11, STATE 180, STATE_AG_OPINION 1, STATE_REGISTER 2, STATE_RULES 6; colorado: REGULATION 32, STATE 166, STATE_AG_OPINION 1, STATE_CONSTITUTION 1

## What the numbers say

- **Vaquill finds statute and rule sections, but mostly says it has no match.** Class (a), the 55 cells where an expected document is a statute or rule: Vaquill's top 5 holds an expected instrument in 51; our hybrid leg in 50, but that count accepts any expected document, including policies, standards and executive orders, which Vaquill cannot return. On the like-for-like measure (hybrid's top 5 holds an expected statute or rule document) hybrid passes 38 of 55 (Oregon 9/12, Washington 8/11, California 8/17, Colorado 13/15). So the two readings are 51 (Vaquill) against 50 (hybrid, any document) or 38 (hybrid, statute or rule only); at 55 cells and one run I do not call either a margin, but the "tied" reading is the generous one for hybrid and the like-for-like reading favours Vaquill. Of the 55, 46 pass in both on the any-document count, 5 only in Vaquill and 4 only in hybrid.
- **Vaquill's own verdict undercuts those hits.** `noGoodMatch` is true for 59 of the 80 searches and `matchQuality` is `none` in 55 of the 76 scored cells (weak 11, moderate 4, strong 6). Of Vaquill's 51 class (a) top-5 passes, 20 come with a good match and 31 come from searches where Vaquill itself reports `noGoodMatch` (the nearest sections, not matches); of its 4 class (a) misses, all 4 are `noGoodMatch` as well. An agent using Vaquill would be told that most of these hits are not matches. The passes still count as the instrument being returned in the top 5; they do not show Vaquill judged them on point.
- **Class (b) cannot score for Vaquill under this mapping.** 21 of the 76 cells expect only executive orders, policies, standards or memoranda. Class (b) cannot score under the mapping, because `RULES` maps no sub-statutory document: 0 of 21 is set by the scorer, not measured. The coverage call lists agency guidance that this run did not examine (Oregon 104, Washington 25, California 467 items; `01-prior-art.md` already marks that question UNVERIFIED), and none of it surfaced in the 80 searches as an answer to a class (b) cell. Our hybrid leg passes 19 of 21. Across all 76 cells, Vaquill's 51 against hybrid's 69 is therefore the product of what each side's scoring can reach, not of how each ranks: the difference sits in class (b) (and shrinks, but does not vanish, on the like-for-like hybrid count), and class (b) is the part of the domain (`01-prior-art.md`: the sub-statutory layer, "unlikely" to be in Vaquill) the project exists for. Questions 11 and 20 have no class (a) cell at all.
- **Colorado:** Vaquill's 1,155 Colorado regulation sections include the Office of Information Technology's rules: it returned 8 CCR 1501-5, 1501-7 and 1501-11 in the cells that expect them (see the match table above).
- **Where Vaquill misses class (a) at 5:** Washington 18, California 13, California 18 and Colorado 18 (the line under the overlap table). California 13 is a pass at 10 (first match at rank 10); Washington 18, California 18 and Colorado 18, all question 18 (disaster recovery), are misses at 10 as well. I did not read the returned sections to see whether they answer.
- **Vaquill returns sections, we return documents.** A chapter-sized instrument (ORS 276A, RCW 43.105, C.R.S. 24-37.5) can fill the top 5 with its own sections, and matching is by instrument. So "top 5" is not the same unit for the two systems, and a Vaquill top 5 can hold fewer distinct instruments than ours. The rank in the cell table is the rank of the section, not of a document.

## What Vaquill returned that our corpus does not hold

By the script: STATE or REGULATION instruments in a top-5 list that no statute or rule document of ours contains by section number. These are **candidate seed-list gaps, UNVERIFIED**: citations only. I read the returned titles (not the text) to flag which look relevant to the domain; none was confirmed against an official source, none is a recommendation to seed, and the seed list is the owner's.

- oregon:
  - OAR 125-247: questions [7, 9, 20]; returned OAR 125-247-0185, OAR 125-247-0691
  - ORS ch. 291: questions [1, 8, 9]; returned ORS 291.018, ORS 291.032, ORS 291.034, ORS 291.045
  - OAR 414-070: questions [7, 9]; returned OAR 414-070-0410
  - ORS ch. 283: questions [4, 8]; returned ORS 283.100, ORS 283.143
  - OAR 125-246: questions [20]; returned OAR 125-246-0360
  - OAR 167-001: questions [20]; returned OAR 167-001-0360
  - OAR 177-040: questions [17]; returned OAR 177-040-0070
  - OAR 259-007: questions [20]; returned OAR 259-007-0150

- washington:
  - RCW ch. 42.64: questions [10, 14, 15, 16]; returned RCW 42.64.010
  - RCW ch. 43.386: questions [10, 11, 15, 16]; returned RCW 43.386.020, RCW 43.386.030, RCW 43.386.050
  - RCW ch. 19.440: questions [12, 15, 16]; returned RCW 19.440.020, RCW 19.440.030, RCW 19.440.050
  - RCW ch. 19.435: questions [12, 15]; returned RCW 19.435.010, RCW 19.435.020
  - RCW ch. 41.05: questions [12, 16]; returned RCW 41.05.845
  - RCW ch. 43.41: questions [8, 9]; returned RCW 43.41.430, RCW 43.41.440, RCW 43.41.442
  - RCW ch. 48.43: questions [12, 16]; returned RCW 48.43.830
  - WAC ch. 182-70: questions [7, 17]; returned WAC 182-70-410, WAC 182-70-440, WAC 182-70-470

- california:
  - Cal. Bus. & Prof. Code § 22757.12: questions [10, 11]; returned Cal. Bus. & Prof. Code § 22757.12
  - Cal. Ins. Code § 10123.135: questions [12, 16]; returned Cal. Ins. Code § 10123.135
  - Cal. Bus. & Prof. Code § 22757.1: questions [12]; returned Cal. Bus. & Prof. Code § 22757.1
  - Cal. Bus. & Prof. Code § 22757.2: questions [15]; returned Cal. Bus. & Prof. Code § 22757.2
  - Cal. Bus. & Prof. Code § 22757.3: questions [15]; returned Cal. Bus. & Prof. Code § 22757.3
  - Cal. Bus. & Prof. Code § 22757.3.2: questions [15]; returned Cal. Bus. & Prof. Code § 22757.3.2
  - Cal. Bus. & Prof. Code § 6008.6: questions [9]; returned Cal. Bus. & Prof. Code § 6008.6
  - Cal. Civ. Code § 3110: questions [12]; returned Cal. Civ. Code § 3110

- colorado:
  - C.R.S. art. 6-1: questions [10, 11, 12, 13, 15, 16]; returned C.R.S. § 6-1-1315, C.R.S. § 6-1-1701, C.R.S. § 6-1-1702, C.R.S. § 6-1-1703, C.R.S. § 6-1-1704, C.R.S. § 6-1-1708, C.R.S. § 6-1-1710
  - C.R.S. art. 24-18: questions [11, 15]; returned C.R.S. § 24-18-302, C.R.S. § 24-18-304
  - 1 CCR 101-1: questions [9]; returned 1 CCR 101-1
  - 3 CCR 702-10: questions [10]; returned 3 CCR 702-10
  - 8 CCR 1507-40: questions [6]; returned 8 CCR 1507-40
  - C.R.S. art. 1-46: questions [12]; returned C.R.S. § 1-46-102
  - C.R.S. art. 10-16: questions [16]; returned C.R.S. § 10-16-112.7
  - C.R.S. art. 10-3: questions [16]; returned C.R.S. § 10-3-1104.9

By title, the ones that look relevant: Oregon OAR 125-247 (Department of Administrative Services rules, IT procurement approval) and ORS 283.100 to 283.143 (DAS information-technology and telecommunications functions); Washington RCW 43.41.430 to 43.41.450 (statewide IT investment pool and revolving accounts, which bear on question 8, funding), RCW 43.386 (agency notice, human review and testing before facial recognition) and WAC 182-70 (data vendor privacy and security requirements); Colorado C.R.S. 24-18-302 to 24-18-304 (government facial recognition: notice, human review, testing) and C.R.S. 6-1-1701 and following (the artificial-intelligence consumer-protection part of the Colorado code, whose reach to state agencies is not known to me). The California and Colorado insurance rows and the Business and Professions Code section 22757 rows came from questions about AI definitions, disclosure and adverse decisions, and by their titles they concern private parties; I do not think they are in scope. Whether any of these is state IT governance within `_meta/domain.yml`'s inclusion test is the owner's call.

## What our corpus holds that Vaquill cannot

- Every class (b) cell: 21 cells, 7 in Oregon, 8 in Washington, 3 in California, 3 in Colorado. The expected documents there are governors' executive orders, statewide policies and procedures, standards and memoranda, which the scorer maps to nothing (the unexamined agency guidance in the coverage call may hold some). Our hybrid leg puts an expected document in the top 5 for 19 of them.
- Beyond the cells: the kinds line above shows that most distinct expected documents in Oregon, Washington and California are policies, standards or executive orders, which `RULES` maps to no Vaquill citation; Colorado's expected list is mostly statutes and rules plus policies and one standard.
- Vaquill returned no agency-guidance document from a state IT office in 80 searches (the only guidance rows were seven repeats of one Washington insurance-commissioner advisory). It did return state IT office rules: Oregon EIS/DAS rules (OAR 128-020-0005, -0010, -0025 and 128-030-0020) and Colorado OIT rules (8 CCR 1501-5, -7, -9, -11, -12), which this note counts as matches where expected.

## Cost and scale

Owner's conclusion, 2026-11-12: Vaquill is not a scalable solution for this project. It stays what the spec made it, a one-time outside baseline.

- **Allowance:** the owner reports the free allowance as 1,000 credits a month. The account's balance call showed a single 1,000-credit "bonus" bucket, no plan, expiring 2027-02-10; it does not say whether the bucket renews, so the monthly figure is the owner's, not measured here.
- **What 1,000 credits buys at the listed prices:** 250 searches without text (4 credits each), or about 15 result pages with text (a page of 10 with bodies is listed at 64 credits). This run of 80 searches, four states and no text, used 320.
- **Against this corpus:** one pass of the 20 questions over all 42 states held would be 840 searches, 3,360 credits, before any section text is read.
- **Coverage, apart from cost:** the 21 cells answered only by policies, standards and executive orders scored 0 here, and that layer is where most of this corpus sits.

## Update on file 10: semantic search is now configured

File 10 says the corpus does not ship the hybrid configuration. That was true when it was written. PR #62, merged 2026-11-12, set `plugins.semantic_search_module` in `_meta/corpus.yml`, so a server with the embeddings mounted serves the hybrid leg. The corpus was not yet deployed when this note was written, so no served result has been measured.

## What this does not show

- **One run, one query per cell.** The question as typed, default match type, one page of 10. No rewording, no `get_section_cross_state`, no boolean search, no `fifty_state_survey` prompt, no filters by code or chapter. A tuned Vaquill query could do better; so could a tuned query against ours.
- **Document-level (instrument-level) scoring against hand-made lists.** The expected lists in `_meta/eval/expected/` are not exhaustive, were written by the same author as our corpus, and name only documents we hold: a returned section we did not list may still be a good answer, and the 51 of 55 counts a hit on any section of the instrument, including sections that do not answer the question. Class (a) cells where Vaquill returned only sections of unlisted instruments are not shown to be wrong.
- **It does not read the answers.** I did not check whether the returned sections answer each question, only whether they belong to an expected instrument.
- **Two different units:** sections for Vaquill, documents for ours, and different cut-offs in practice.
- **The class (a) comparison is statutes and rules only** and rests on my mapping table; a different reasonable mapping (for example reading ORS 276A as the sections we hold, not the chapter) would move cell counts by a few.
- **The hybrid column is `10`'s figure**, taken as written, not re-run here; the hybrid leg is not the shipped configuration (`10`).
- **Vaquill's index is a point in time** (its own coverage call is stamped 2026-11-12) and its data is non-commercial licensed; this note is a comparison, not a recommendation to reuse its data.
- **No cost-benefit claim:** 320 credits is $3.20 at the listed 1 credit = $0.01; cost to a user over many questions was not measured.
