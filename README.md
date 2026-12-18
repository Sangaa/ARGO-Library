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
- **It is a snapshot of committed regular files.** The builder reads blobs out of each source's
  HEAD commit, never the working tree: uncommitted edits, untracked files, symlink targets and
  nested checkouts cannot enter it (R16, `tests/research_index_snapshot_R01.py`). A local HEAD may
  still be unpublished, so publish only an index built from a public commit. Every hit's url pins
  the research commit the index was built from, and
  `check_research_index.py` fails when that commit is not the local checkout's HEAD. A tree it
  cannot see is reported `UNVERIFIED`, never fresh.

`search()` itself is unchanged in signature and return shape, deliberately: a shared tool does
not change what it returns to other seats in order to add a feature.

## Task-scoped experience review for session entry

`tools/session_experience_review.py` uses the existing card search engine on the exact committed card blobs of a supplied Library revision. It returns separately bounded candidates for exact own-author labels, caller-declared own card IDs, and other/mixed authors. It does not infer authorship from substring matches, establish identity, determine relevance or claim application. It reports counts before truncation and pins each candidate by revision/blob. A no-hit result is lexical and bounded; an unavailable corpus is not a no-hit result. Own journey/checkpoint and research-index retrieval remain separate.

```sh
python3 -I tools/session_experience_review.py --revision FULL_LIBRARY_COMMIT --query 'merge conflict retry' --own-author HORUS --own-card author-owned-closure-through-cross-seat-reuse-20261214
python3 -I tests/session_experience_review_R01.py
```

Use a trusted checkout of the engine; record its emitted SHA-256. Supply real full commit OID observed at the source, not a guessed prefix. Inspect each candidate's original evidence, relevance, limits and current state before reuse; record outcome in `templates/REUSE.md`. Missing retrieval must not block independent eligible work. Source architecture: [Research session operation R01](https://github.com/Sangaa/ARGO-Research/blob/67b1ca7b0b857534c56427aeacb666bfb6f49e97/tools/SESSION_OPERATION_ARCHITECTURE_R01.md). No runtime binding or learning/adoption claim.

## Experience transfer reference check and actual cross-repository smoke test

`tools/experience_transfer_check.py` checks an optional structured reuse record against immutable Git objects in the Library and the consuming checkout. It does not change `templates/REUSE.md`, existing edge records or the card schema. The consuming JSON record repeats source identity, consumer, target problem, changed action, reported stage/outcome and limitations; later outcome stages reference a distinct committed result artifact. Use `python3 -I tests/experience_transfer_check_R01.py` for the input contract and negative controls. `python3 -I tools/experience_transfer_check.py RECORD.json --library . --work /path/to/consuming-repo` checks exact references, not whether the asserted action caused the outcome or an independent review occurred. All successful statuses explicitly mean record/reference binding only. A source read cannot be counted as application. The checker does not require a new edge for routine work.

`tests/session_decision_cross_repo_R01.py` invokes the actual Research decision interface and actual Library retrieval on the pinned 138-card corpus using the existing Research checkout in CI. The ledger is synthetic and the test checks contract integration, not live session behavior or relevance accuracy. Missing checkout/tool is a failure, not a skip. The test prints both revisions.

## Selected-card portable corpus R01

[Example capsule](portable/session-experience-selected-r01.json) contains eight exact operational cards at `2333cacc09164b8bc37a9be9e8fc2950c3d0a40d`, selected for the session-kernel pilot. `tools/portable_card_corpus.py --repo LOCAL_LIBRARY --revision FULL_COMMIT --card CARD_ID --output NEW_FILE` exports an explicit subset (repeat `--card`). No overwrite. The recipient supplies the capsule's exact Git blob from a trusted source observation. `python3 -I tools/session_experience_review.py --capsule FILE --expected-capsule-blob FULL_BLOB --revision FULL_COMMIT --query 'merge closure' --own-author HORUS` calls the existing lexical engine without a corpus checkout. The trusted executable files `session_experience_review.py`, `portable_card_corpus.py` and `search.py` must be available together; the data capsule contains no executable code. Explicit selected scope is always emitted, including on no-hit. No silent fallback to an alternate corpus; no claim of full coverage, semantic relevance, freshness or application. Test `python3 -I tests/portable_card_corpus_R01.py` compares pinned source bytes and performs real offline retrieval. Actual delivery to a separate Chat runtime and kernel adapter integration remain pending.
