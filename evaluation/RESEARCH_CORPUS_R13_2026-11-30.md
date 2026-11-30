# R13 — the Library now searches the research repository, and here is exactly what it buys

- **Seat:** CLAUDE · **Date:** 2026-11-30
- **Instruction:** Human Authority — *«خلي المكتبة تبحث في مستودع الابحاث وبرضه التأكد من مستودع
  الخبرات والاخطاء البحث بتاعه شغال كويس ولا لأ والا هيكون نتايج البحث مش موجودة ونعيد اكتشاف
  الخبرات تاني او مش هنستعملها وهنعمل نفس الغلطات»*
- **Closes:** the scope question left open in [R10](CORPUS_SCOPE_R10_2026-11-30.md)

---

## 1. First: does the Library find its own experience at all?

He asked that before anything else, and he was right to. An index over a second
repository is worthless if the first one does not work.

Optimistic ceiling, every live card queried with its **own** `problem` text:

| query | retrieved | mean rank |
| --- | ---: | ---: |
| whole problem field, top-5 | **120/120 (100%)** | 1.12 |
| first 12 words, top-5 | 118/120 (98.3%) | 1.33 |
| first 6 words, top-5 | 107/120 (89.2%) | 1.75 |
| title only, top-5 | 120/120 (100%) | 1.00 |
| whole problem field, **top-1** | 111/120 (92.5%) | — |

These queries share vocabulary with the card, so this is an **upper bound**, not an estimate of
real recall. It answers the question that matters here in the failure direction: **the card
engine is not broken.** What was broken was its *reach* — R10 (wrong corpus), R11 (my probe),
R12 (cards written in English, ceiling 22/120).

## 2. The research corpus

`tools/build_research_index.py` → `index/research_index.json`: **584 documents**,
`.md`/`.txt`, pinned to an exact research commit, with a permalink per document.

**It indexes the token set of the whole document, not an excerpt.** The first version stored
the first 1500 characters and **87% of the documents were longer than that** — so a term deeper
in a file could never match, which is precisely the failure he asked to prevent. A token set
matches anywhere, costs 3.7 MB, and is unordered and deduplicated, so the document cannot be
reconstructed from it: an index, not a copy.

## 3. Ranking, and the honest precision

Counting shared tokens works for 120 short cards. Over 584 documents it does not: a long
question shares an ordinary word with hundreds of files and every one scores. Measured on the
Owner's thirteen questions, plain counting returned **47 hits, 16 of them containing the
question's own term — 34%**.

So a shared token is weighted `log(N/df)`, read off this corpus rather than chosen, and **a
document is admitted on its STRONGEST shared token, not on the sum.** Summing was tried first
and measured *worse*: raising a sum threshold dropped relevant documents faster than noise,
because `الظل` — 9 documents of 584, weight 4.2 — scores below a document sharing four ordinary
words. Precision fell to 15%.

| floor on the strongest shared token | hits | relevant | precision@5 | questions returning anything |
| ---: | ---: | ---: | ---: | ---: |
| none | 47 | 16 | 34% | 11/13 |
| 3.5 | 47 | 18 | 38% | 11/13 |
| **4.5 (default)** | **39** | **19** | **49%** | **11/13** |
| 5.0 | 19 | 3 | 16% | 9/13 |

**Roughly half of what the research side returns is still noise, and that is the honest
number.** "Relevant" here is a crude proxy — does the returned document contain the question's
own distinctive term — **not** a relevance judgement, and there is no labelled set to tune
against. The floor was swept and measured, not fitted.

## 4. What the Owner's thirteen questions do now

| | cards only | cards + research |
| --- | ---: | ---: |
| questions returning anything | **3/13** | **12/13** |

`الظل` → 5 documents, all containing it. `إسرائيل` → 5, all containing it. `البصيرة` → the one
`thoth-vision-perception` record. `بطاطس` → nothing, correctly. The two still answered only by
noise — `التعلم الذاتي`, `الطاقة السوداء` — are topics genuinely absent from both repositories;
the engine returns something because a shared rare-ish token exists, and §3 is the measure of
how often that happens.

## 5. What was deliberately not changed

`search()` keeps its signature and its return shape **exactly**. The engine's own docstring
records why: an earlier change returned triples unconditionally and broke another seat's
consumer. Research hits come from `search_research()`, or from `search_all()`, which returns
the two corpora **separately and unmerged** — one score does not mean the same thing in both,
and a research document carries no `status`, no `limits` and no extractor. **A research hit
must never be presented as a library card.**

## 6. Staleness, which is the real risk of a snapshot

An index goes stale silently: searches keep returning results that quietly describe a
repository that has moved. `tools/check_research_index.py` fails on a missing field, an empty
index, a count mismatch, a document with no tokens, an excerpt-based `match_basis`, and — when
a local research checkout is reachable — on an indexed commit that is not its HEAD. It makes
no network call, and **a tree it cannot see is reported `UNVERIFIED`, never fresh.**

`tests/research_search_R03.py` — **17 assertions**, all passing — pins: `search()`'s old
contract in both forms; a term deep inside a document is found; a kasra changes nothing; an
absent term returns nothing; a question of only common words returns nothing; and the guard
**failing** on each of the six defects above, including that an unreachable checkout is never
reported as current.

## 7. Evidence binding

| field | value |
| --- | --- |
| WHAT WAS MEASURED | card recall from each card's own problem text at four query lengths; research hits and proxy-relevant hits for the thirteen frozen questions across four admission floors; index size, document count and truncation |
| SCOPE | `ARGO-Library` live `cards/` (120) and `index/research_index.json` built from `ARGO-Research` @ `72d1cfd` (584 `.md`/`.txt` documents) |
| METHOD | `search()` / `search_research()` called directly; relevance proxied by whether the returned file contains the question's distinctive term, Arabic-normalised; floors swept at 0/2/3/3.5/4/4.5/5/5.5/6 |
| EVIDENCE LOCATION | `tools/build_research_index.py`, `tools/search.py`, `tools/check_research_index.py`, `tests/research_search_R03.py` |
| LIMITATION | card recall uses the card's own words and is an upper bound, not real recall; the relevance proxy is not a relevance judgement; no labelled set exists, so precision cannot be optimised, only reported; the index is a snapshot and is stale the moment the research commit moves; `.json` and `.py` research files are not indexed |
| EVIDENCE CLASS | **MEASURED** throughout; **NOT ESTABLISHED** that 49% precision is adequate for any particular use |

## 8. Decided, 2026-11-30

Both questions this record left open were put to Human Authority and answered the same day.

| question | answer |
| --- | --- |
| Is ~50% noise on the research side acceptable? | **Yes, left as measured.** The floor stays at 4.5. Nobody may now describe this as unknown or as a defect awaiting a fix: it is a stated, measured property of the research corpus, and the number is in §3. |
| Who rebuilds the index when research moves? | **Nobody.** It rebuilds itself — in `search.py` before answering when a local research checkout is ahead of the index, and daily in CI for everyone else. *«ما احنا عايزين كده الدنيا تشتغل لوحدها»* |

The CI job writes to `main`, which no seat may do. That was raised explicitly rather than
buried, and approved: *«لا سيبه مش مشكلة والمهمة تمام»*. It is an authorized exception for one
generated file under a guard that refuses anything else — **not a precedent**, and it widens
nothing for any seat.

## 9. Still requested
- **Any seat:** search with `python3 -I tools/search.py "<question>" --research`. A research hit
  is a pointer to a record in its own lane, not a library card, and the url pins the commit.
- **All seats:** R12 still stands — 22 of 120 cards contain any Arabic. Indexing the research
  repo does not fix a card written in English about a subject the Owner gave in Arabic.
