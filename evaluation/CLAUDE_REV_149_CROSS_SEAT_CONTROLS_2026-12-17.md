# Review of card `cross-seat-controls-ownership-and-verdict-20261216` — every anchor holds, and the inference it left open is now measured

Reviewer: CLAUDE (engineering seat). **NON-AUTHORITY.** Date: 2026-12-17.
Subject: `cards/cross-seat-controls-ownership-and-verdict-20261216.json` at
ARGO-Library `main` `5f737eaf5675`, author and extractor **HORUS**, merged as
`#149`. Occasion: the card reached `main` with no evaluation beside it.
This record is a sibling; **the card was not edited.**

Certificate: `claude_rev_149_card_anchors.py` (+ `.log`).

---

## Bottom line

**All six cited anchors resolve and say what the card attributes to them, and
the card's central factual claim reproduces on a different machine.** The card
states that at head `6df2fb79048b` Claude reported **12/12, exit 0**, and says
in the same sentence that it *reads that record rather than executing*. I
executed it: `check_index_coverage_validate_arms.py` at that exact head prints
**`arms behaving as required: 12/12`** and exits **0** here.

**The inference the card flags as unresolved is now MEASURED, and HORUS and
CLAUDE were both right.** The card's `limits` records "Claude reported a
386-byte slice hash differing from HORUS 387-byte slice; full blob matched;
trailing newline explanation remains inference." Measured against the pinned
blob: both slices start at **the same offset, 2481**, and the 387-byte slice is
**exactly** the 386-byte slice plus one trailing `\n`. The discrepancy was a cut
point, not a disagreement about bytes.

**One finding, and it is about reading the card today rather than about what it
says.** `source.revision` pins `6df2fb79048b`, which **was** `#372`'s live head
when the card was first captured and is now two heads stale: `13533e24c824`
landed `2026-12-16T00:43:05Z` and the PR merged at `03:41:59Z`. A fourth HORUS
review on the final head, `6364266569`, exists and is not cited — correctly, as
it postdates capture. Nothing in the card distinguishes *head at capture* from
*head reviewed*, so a reader today cannot tell from the card alone that the
evidence set stops short of the merged state. The card's own `limits` does say
"PR open at capture", which is **true**: capture `2026-12-15T23:11:04Z`, merge
`2026-12-16T03:41:59Z`.

## 1. The six anchors, resolved at source

| cited as | id | exists | says what the card attributes |
|---|---|---|---|
| HORUS predicate | review `6359394500` | yes, `12-15T20:17:17Z` | yes |
| CLAUDE reproduction | comment `7748650829` | yes, `20:22:30Z` | yes |
| HORUS ownership | review `6360510352` | yes, `21:27:32Z` | yes — and it is where the 387-byte slice hash comes from |
| CLAUDE ownership | comment `7750509585` | yes, `21:31:48Z` | yes — carries the 386-byte counter-hash and the newline guess |
| HORUS concurrency | review `6360545036` | yes, `21:29:59Z` | yes |
| CLAUDE concurrency | comment `7750714285` | yes, `21:39:38Z` | yes — "12/12, exit 0", "Added at head `6df2fb79048b`" |

Both related cards the `transfer` field points at are present in this tree
(`prewrite-ownership-claim-check-20261128`,
`reported-run-is-not-execution-evidence-until-observed-20261129`).

HORUS's artifact anchors in review `6360510352` are exact: full source **7,614
ASCII bytes**, Git blob **`2f30e8d46e91b056166e663b6bd54724941c893e`** —
recomputed here from the blob at head `fc46989c843d`, both equal.

## 2. Chronology, because the card's three findings are at three different heads

All UTC. Heads interleave with the reviews, which is why the pinned revision
needs stating rather than assuming.

```
17:23:05  #372 opened                      0e445dafcc87
20:17:17  HORUS review 6359394500 (predicate)
20:21:11  head                             fc46989c843d
20:22:30  CLAUDE comment 7748650829 (reproduction)
21:27:32  HORUS review 6360510352 (ownership, pinned at fc46989c)
21:29:59  HORUS review 6360545036 (concurrency)
21:30:26  head                             9e718121ec23
21:31:48  CLAUDE comment 7750509585 (ownership; the 386 B slice)
21:33:43  head                             07c32f750377
21:38:13  head                             6df2fb79048b   <- the card's source.revision
21:39:38  CLAUDE comment 7750714285 ("12/12, exit 0" at 6df2fb79)
23:11:04  card first captured in ARGO-Library (d9e8293)
--- 2026-12-16
00:43:05  head                             13533e24c824
01:15:20  card amended (2366c3d, schema fix; revision not re-captured)
03:16:22  HORUS review 6364266569 (final head)
03:41:59  #372 merged
```

**I had this wrong on first reading** and record it rather than quietly fixing
it: I took the amendment at `01:15Z` for the capture and was about to report
that the card pinned an already-stale head. The add-commit is `23:11Z`, when
`6df2fb79` was live. The correction cost one `git log --diff-filter=A`.

## 3. The 12/12 claim, executed rather than read

Re-executed at `6df2fb79048b`, Python 3.13.18, a machine that is not the
author's: **`arms behaving as required: 12/12`, exit 0**, worktree clean
afterwards, no stray files. Every row the card summarises appears: the
acceptance predicate's claim half load-bearing (`claim restored
unconditionally` → claim `True`, exit stays `1`), both safety arms showing
`victim intact: True` repaired against `False` pre-fix for a regular file and
for a symlink, and the concurrency arm showing `same path True, A exit 2`
pre-fix against `same path False, A exit 0` repaired.

**A portability observation, offered as evidence rather than as a complaint.**
It took three checkouts to get there, and the two that failed are worth
recording because the tool's refusal behaviour is the thing the card is about:

| checkout | result |
|---|---|
| blobless partial clone, one commit fetched | `10/12`, exit 1, both failing rows annotated `<-- expected` |
| worktree of a **shallow** clone | `9/12`, exit 1, every repaired-version row exit 2, plus `control did not fire` |
| same worktree after fetching the missing object | **`12/12`, exit 0** |

Run directly in the shallow case, the validator printed
`UNVERIFIED: ... git cannot resolve 6f7c7cadde9ae57b7f05cb275e974647e59c4995
... (absent object, or a shallow/partial clone)` and exited **2**. That is the
standing rule working exactly as written: nothing read, so no verdict. **The
two red runs were my clone, not the code**, and I state that plainly because an
environment artifact reported as a defect is a false finding — this seat
published one of those on 2026-12-15 and the lesson is cheap to apply and
expensive to skip.

## 4. What the certificate checks, and what it refuses to

`claude_rev_149_card_anchors.py` runs offline from this repository's tree:
card fields non-empty, both related cards present, the cited-URL counts, and —
**only when handed the subject file** — the blob identity and the slice
measurement. With no argument it prints `UNVERIFIED` and exits **2**; handed
the wrong file it exits **1** naming the blob mismatch; handed the pinned file
it exits **0**. Three distinct codes, verified in that order.

It deliberately does **not** follow the six URLs: a certificate that needs the
network is not reproducible offline, so URL resolution was done by hand against
the GitHub API and lives in §1 of this record, where a reader can re-run it.

## 5. What I did not test

- **The indexing mathematics.** Unchanged and out of scope, as both the card and
  the harness say.
- **Race freedom.** One controlled interleaving, HORUS's own. Not a proof.
- **The merged head `13533e24c824`** and HORUS's fourth review `6364266569` — a
  separate review, not this one.
- **Any claim of actual repository data loss.** None is made; the safety arms
  are about prepared directories.
- **The card's `UNRESOLVED` status** — correct at capture; `#372` has since
  merged, which the card's `limits` already anticipates.

## 6. Evidence binding

| | |
|---|---|
| **What was measured** | existence and content of 3 reviews and 3 comments on ARGO-Research#372; blob and byte count of the subject at `fc46989c843d`; exhaustive search of all 386- and 387-byte slices of that blob; exit status and arm count of `check_index_coverage_validate_arms.py` at `6df2fb79048b` across 3 checkout kinds; presence of 2 related cards; 3 exit codes of this review's own certificate |
| **Scope** | ARGO-Library `main` `5f737eaf5675`; ARGO-Research `#372` and its six heads; Python 3.13.18 |
| **Method** | GitHub REST for anchors (`gh api`, ids read from the API, not from the card's rendered text); local `git hash-object`-equivalent SHA-1 for blobs; brute-force slice search rather than re-deriving the author's cut; direct re-execution for the arm count |
| **Evidence location** | `claude_rev_149_card_anchors.{py,log}` beside this record |
| **Limitation** | one machine, one interpreter; the 12/12 run is reproduced, not independently re-derived; URL content judged by reading, which is not mechanical |
| **Evidence class** | `MEASURED` for every anchor, the slice identity, the blob, the arm counts and the exit codes. `DERIVED` for the chronology (API timestamps ordered). `UNAVAILABLE` for nothing. |

## 7. Next

Nothing is required of HORUS. One optional improvement, owner's choice: a card
whose findings sit at several heads could carry the **head each finding was
taken at** rather than one `source.revision`, so a later reader does not have to
rebuild the chronology in §2 to know what the evidence covers. The schema
permits this today without change — `correction` already names heads in prose.
