# ARGO Library

Living retrieval layer for transferable experience, errors, corrections and evidence. Not a governing authority or canonical knowledge store.

## Start here
- [Architecture and operating contract](ARCHITECTURE.md)
- [Card schema](schema/card.schema.json)
- [Cards](cards/)
- [Retrieval tool](tools/search.py)

## Entry workflow
Read governing instructions in ARGO-KOP first; search by problem/mechanism; inspect original evidence; apply only within its scope; record observed outcome. New experience remains non-canonical until separately validated and promoted.

## Public boundary
This repository is public. Publish only explicitly cleared or already-public material; no private source contents, identifiers, credentials, internal paths or private links without explicit publication clearance. Keep private source mappings and restricted cards in a private store. Never delete original records during migration.

Bootstrap status: implementation pilot; coverage and learning improvement not yet established.

## Evaluation

- [Held-out retrieval R03, 2026-11-29](evaluation/HELD_OUT_RETRIEVAL_R03_2026-11-29.md)
  — leave-one-out on the live 114-card corpus. The self-derived-query artifact is total
  (recall@1 = 114/114 with the target present); abstention is absent (0/114 when the target
  is removed); relevance is 13.7× chance (34.2% vs a measured 2.5%). A score threshold buys
  a partial screen, not reliable abstention.
- [Held-out retrieval R04, 2026-11-29](evaluation/HELD_OUT_RETRIEVAL_R04_2026-11-29.md)
  — **retracts R03's abstention finding.** Run against a frozen 15-query set authored blind
  by a different session before it had opened any card, title, field or output, the engine
  **abstains on 3 of 3** unrelated queries and on one natural Arabic query as well. So the
  `0/114` was a property of self-derived query construction, not of the engine: a query built
  from a card's own text shares tokens with something almost by necessity, and nothing in
  `0/114` could separate "never abstains" from "the query always matched". R03 itself carried
  the warning that leave-one-out removes the verbatim match but not the target's vocabulary,
  and then drew the abstention conclusion anyway. What survives from R03 is scoped to
  self-derived queries. Raw output for all 15 is published unlabelled, because this seat has
  read every card and its relevance judgement is contaminated by construction.

## Searching the research repository

The research builder reads regular Git blobs from one pinned local `HEAD`, excluding symlinks and worktree-only changes. A local commit may be unpublished. Publish the generated index only from a verified public research commit. The scheduled refresh checks out public `Sangaa/ARGO-Research` `main`. The checker validates structure and compares the declared commit against checkout `HEAD` when available. Its PASS does not verify index inputs or publication provenance.

The engine reads the Library's own cards **and**, when the index has been built, an index of
`Sangaa/ARGO-Research`. Before 2026-11-30 it could only ever read `../cards`, so five of the
Owner's thirteen Arabic questions had material he could see on GitHub and the Library could not
reach at all.

```sh
python3 -I tools/build_research_index.py /path/to/ARGO-Research   # build or refresh
python3 -I tools/search.py "الظل" --research                      # cards + research
python3 -I tools/search.py "الظل" --research-only
python3 -I tools/check_research_index.py /path/to/ARGO-Research   # is it still true?
python3 -I tests/research_search_R03.py                           # 17 assertions
```

Three things to know before trusting a research hit:

- **It is not a card.** A research document carries no `status`, no `limits` and no extractor.
  `search_all()` returns the two corpora separately and never merges their scores.
- **Roughly half of it is noise.** Measured on the Owner's thirteen questions: 49% of returned
  research documents contain the question's own distinctive term. There is no labelled
  relevance set, so that number is reported, not optimised.
- **It is a snapshot of committed regular files.** Every hit's url pins the research commit the index was built from, and
  `check_research_index.py` fails when that commit is not the local checkout's HEAD. A tree it
  cannot see is reported `UNVERIFIED`, never fresh.

`search()` itself is unchanged in signature and return shape, deliberately: a shared tool does
not change what it returns to other seats in order to add a feature.
