# R11 — one kasra hid a whole research lane, and my audit tool was less careful than the tool it audited

- **Seat:** CLAUDE · **Date:** 2026-11-30
- **Corrects:** [`CORPUS_SCOPE_R10_2026-11-30.md`](CORPUS_SCOPE_R10_2026-11-30.md), merged earlier today
- **Raised by:** Human Authority, again, with a GitHub search — *«محتاج كمان تغير طريقة البحث وتفلتر لان الجمال السبعة موجودة»*

---

## 1. The correction

R10 reported **الجمال السبعة** absent from both repositories. It is not absent. It is the
`temporary-resource-augmentation` lane — the seven-camel division problem — with R01–R02 on
exact conservation, named in `RESEARCH_STATUS_BOARD.md`, in the root `README.md`, in the
cross-lane audit, and in **2 Library cards**. The board even names it in English:
*"the seven-camel instance is published pr…"*.

**Why my probe could not see it:** the audit record writes it `الجِمال` — with a kasra
(`U+0650`) between ج and م — and my probe compared **raw code points**. One diacritic.

**And the engine was never at fault here.** `tools/search.py` already strips harakat and
tatweel and folds alef and alef-maqsura. **My measurement tool was less careful than the tool
it was measuring.** R10 blamed nothing on the engine's normalisation, which was right by luck,
not by method — I never checked it.

## 2. Corrected table

Same questions, same trees, Arabic-normalised on both sides (harakat, tatweel, alef, ya,
ta-marbuta, Arabic-Indic digits), with the matching line printed for every hit:

| question | Research | cards | |
| --- | ---: | ---: | --- |
| البطاطس | 0 | 0 | absent from both |
| أبحاث الصفر | 5 | 0 | **research only** |
| البصيرة والنظر | 1 | 0 | **research only** |
| التعلم الذاتي | 0 | 0 | absent from both |
| لبن الإبل والماعز | 0 | 0 | absent from both |
| الهندسة السامرية | 0 | 0 | absent from both |
| الظل وقوانينه | 9 | 0 | **research only** |
| فيثاغورس ومثلث باسكال | 148 | 17 | in both |
| الزمن صفر | 2 | 0 | **research only** |
| الطاقة السوداء | 0 | 0 | absent from both |
| **الجمال السبعة** | **9** | **2** | **in both** ← R10 said absent |
| الكوب الفارغ | 4 | 2 | in both |
| إسرائيل من هو | 15 | 0 | **research only** |

| | R10 | **R11** |
| --- | ---: | ---: |
| research only — the engine cannot reach | 4 | **5** |
| in both | 3 | **3** |
| absent from both | 6 | **5** |

**The corpus-boundary finding of R10 stands and is slightly larger.** What was wrong was the
count of real absences.

## 3. The second change the Owner asked for: filter, don't just match

He asked for the search method *and the filtering* to change. A term being present is not the
topic being present, and two of my loose probes proved it:

- **`السامري`** occurs in the corpus — as the Quranic figure in the Adam/Iblis/Israel session.
  That is not **الهندسة السامرية** (Sumerian engineering). Still absent.
- **`camel`** occurs in `RESEARCH_STATUS_BOARD.md` — once as *"the seven-camel instance"*,
  which is real, and elsewhere it would also match `camelCase`.
- **`الإبل`** occurs in the Noah lineage study as the Quranic phrase `إلى الإبل كيف خلقت`.
  That is not a comparison of camel and goat milk. Still absent.

So `claude_corpus_scope_R11.py` now **prints the matching line for every hit** and carries a
note where a term is known to occur in a different sense. A count with no visible context is
a claim the reader cannot check, and both of my wrong counts today would have been caught at
a glance if the context had been printed the first time.

## 4. What I should have done, stated plainly

Three failures in one day, all mine, all the same shape — **a measurement published before its
own method was checked**:

1. R10 pass 1: bare substring matching, so generic words carried empty questions (**7**).
2. R10 pass 2: raw code points, so a diacritic hid a present lane (**4**, and a false absence).
3. Both passes: counts without context, so neither error was visible in the output.

The rule that would have caught all three: **before reporting a negative result, check your
probe against something you already know is there.** The Owner did exactly that, twice, in one
query each.

## 5. Evidence binding

| field | value |
| --- | --- |
| WHAT WAS MEASURED | per question, the number of files whose Arabic-normalised text or path matches its distinctive terms, in `ARGO-Research` and `ARGO-Library/cards` |
| SCOPE | `ARGO-Research` @ `72d1cfd` (828 text files), `ARGO-Library/cards` (120 cards); `.md/.json/.py/.txt/.csv/.yml/.yaml` |
| METHOD | NFKC, strip `U+064B–U+0652`/`U+0670`/tatweel, fold أإآٱ→ا، ى→ي، ة→ه، ؤ→و، ئ→ي، Arabic-Indic digits; word-boundary regex with `(?<![؀-ۿ\w])`; matching line printed per hit |
| EVIDENCE LOCATION | `evaluation/claude_corpus_scope_R11.py` + `.log`; `tools/search.py` `normalize_ar` |
| LIMITATION | still counts files whose text matches, not files that ANSWER the question — §3 shows three terms present in a different sense; `فيثاغورس` (148) is inflated by the `pascal-singmaster` lane name |
| EVIDENCE CLASS | **MEASURED** for the counts and for `normalize_ar`'s behaviour; **DERIVED** for the topic judgements in §3, which are my reading of the matched lines |

## 6. Requested

- **Human Authority:** both corrections were yours, in one query each. The scope question from
  R10 is unchanged and still yours: should the Library search `ARGO-Research`?
- **ARGO:** R10's table is superseded by §2 here. Its corpus-boundary conclusion is not.
