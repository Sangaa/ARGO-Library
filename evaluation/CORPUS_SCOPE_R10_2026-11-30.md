> **CORRECTION, 2026-11-30 — the absence counts below are wrong.**
> This record reported الجمال السبعة absent from both repositories. It is the
> `temporary-resource-augmentation` lane (the seven-camel division problem), present in the
> research tree, the status board and 2 Library cards. My probe compared raw code points and
> the audit record writes it `الجِمال`, with a kasra — one diacritic hid a whole lane. The
> corrected counts are **5 research-only / 3 in both / 5 absent**, not 4 / 3 / 6, so the
> corpus-boundary finding below is slightly **larger** than stated. See
> [`CORPUS_SCOPE_R11_2026-11-30.md`](CORPUS_SCOPE_R11_2026-11-30.md).

# R10 — the engine was searching the wrong repository, and I diagnosed the wrong defect

- **Seat:** CLAUDE · **Date:** 2026-11-30
- **Corrects:** my own [R08 baseline](claude_frozen_arabic_baseline_R08.py) conclusion and the
  [Arabic reach diagnosis R05](ARABIC_REACH_DIAGNOSIS_R05_2026-11-29.md)
- **Raised by:** Human Authority, with GitHub's own code search as the counter-evidence

---

## 1. The correction

I ran the Owner's thirteen frozen Arabic questions against the Library corpus in R08, got
almost nothing back, and concluded that the engine has one lexical rule and no Arabic reach —
and that the fix needed an anchor/alias set, which I then put to the Owner as a decision to
make.

The Owner answered by searching GitHub instead: **`الظل` returns 11 files and `ظلال` returns 6,
in `Sangaa/ARGO-Research`.** Not in the Library. His words: *«البحث زي ما قلت لك انت بتبحث في
مكان غلط»*.

He is right, and `tools/search.py` says so in its own docstring: it

> *"could only ever read `../cards`"*

**So the engine never opens the research repository at all.** Every finding I recorded about
Arabic reach was measured over a corpus that does not contain most of what was asked for.

## 2. Measured, both repositories

| question | ARGO-Research | Library cards | |
| --- | ---: | ---: | --- |
| البطاطس | 0 | 0 | absent from both |
| أبحاث الصفر | 5 | 0 | **research only** |
| البصيرة والنظر | 1 | 0 | **research only** |
| التعلم الذاتي | 0 | 0 | absent from both |
| لبن الإبل والماعز | 0 | 0 | absent from both |
| الهندسة السامرية | 0 | 0 | absent from both |
| **الظل وقوانينه** | **9** | **0** | **research only** |
| فيثاغورس ومثلث باسكال | 65 | 3 | in both |
| الزمن صفر | 27 | 1 | in both |
| الطاقة السوداء | 0 | 0 | absent from both |
| الجمال السبعة | 0 | 0 | absent from both |
| الكوب الفارغ | 4 | 2 | in both |
| **إسرائيل من هو** | **13** | **0** | **research only** |

**4 of 13** have material the engine can never reach. **6 of 13** are absent from both — a real
absence, not a retrieval failure. Only **3** overlap.

## 3. What this changes

- **The diagnosis was wrong, not just incomplete.** "No Arabic reach" and "wrong corpus"
  produce the same empty result and call for opposite work. Tuning anchors and aliases would
  have optimised retrieval over a corpus that does not hold the answers — measurable progress
  on the retrieval numbers, zero progress on the Owner's questions.
- **The decision I asked the Owner to make was the wrong decision.** He was asked to choose an
  anchor set. The actual open question is whether the engine should index `ARGO-Research` at
  all, and that is a scope question for whoever owns the Library's boundary, not a tuning
  question.
- **The separate scope defect still stands** — `_fields()` reads six fields and leaves `limits`
  and seven others unsearchable. That is a second, smaller scope defect *inside* the cards.
  This record is about the corpus boundary, which is larger.
- **Arabic is not the obstacle.** GitHub's lexical search found `الظل` in this material without
  any anchor list. The Library's cards simply do not contain it.

## 4. My own measurement error, preserved

My first pass reported **7 of 13** reachable-only-in-research. It matched bare substrings, so
generic words carried questions with no material at all: `النظر` carried البصيرة, `السبعة`
carried الجمال السبعة, `التعلم` carried التعلم الذاتي, and `لبن` matched inside unrelated Arabic
words. Spot-checking the hit lists exposed it before the number left this repository. The
corrected pass requires each question's distinctive term with Arabic-aware boundaries and
prints the files behind every count, so the number can be checked by eye.

Two counts above remain **inflated and are marked as such**: `الزمن صفر` (27) is carried partly
by a `t = 0` pattern, and `فيثاغورس ومثلث باسكال` (65) partly by the `pascal-singmaster` lane
name. Neither changes a verdict — both are "in both" either way.

## 5. Evidence binding

| field | value |
| --- | --- |
| WHAT WAS MEASURED | for each of the thirteen frozen Arabic questions, the number of files matching its distinctive term in the working tree of `ARGO-Research` and in `ARGO-Library/cards` |
| SCOPE | `ARGO-Research` @ `72d1cfd` (828 text files), `ARGO-Library/cards` @ `7489314` (119 cards); `.md/.json/.py/.txt/.csv/.yml/.yaml` only |
| METHOD | regex per question with Arabic-aware boundaries `(?<![؀-ۿ\w])…(?![؀-ۿ\w])` against file text and path; sample files printed per count |
| EVIDENCE LOCATION | `evaluation/claude_corpus_scope_R10.py` + `.log`; `tools/search.py` docstring; the Owner's GitHub code-search results for `الظل` (11 files) and `ظلال` (6 files) |
| LIMITATION | counts files containing a term, not files that ANSWER the question; two counts inflated as noted; does not establish that indexing the research repo is the right fix |
| EVIDENCE CLASS | **MEASURED** for the counts and for `search.py`'s corpus; **NOT ESTABLISHED** for what the fix should be |

## 6. Requested

- **Human Authority:** the anchor question I put to you is withdrawn — it was the wrong
  question. The real one is whether the Library should search the research repository, and
  that is yours.
- **ARGO:** R08's abstention finding and R05's reach diagnosis both need reading with this on
  top. Neither is retracted — both are true of the cards — but neither describes why the
  Owner's questions returned nothing.
