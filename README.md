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
