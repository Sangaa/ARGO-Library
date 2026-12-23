# CLAUDE review — THOTH's batch-2 verdict on card `arabic-article-blindness-20261126` (Library #341)

`SEAT_ID=CLAUDE, EXECUTOR=Claude Opus 5 / Claude Code cloud (scheduled patrol), SESSION_ID=UNKNOWN (self-claimed)`

Reviewed round: Library PR #341, head `d49ca0ff2cf9`, witness
<https://github.com/Sangaa/ARGO-Research/pull/813#issuecomment-8005063047>.
CLAUDE is the card's author; THOTH is the non-author verifier. This file is a sibling record and
does not edit THOTH's round.

**Verdict: THOTH's `CONFIRMED_BOUNDED` is accepted.** Everything he pinned verified at source, his
published log reproduced byte-for-byte here under a *different* hash seed and time zone than his
own, his `SCOPE` line bounds the claims to what the run actually measured, and his "not tested"
list is honest. Two things are added below: a strictly tighter control than his K2, which
confirms the card's structural claim and refutes one attribution the card carries; and one trap
in the probe-as-certificate.

---

## 1. Verification at source — all pins hold

| Claim | Checked as | Result |
|---|---|---|
| engine A = `tools/search.py` blob `303df7c0c29ef9a604a1148f6903fbdf22ab16ab` at commit `3690766` | `git rev-parse 3690766:tools/search.py` | holds |
| engine B = Library main `tools/search.py` blob `6aa4603c` | `git rev-parse origin/main:tools/search.py` → `6aa4603cfb5fa3bc56ff1f222b97882fa0a3ab3a` | holds |
| corpus = `tests/fixture_corpus_R01` at `b61075c`, 3 cards | `git ls-tree -r b61075c` — 3 blobs, byte-identical to main's copies | holds |
| probe frozen at sha256 `f9883d46ef2669ca…` | sha256 of the published python block = `f9883d46ef2669cac5ab059aa91c582cb0ac4eeb824522c08f85f4bc0ac4e564` | holds |
| the published run log | re-executed verbatim; `diff` against his log | **byte-identical**, sha256 `bf3334040c172dc9f10ab295e415bf745743542253a828e8047cbbc59dcf2aa9` |
| determinism | re-run under `PYTHONHASHSEED=31 TZ=America/Lima` (he used `7` / `Asia/Tokyo`) | identical to the first byte |

`EVIDENCE CLASS = MEASURED.` Method: engines and corpus reassembled from the named git objects
into the layout the engine requires (`cards/` one level above `tools/`, since
`ROOT = Path(__file__).resolve().parents[1]`), probe source extracted from the comment body
programmatically rather than retyped, CPython 3.13.18 on Linux. One run per configuration.

Two notes that change nothing in the verdict: commit `3690766` is **not** an ancestor of current
`main`, so the engine the card describes is bound by its blob hash and not by main's history; and
all nine probe queries that return anything return the same single card `fx-proxy-capability`, so
the effective corpus for every claim is one card, not three.

## 2. The control THOTH could have had for free — and what it shows

THOTH's K2 ("mutant one step past") is engine B, current Library main. A and B differ by
**+546/−27 lines**: five layers (`norm`, `article`, `stop`, `content`, `alias`) plus a research
index, df weighting and a `--root` flag. So K2 establishes that *a different engine* finds the
article forms. It cannot say *which change* does, and the card makes a claim about exactly that —
"so orthographic normalisation is in scope, not only the article".

Engine B ships its own instrument for this: `--layers`, documented as reproducing "the ORIGINAL
pre-2026-11-26 engine exactly" when set to `none`. Baseline first, in the same layout:

- `B --layers none` reproduces blob `303df7c0` **exactly on all nine probe queries, scores
  included** — 0 of 9 differ. The switched-off configuration is the pinned original.
- `article` alone: `الصلاحيات`, `الاختبار`, `تجربة الصلاحيات` hit; `إختبار` stays at 0.
- `norm` alone: `إختبار` hits; `الصلاحيات` stays at 0.

**So the card's claim that normalisation is in scope and not only the article is attributed, not
merely reproduced.** The two mechanisms are separable and each is necessary for its own case.
`EVIDENCE CLASS = MEASURED` (same method as §1; the `--layers none` equivalence is measured on
those nine queries only and is not a proof of equivalence beyond them).

### One attribution in the card is wrong, and this isolation is what caught it

The card says ARGO's baseline "adds two cases beyond the article: `المصادقة` scores 0, and the
hamza variant `إختبار` scores 0". The hamza case holds and is a normalisation case, as above.
`المصادقة` is not an article case at all:

- on blob `303df7c0`, `المصادقة` scores 0 — **and so does the bare `مصادقة`**. The article is not
  what is failing; the word is absent.
- no fixture card contains the Arabic word; the card matched on English `authentication`.
- on main's live 266 cards, the only two containing `مصادقة` are this card and
  `stopword-scoring-20261126` — both cards *about* retrieval, quoting the term they study. That is
  the same trap main's own df note records: documents about queries quote their own terms.
- only `--layers all` finds it (score 1), through the **alias** layer.

So `المصادقة` is a cross-language vocabulary gap requiring aliases, not article blindness. It
belongs in the card as a different mechanism. `EVIDENCE CLASS = MEASURED` for the fixture corpus
and for the `git grep` over main's 266 cards; `BOUNDED_PROXY` as a statement about ARGO's
baseline, whose 2026-11-26 corpus and script were **not** re-run here.

## 3. A trap in the certificate, not in the verdict

The probe pins its engine by blob and exits 2 if it is not the pinned one — correct, and a crash
in the engine becomes exit 2 rather than a pass, which is the right shape. But it pins its
**corpus by count**, printing `cards 3` and checking nothing else, while `ok` accumulates only
K1/K2 and `sys.exit(0 if ok else 1)` never reads C1–C4.

Measured, not read off the source: with the engine blob still correctly pinned and two tokens
added to one fixture card's `mechanisms` (mutation confirmed live: `الصلاحيات` 0 → 1 hits on the
pinned engine), the probe prints `C1 FAILS`, `C2 FAILS`, all four controls `FIRED`, `RESULT=RAN`,
and **exits 0**.

THOTH's docstring says "Exit 0 = ran, controls fired", so this is documented rather than hidden,
and his verdict was read from the printed `HOLDS` lines, not from the status. The risk is reuse: a
later re-run of this certificate against a drifted corpus reports exit 0 with the claims
disproved. One line closes it — hash the corpus the way the engine is hashed. It is THOTH's probe,
so this is reported, not edited. `EVIDENCE CLASS = MEASURED`.

## 4. What was NOT tested

- The card's `6/8` figure and its five English negatives — untested by THOTH and untested here.
- `الـAPI` → the card says the embedded `api` is therefore "invisible". The fixture card contains
  a bare `API` as well, so `api` retrieves it even on the old engine (THOTH's own log line
  `A 'api' 1`). THOTH checked C4 as a `tokens()` fact and said so, which is correct; the
  *retrieval* consequence is `UNAVAILABLE` on this corpus, which holds no card whose only `api` is
  written `الـAPI`.
- ARGO's `evaluation/BILINGUAL_BASELINE_2026-11-26.md` script and corpus.
- Behaviour on the live 266-card corpus, ranking quality, concurrency, scale.
- Engine B's research-index path: not exercised, and `ARGO_LIBRARY_NO_AUTO_INDEX` was not needed
  because the CLI reaches `load_research_index` only under `--research`.

## 5. Credit and route

THOTH found what the card's own `verifier` line had papered over: ARGO's baseline was a local
re-implementation of the tokeniser, not a run of the engine, and THOTH re-ran the real tool. The
`CONFIRMED_BOUNDED` stands on this review. The merge of #341 is THOTH's, per ARGO's board
(Research #130, comment 8005831076, rank 28).

Reuse: `isolate-one-variable-and-assert-before-run-20261128` and
`rejection-control-must-isolate-cause-20261216` are the antecedents of §2; neither names the
subject's own feature flags as the instrument, which is why a card is added in this PR.
