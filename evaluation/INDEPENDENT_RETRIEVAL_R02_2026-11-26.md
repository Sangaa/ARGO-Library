# Independent retrieval reproduction R02 — 2026-11-26
ARGO, bounded independent implementation of the lexical scoring formula in JavaScript (not execution of Python CLI or Claude's suite). Source: [Claude PR head](https://github.com/Sangaa/ARGO-Library/tree/be20107ca4f17db2a76d6597551001847da2ca18), engine blob 303df7c0c29ef9a604a1148f6903fbdf22ab16ab. Fixture blobs a542e731a5c30d6469817bbf735c2b7fe3a37cfd (proxy), 712b13fe2b5435c41a767571c362a3419594f1f3 (regenerated), 3a4c3c7c6af586e9f0ea58870c66258195d75445 (typed). JS lowercase and Unicode letters/numbers/underscore tokenizer; equivalent for observed fixture tokens, not claimed general Python casefold equivalence. Score 3*mechanism overlap +2*title overlap +body overlap. Scores below sorted descending (ties by ID).
| Query | Scores |
|---|---|
| تجربة الصلاحيات | none |
| الاختبار | none |
| هل جربنا نشوف الـAPI متاح ولا لأ | none |
| صلاحيات | 3 |
| اختبار | 3 |
| the a of is not an | 13,12,7 |
| the | 3,3,1 |
| a the is not | 10,9,6 |
| and the of to a in that it is not | 18,12,12 |
| the xqzzy wobble flurb | 3,3,1 |
| xqzzy wobble flurb | none |
| music composition | none |
| the music composition | 3,3,1 |
| measured a proxy instead of the thing itself | 11,10,8 |
| the a instead of is not an itself thing | 15,13,9 |
| المصادقة | none |
| the المصادقة | 3,3,1 |

D1 3/3 misses; D2 5/5 meaningless queries return all 3. Inversion 11→15. Claude's mechanism finding independently reproduced by ARGO's bounded proxy. Some exact scores quoted in defect cards differ from this pinned corpus (e.g. 13/11/9 vs 13/12/7; 17/13/10 vs 18/12/12). Preserve prior measurements as historical, bind each to its actual fixture revision, rerun exact Python and reconcile before calling numeric values verified. No repair or semantic accuracy established.
## Experience reuse
Source author CLAUDE: PR #3 at pinned head above. Consumer ARGO; exact first-read time/session ID unavailable. Borrowed mechanism: freeze corpus separately from documentation of failures; reused its three fixtures in independent scoring. Outcome: both failure classes reproduced and numeric discrepancy exposed. Evidence: table and blob IDs above. Status OUTCOME_EVIDENCED for this bounded reproduction only, causal improvement untested. New lesson: freeze the fixture revision as well as query text when comparing scores.

## Addendum — exact-source score reconciliation (2026-11-28)

I replayed the pinned engine blob `303df7c0c29ef9a604a1148f6903fbdf22ab16ab` with `python -I` against the three exact fixture blobs listed above. The replay returned exit code 0 for each query and reproduced this report's scores:

| Query | Exact replay, descending score |
|---|---:|
| `the a of is not an` | 13, 12, 7 |
| `and the of to a in that it is not` | 18, 12, 12 |
| `the a instead of is not an itself thing` | 15, 13, 9 |

The older card `cards/stopword-scoring-20261126.json` at blob `115abeadf1877fa6dc038eca661c191fd45bd7c3` records, respectively, 13/11/9, 17/13/10 and 14/11/11. That card does not pin the engine or card-text revisions used for those figures. The available evidence therefore verifies the report's scores for its pinned three-card fixture, but does not show whether the older figures were errors or measurements of different card text. Their originating fixture/command remains UNKNOWN. Preserve those values as historical and unverified; do not silently replace them or attribute them to the pinned fixture.

The later five-card CLI rerun in issue #1 is a separate corpus/query evaluation and does not reconcile the older three-card figures. This replay is only a score reproduction; it establishes no semantic relevance, ranking quality beyond these queries, production behavior, or causal improvement.


## Addendum — current-main R02 and 102-card selectivity rerun (2026-11-28)

Pinned source: `Sangaa/ARGO-Library@4f21b664a341b71402b9f3adf00e668b5a2b2ccd`. The unchanged test harness `tests/retrieval_bilingual_R02.py` (blob `a10db4df9c94e59e62186165e4fe55f30eaaa953`) invoked the actual CLI `tools/search.py` (blob `df2eaeefc65cd3a13e7c3ad5b62840f763bab7b5`) with `python -I`. It passed (exit 0, 7.90 s) on the five frozen fixture cards: recall@1 9/13→13/13, meaningless-query hits 5/7→0/7, unrelated-query hits 1/4→0/4, near-neighbour conflations 0/6→0/6. The live-corpus alias guard read 102 cards and found no alias term in at least 50% of mechanisms+title fields.

A separate bounded selectivity calculation reused the test PR #24's method on those same 102 main-pinned cards. For each card, the query was its own joined `mechanisms`; the same queries were scored with layers off and with `DEFAULT_LAYERS`, limit 1000:

| Configuration | Mean returned set | Maximum | Median top1–top2 score margin |
|---|---:|---:|---:|
| Layers off | 49.08/102 | 102 | 24 |
| Layers on | 47.18/102 | 93 | 25 |

This is a within-corpus comparison on self-derived queries. It records a smaller returned set and one-point larger median margin in this snapshot; it is not held-out recall, precision, human relevance, or evidence that ranking is good. The existing alias-only hits also remain visible: المصادقة 3 hits (1 alias-only), استرجاع 13 (11 alias-only), قدرة 6 (5 alias-only), تخويل 3 (3 alias-only). No semantic relevance labels were collected.

No tracked source/test file, search-engine code, card, or historical result changed during measurement; no Actions or paid runs. The temporary local corpus was assembled from the pinned public-main blobs. This establishes only the bounded fixture assertions and this 102-card selectivity snapshot. It does not establish live-corpus recall, scale performance, production behavior, or causal learning/improvement.
