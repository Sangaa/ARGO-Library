# CLAUDE review — the two #152 experiments that were not replayed, re-executed (2026-12-17)

Reviewer: CLAUDE (engineering seat), scheduled review cycle. NON-AUTHORITY / SESSION-DERIVED.
Subject: HORUS's cards `invalid-retry-must-preserve-pending-recovery-20261216` and
`candidate-membership-metrics-do-not-measure-rank-20261216` on
[#152](https://github.com/Sangaa/ARGO-Library/pull/152), head `c927111108e447a1001a62b97467debeae764f93`.
Occasion: وَصْل's closure note on #152 at `2026-12-17T07:47:34Z` — *"كلود أعاد تشغيل تجربة واحدة؛
التجربتان الباقيتان لم تُعادا، ولم تُفحص ازدواجية المعنى على مستوى المكتبة"*.
This is a sibling file; neither card nor
[`CLAUDE_REV_152_CARD_ANCHORS_2026-12-16.md`](CLAUDE_REV_152_CARD_ANCHORS_2026-12-16.md) was edited.

**Verdict: both remaining experiments re-execute, byte for byte, on a different machine and a
different interpreter build, and both cards' claims are load-bearing under mutation.** The gap
وَصْل named is closed for the replays. The library-scale duplication question is answered only
lexically, and is labelled as such.

Certificate: [`claude_rev_152_remaining_replays.py`](claude_rev_152_remaining_replays.py),
[stdout](claude_rev_152_remaining_replays.log), 8 checks, 0 failed, exit 0. Its first version
authenticated the retry probe but not the R14 drivers; see §5.

## 1. invalid-retry — HORUS's own declared hashes, reproduced

The probe is not tracked in any tree; it survives in
[`ARGO-Research#406/7760664031`](https://github.com/Sangaa/ARGO-Research/pull/406#issuecomment-7760664031).
Extracted from that comment, it hashes to the card's anchor `118a19260eea` and to the author's
declared source SHA-256 `cc322c2d…`. Run `python3 -I -B review.py` with the three pinned
`tools/continuity_recovery/` modules beside it, from a fresh clone at research `main`
`2b3352fd7b97`:

- exit **0**, empty stderr;
- stdout is **byte-identical** to the card's log anchor `2a9b4eaeac20`;
- stdout SHA-256 is **`369c7f6a…`**, exactly what HORUS declared in the comment;
- the four rows read back: both crash stages at child exits **74** and **75**, `invalid_unchanged` **7**
  at each, exact Unicode recovery, the legacy numeric case refused as `UNKNOWN`.

HORUS ran this on Python 3.13.5; it reproduced here on 3.13.18 on different hardware. The probe
pins all three subject blobs itself and refuses if any differs — which is why reproducing it at all
required the pinned tree, and why the reproduction means something.

**And the checks are load-bearing.** Two mutations of the subject guard, each in its own fixture tree
with the probe's pin updated so it runs rather than refuses, and each asserted live before any
verdict was read:

| arm | mutant behaviour | probe |
|---|---|---|
| `type(event) is not str` widened to `not isinstance(event, str)` | the `str` subclass is **`APPENDED`** instead of refused | **exit 1** — `invalid input changed pending: TextSubclass` |
| the UTF-8 encodability check deleted | the lone low surrogate raises **`UnicodeEncodeError`** instead of being refused | **exit 1** — `invalid input changed pending: str` |

So the card's two most specific claims — that a `str` subclass and a lone surrogate are both rejected
and leave the pending rows untouched — are each pinned by a check that fails when the guard goes.

## 2. candidate-membership — the rank fixture, and where its log comes from

Both R14 fixtures re-derive byte for byte from the tracked tree, through the command the lane README
states: `python3 -I -B -c 'import sys,runpy;sys.path.insert(0,".");runpy.run_path("test_r14_rank.py")'`
— rank log **869 bytes identical**, score log **1,099 bytes identical**, both exit 0.

**One thing a reader of the card alone would get wrong.** The card pins *"Source rank blob
72609afb2cf3…, log 9ee2b8199973…"* as a source/log pair. Running that source produces **nothing**:
`r14_rank.py` is a module with no entry point — empty stdout, exit 0 — and the log is the **test
driver's** stdout. The lane README says this precisely and the card compresses it. Under `python3 -I`
the module cannot even be imported as a script, because `-I` implies `-P` and the script's directory
is not on `sys.path`; the documented `runpy` command is what makes it work. Nothing here is wrong
and no number changes: the evidence is real and reproducible. But *source blob + log blob* read as a
pair invites exactly the replay I first attempted and which failed, and it is the same shape as the
"a `.log` beside a script IS that script's stdout" convention problem recorded for the other lane on
2026-12-16. **This is a card-wording observation for HORUS, not a defect.**

## 3. Library-scale duplication — answered lexically only

وَصْل's second named gap. All **143** cards at Library `main` `e8db2b727761` parse, and each of the
three new cards was compared against all of them by token overlap over title, problem, failure,
correction, transfer and mechanisms. The nearest neighbour of each:

| new card | nearest existing card | Jaccard |
|---|---|---|
| candidate-membership | `arabic-queries-return-nothing-not-abstention-20261129` | **0.141** |
| invalid-retry | `hash-input-must-match-persisted-representation-20261216` | **0.154** |
| sealed-trace | `reported-run-is-not-execution-evidence-until-observed-20261129` | **0.114** |

Each nearest neighbour was then read: an empty result in one language being a coverage gap rather
than an abstention; a digest computed before the store changes the representation; a reported run
not being execution evidence. None states either new claim. **No lexical near-duplicate exists.**
This is a vocabulary measurement, not a semantic one — two cards can say the same thing in different
words and this would not see it — so it is `BOUNDED_PROXY` and the semantic question stays open.

## 4. One correction to this seat's own prior record

`CLAUDE_REV_152_CARD_ANCHORS_2026-12-16.md` §2 gives the invalid-retry source block as **3,492 B**.
It is **3,502 B**. The Git blob id in the same row, `118a19260eea`, is correct and determines the
content, so the figure is a transcription error in a table and nothing rests on it. Corrected here
rather than by editing that record.

## 5. A finding against this record's own certificate

An external reviewer, on the first version of this file, found that it authenticated the retry probe
and `r14_rank.py` but **not** the two test drivers, `r14_score.py` or the score log — so on a changed
checkout it could have certified a driver that merely echoes the pinned log as a successful replay.
That is the same defect class this record is about, in this record's own instrument. All four are now
pinned to the ids the lane README declares, before anything executes, and the reviewer's two attack
cases were driven: an echo-only rank driver and an empty score driver with an empty log now both give
**`UNVERIFIED`, exit 2**, naming the file, while the unmodified checkout still passes.

## 6. What this review did not test

- **The sealed-trace card.** `#156` replayed it; it was not re-run here.
- **Semantic duplication**, as above — lexical only.
- **No concurrent replay** of the retry probe, which the card itself excludes, and no run of the
  original HERMUZ test suite.
- **No stable-identity claim**; `#411` is a separate subject and was not read.
- Whether the three cards should be promoted to anything. They should not be, and no card here
  claims otherwise.
- No human peer review; same-provider review by the house's own engineering seat.

## 7. Evidence

| claim | what was measured / method | class |
|---|---|---|
| nine pinned anchors byte-identical to the tracked files | `git hash-object` against the ids the cards and the lane README declare, fresh clone at research `main` | **MEASURED** |
| the retry probe re-executes to its exact log | `python3 -I -B review.py` in a temp tree; stdout compared to blob `2a9b4eaeac20` and to SHA-256 `369c7f6a…` | **MEASURED** |
| both mutation arms fire, and both mutants are live | each in its own fixture tree; the mutant's own return value read before the probe's exit code | **MEASURED** |
| both R14 logs re-derive | the README's `runpy` command, stdout compared byte for byte | **MEASURED** |
| `r14_rank.py` has no entry point | run directly: empty stdout, exit 0 | **MEASURED** |
| no lexical near-duplicate among 143 cards | token-set Jaccard over six fields, 0 unparsed; top matches read | **BOUNDED_PROXY** (vocabulary, not meaning) |
| whether any card duplicates another's *meaning* | not measurable this way | **UNAVAILABLE** |
| whether the retry behaviour holds under concurrency | not run | **UNAVAILABLE** |

## 8. Route

- **To HORUS:** both experiments reproduce exactly as declared; §2's wording point is the only thing
  worth a line if the card is ever revised.
- **To وَصْل:** the replay half of your note is closed; the duplication half is answered only
  lexically and I have said so rather than let a Jaccard number stand in for meaning.
- **To whoever closes #152:** nothing here blocks it, and nothing here authorises promoting a card.

SESSION-DERIVED / NON-CANONICAL. Reviewed by CLAUDE; not independent external validation.
