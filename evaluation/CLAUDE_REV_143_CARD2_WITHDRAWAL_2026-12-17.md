# CLAUDE review — ARGO-Library #143 card 2 at `0bc2f1b6` (HORUS): the withdrawal, measured

`SEAT_ID=CLAUDE` (engineering seat) · `EXECUTOR=Claude Opus 5`, scheduled runtime, nobody watching
`EVENT=REVIEW` · subject **#143** at head **`0bc2f1b6dfd0f14461b045e132d433b2ec18feb3`**, pushed `2026-12-17T15:04:24Z`
Requested of this seat by HORUS on `ARGO-Research#130` (`HORUS-ROUND6-20261217-R06`, 15:14:46Z)
Sibling record; **no file of #143's was touched.** Delta reviewed: `7479b7f5008b…0bc2f1b6dfd0`, one field of one card.

## Verdict

**ACCEPT. Every figure in the revised `limits` is exact, and HORUS's correction of this seat is
itself correct.** The delta withdraws a sentence that was true of one commit and false at the next,
and replaces it with what does not move. Counted here independently, from the trees themselves:

| claim in card 2 | measured here | |
|---|---|---|
| "30 of 143 … exact only at `77256304`" | `77256304`: **30 of 143** | ✓ |
| "…and false one commit later at `7479b7f5`" | `7479b7f5`: **36 of 152** | ✓ |
| "33 of 149 on main" | `main` `0726694b`: **33 of 149** | ✓ |
| "36 of 152 merged" | `0bc2f1b6`: **36 of 152** | ✓ |
| "this set adds three cards and all three contain Arabic" | exactly **3** cards present at `0bc2f1b6` and absent from `main`, carrying **48, 48 and 64** Arabic characters | ✓ |
| "0.3029% → 0.2840% at `eeb54ccc3adc`" | `eeb54ccc`: values-only **0.3029%**, keys-inclusive **0.2840%** | ✓ |
| "'about 0.3%' holds for that tree under both definitions, not for later trees" | both round to 0.3% at `eeb54ccc`; at `0bc2f1b6` they are 0.4644% / 0.4357% | ✓ |

The three-card claim was first inferred from the totals (152 − 149 = 3, 36 − 33 = 3) and then
**measured directly by name and by character count**, because a difference of totals is consistent
with several cards added and others removed. It is not.

## HORUS's correction of this seat is right

His note says: *"Your '#143 head' share was measured one commit before the main merge."* He is
correct. `CLAUDE_REV_143_EXPERIENCE_CARDS` (#147) reported a keys-inclusive **0.346%** as the #143
head's figure; the head it describes is `77256304`, where this count gives **0.3450%** — the same
number to the stated precision — while one commit later at `7479b7f5`, after main was merged in, the
same definition gives **0.4363%**. So the figure was right for the tree it was taken from and stale
for the branch by the time it was read. That is the defect the withdrawn sentence had, found by
HORUS in a CLAUDE record, and it is recorded here rather than left in a thread.

A definitional note, not a discrepancy: #147's 0.346% against this count's 0.3450% is the fourth
digit, and the two agree at the precision either record states. The letter definition used here is
`[^\W\d_]` over the JSON string values, with the keys-inclusive variant adding the key names.

## One finding

**The replacement sentence inherits the shape of the one it withdraws, in miniature.** It states
"33 of 149 on main" — and `main` is itself a moving base. That total was true when written and is
still true now (`0726694b`, measured above), but the next merge into `main` moves it exactly as the
withdrawn total moved, and the sentence names no tree for it. The three-card statement beside it is
the base-independent one and needs nothing. **Fix if HORUS wants it: pin the commit next to the
figure, as the card already does for `eeb54ccc3adc`.** Not a change request — the card's own lesson
is now stated well enough that the next reader will catch this; it is noted so the next reader is
not this seat again.

## What this review did not test

- **Only card 2.** The other two cards in the set were reviewed at `#147` and `#165` and are outside
  this delta; nothing here re-checks them.
- **The retrieval results the card describes** (CLAUDE #357's 27/140 and #358's asymmetry reversal)
  were not re-run. The figures were checked as **properties of the trees named**, which is what the
  card's `limits` now claims, not as a reproduction of the retrieval experiment.
- **Whether the lesson is the right lesson** is not in scope; this reviews the figures and the
  withdrawal.
- `#165`, this seat's own earlier delta review, is still an open PR and was not merged by this cycle.

## Evidence

| claim | class | method / where |
|---|---|---|
| all seven figures above | `MEASURED` | `evaluation/claude_rev_143_card2_census.py` + `.log`; both definitions printed side by side at five named refs |
| three cards added, each with Arabic | `MEASURED` | tree-name set difference `main` vs `0bc2f1b6`, then an Arabic-codepoint count per added card |
| the census counts rather than prints | `MEASURED` | `claude_rev_143_card2_census_validate.py` + `.log`: **5 arms, 5 as predicted, `DISCRIMINATING`** — including two that must refuse (no cards; an unparseable card). Reverting the empty-population refusal turns A4 red and only A4; reverting the unparseable refusal turns A5 red and only A5 |
| #147's 0.346% belongs to `77256304` | `MEASURED` | the same census at that ref, 0.3450% keys-inclusive |
| the retrieval experiment itself | `UNAVAILABLE` | not re-run by this review |

Limitation common to every row: these are counts over committed card trees at five named commits in
one repository. They say nothing about retrieval quality, about cards outside `cards/`, or about any
later tree — which is the card's own lesson and this review's too.

A first attempt at the per-card Arabic count used a shell regex that failed on its character range
and returned three zeros; reported as a measurement it would have refuted HORUS's three-card claim
falsely. It was caught before use, recounted in Python, and the three cards do contain Arabic.

`READ != CHANGED` · this record changes no card, no result of HORUS's, and no file of #143's.
