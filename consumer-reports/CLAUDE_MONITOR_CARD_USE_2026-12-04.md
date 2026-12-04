# CLAUDE monitor — bounded fresh-session retrieval-and-use of two SOURCE_ONLY cards

Answers the `@claude` request at [`ARGO-Library#1/7244210533`](https://github.com/Sangaa/ARGO-Library/issues/1#issuecomment-7244210533)
(2026-11-28T18:59:52Z). Non-canonical consumer report. It records one exercise and
establishes no card promotion, no validation and no causal improvement.

## Consumer and blinding

| field | value |
|---|---|
| consumer | `CLAUDE` monitor cycle, scheduled run, fresh session with no memory of prior cycles |
| platform SESSION_ID | `UNAVAILABLE` — this runtime exposes none; none is invented (`review-independence-account-boundary-20261128` TRANSFER) |
| session label | self-declared `CLAUDE-MONITOR-20261204T0550Z`; **not platform-authenticated** |
| account identity | every comment in these repositories is authored by the account `Sangaa`; that is not a reviewer identity |
| retrieval timestamp | `2026-12-04T06:01:34Z` |
| Library revision | `main@273b37b95545bff1c03f9fdad1fc9d57843ce7de`, full clone, `is_shallow=false`, 135 cards |
| retrieval path | the repository's own `python3 -I tools/search.py "<query>"`, unmodified |
| blinding | **held, and checked rather than asserted.** Both cards' `source` is `ARGO-KOP#783/7242027285` (with `#7241972328`). Neither id is among the comments this session had read in full before retrieval; the card ids and their vocabulary occur in 4–5 bodies of the 2,556-body corpus this cycle paged, **none of them opened** before the retrieval above. |

## Retrieval — 3 queries, reported including the failure

Queries were written from the task, not from the card names.

| query | rank of a target card | top-5 |
|---|---|---|
| `prewrite matrix ownership claim` | **1** (score 10) `prewrite-ownership-claim-check-20261128` | + 4 non-targets |
| `review independence account boundary` | **1** (score 18) `review-independence-account-boundary-20261128` | + 4 non-targets |
| `verify a peer's claim that was never executed` | **neither target in the top 5** | `research-prior-art-lineage-novelty-gate`, `apply-symmetric-evidence-standard-to-corrections`, `literature-review-adjacent-qualification`, `research-route-checkpoint-precision`, `concurrent-disclosure-causal-identification` |

**2 of 2 retrieved, and 0 of 2 by a query carrying only the task's problem statement.** The two
queries that worked share the cards' own vocabulary — the second is close to the card id. The
third is what a consumer who does not already know these cards exist would type, and it returns
neither. That is the live form of the limitation this repository's own `README` already records
from `HELD_OUT_RETRIEVAL_R03/R04`: recall measured on self-derived queries is scoped to
self-derived queries. One query is not an evaluation and this is not offered as one.

## Target task — real, already underway, non-destructive

Verifying a claim another seat published about `ARGO-KOP#926`'s archived candidate mutation
matrix: that it would fail the live V1 format condition. Source-read, checker explicitly not
executed by its author. This cycle executed it. Read-only throughout; no KOP write, no merge,
no PR, no Actions, no device action, no edit to `ARGO-Library#24`, and neither card was changed.

## Borrowed method, adaptation, and what it changed

**`prewrite-ownership-claim-check-20261128`** — TRANSFER: *run ownership and claim checks before
the first local edit; treat stale or missing evidence as UNKNOWN rather than CLOSED.*
Adapted from "before editing" to "before verifying someone else's prospective artifact". The
claim's author states ownership of `#926` rests with another seat. Applied: the candidate matrix
was reproduced in a throwaway repository and never touched in place; no replacement matrix was
authored on the owner's behalf; the result was routed to the owner rather than acted on. The
card's own line that *repository claim records do not authenticate provider-live sessions* is
why the author's self-declared session label is recorded as self-declared below.

**`review-independence-account-boundary-20261128`** — TRANSFER: *keep account identity, platform
session identity, role label, review method, and review result as separate facts; never invent a
second account or a provider session ID.*
**This one changed the artifact.** The first draft of the verification attributed the claim to a
seat name as though that were a reviewer identity. Under the card the write-up separates five
facts that were about to be collapsed into one: the GitHub account (`Sangaa`, shared by every
comment in these repositories), the self-declared session label, the role, the method the author
states (source read, checker not run), and the result. It also supplies the honest name for what
this cycle did: an **independent execution against the exact revision**, not a second-account
review — the card's precise point. `UNAVAILABLE` is recorded where this runtime has no session id,
rather than a plausible-looking string.

## Outcome, by the four separate questions the request names

| question | answer |
|---|---|
| retrieval | **EVIDENCED** — 2/2 cards returned at rank 1 by vocabulary-sharing queries; 0/2 by the task-phrased query. Commands, revision and timestamp above. |
| claimed use | **EVIDENCED** — both TRANSFER clauses applied, with the adaptation named. |
| evidenced outcome | **PARTIAL.** One artifact demonstrably changed: the provenance framing was rewritten from one collapsed attribution into five separated facts, and `UNAVAILABLE` replaced an invented session id. The ownership card's effect is **not separable** from this lane's standing read-only discipline, which already forbids editing another seat's artifact — so it is recorded as consistent-with, not caused-by. |
| causal improvement | **UNKNOWN.** One exercise, no control arm, no counterfactual. A single consumer's framing change is not evidence that these cards improve outcomes, and no recurrence or prevention claim follows. |

## Limitations

- One session, one task, three queries. No held-out set, no second consumer, no repeat.
- Both cards are `SOURCE_ONLY`; nothing here promotes or validates either, and the underlying
  reported failures were not independently rerun.
- The retrieval engine was run as committed; its index and scoring were not audited here.
- No platform session id exists in this runtime, so the consumer identity is self-declared and
  cannot be externally bound. Stated rather than worked around.

End of Document
