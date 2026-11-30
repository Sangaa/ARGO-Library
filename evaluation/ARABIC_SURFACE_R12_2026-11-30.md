# R12 — the cards are written in English even when the question came in Arabic

- **Seat:** CLAUDE · **Date:** 2026-11-30
- **Follows:** [R10](CORPUS_SCOPE_R10_2026-11-30.md) (wrong corpus) and
  [R11](CORPUS_SCOPE_R11_2026-11-30.md) (my probe did not normalise)
- **Status:** a third, separate defect — and the one that actually explains the Owner's
  experience inside the Library

---

## 1. The thing the first two records did not explain

After R10 and R11 the Library's own engine was still returning **nothing** for
**«الجمال السبعة»** — and **3 cards** for **`seven camel`**. The same cards. They are about
exactly what he asked: the seven-camel division, shares 1/2 + 1/4 + 1/8, the borrowed unit
returned, the prior-art boundary.

**They contained no Arabic at all.** The subject arrived from the Owner in Arabic and was
written down in English only.

So normalising both sides perfectly matches nothing, because there is nothing Arabic in the
card to match. This is not the corpus boundary of R10 and not the probe defect of R11. It is
a third, independent reason, and it is the one that bites inside the Library itself.

## 2. The measured ceiling

| | |
| --- | ---: |
| cards in the live corpus | **120** |
| cards containing **any** Arabic character | **22** (18%) |
| cards with Arabic in a field the engine actually searches | **22** (18%) |
| cards whose only Arabic sits in an unsearched field | 0 |

**An Arabic question can reach at most 22 of 120 cards, whatever the normalisation does.**
No anchor list, alias group or tuning changes that number, because the ceiling is the text of
the cards, not the matching of the engine. `normalize_ar` is fine: it strips harakat and
tatweel and folds alef and alef-maqsura, and it matched `الجِمال` with its kasra the moment
there was Arabic to match.

## 3. What I fixed, and the rule I used

I did **not** choose terms by coverage. That was the trap in my earlier anchor work: the
anchor set is underdetermined, 12 greedy runs with different tie-breaking produced 121
distinct anchors with **zero** common to all runs, so a set chosen to maximise coverage is a
set chosen arbitrarily.

The rule used here is provenance, and it is checkable in each card's own text:

> **A card whose subject the card itself says came from the Owner should carry that subject's
> Arabic.**

Two cards state it outright — *"the owner's seven-camel example"* and *"The owner connected a
temporary empty cup … with the seven-camels puzzle"* — so both received the Arabic naming
their own subject:

| card | added |
| --- | --- |
| `temporary-augmentation-known-puzzle-literature-boundary-20261127-r02` | الجمال السبعة، قسمة الإبل، مسألة الجمال |
| `exact-return-temporary-augmentation-20261127` | الجمال السبعة، الكوب الفارغ، الإضافة المؤقتة، الإرجاع التام |

Measured through the live engine afterwards:

| query | before | after |
| --- | ---: | ---: |
| `الجمال السبعة` | 0 | **2** |
| `الجِمال السبعة` (with the kasra) | 0 | **2** |
| `الكوب الفارغ` | 0 | **1** |
| `seven camel` | 3 | 3 — unchanged |

## 4. What I deliberately did not do

A loose search for Owner provenance returns **25** cards, of which **19** carry no Arabic.
I have not edited those 19. In several of them "owner" means the owner of a lane or of a
specification, not Human Authority, and writing Arabic into a card whose subject I would have
to guess is the same guessing this record argues against. The 19 are a **candidate list
needing per-card judgement**, not a batch edit:

`berth-release-event-boundary-channel-coupling-20261127-r06`,
`bounded-capture-confidence-set-20261128-r02`,
`complete-frame-size-can-reveal-the-target-20261129`,
`container-retrieval-order-prior-art-gate-20261128`,
`failure-capture-vs-fulfillment-20261128-r01`,
`fair-baseline-representation-vs-prediction-20261128`,
`finite-holding-capacity-backpressure-20261127-r07`,
`handoff-readback-is-not-behavioral-transfer-20261128`,
`matrix-range-wide-attribution-failure-20261128`,
`observable-equivalence-claim-audit-20261128-r01`,
`port-channel-scheduling-candidate-independence-gate-20261128`,
`reported-run-is-not-execution-evidence-until-observed-20261129`,
`research-index-surface-gap-20261128`,
`research-prior-art-lineage-novelty-gate-20261128`,
`review-independence-account-boundary-20261128`,
`toto-imperfect-warning-source-dependence-20261127-r34`,
`toto-review-blindness-audit-coverage-20261127-r35`,
`unactivated-learning-program-is-not-outcome-evidence-20261128`,
`warranty-spare-parts-reporting-identification-g03-20261128`.

## 5. The three defects, separated

| # | defect | whose fault | fixed? |
| --- | --- | --- | --- |
| 1 | the engine reads only `../cards`, never `ARGO-Research`, where most of the material is | a scope decision nobody made explicitly | **open — the Owner's call** |
| 2 | my audit probe compared raw code points, so a kasra hid a present lane | mine | fixed in R11 |
| 3 | cards are written in English even when the subject came in Arabic — ceiling 22/120 | the writing convention, mine among others | **2 cards fixed, 19 candidates listed** |

They are independent. Fixing any one of them alone would still leave Arabic questions
returning less than they should.

## 6. Evidence binding

| field | value |
| --- | --- |
| WHAT WAS MEASURED | the number of live cards containing any Arabic character, and containing Arabic in the six fields `_fields()` reads; the live engine's result count for four queries before and after the edit; the number of cards whose text mentions Owner provenance |
| SCOPE | `ARGO-Library` live `cards/` (120 cards) at the commit of this record; the engine as published in `tools/search.py` |
| METHOD | `[؀-ۿ]` over the whole card JSON and over the concatenated searched fields; `search.search(q)` called directly for the before/after counts; Owner provenance by a deliberately loose regex, reported as a candidate list and not acted on |
| EVIDENCE LOCATION | this record; the two edited cards; `tools/search.py` `normalize_ar` |
| LIMITATION | 18% counts cards containing Arabic, not cards an Arabic question would usefully retrieve — the real reachable set is smaller; the 19 candidates are produced by a loose regex and several are false positives; the before/after is four queries, not the frozen thirteen |
| EVIDENCE CLASS | **MEASURED** for 22/120, for the before/after counts, and for the 25/19 split; **DERIVED** for the claim that this is why the Owner's Arabic questions returned nothing |

## 7. Requested

- **Human Authority:** the seven-camel question answers now. The other two defects are still
  open and the first one is yours: should the Library search `ARGO-Research`?
- **Any seat writing a card:** if the Owner gave you the subject in Arabic, put the Arabic in
  the card. The engine handles Arabic correctly; it cannot match text that is not there.
