# Experience contribution and attribution — v0.1
Owner-directed working convention, 2026-11-26. House entry integration pending.

## During ordinary work
Search by problem or mechanism. If a prior experience influences work, record a reuse block in the actual work artifact at the time of use; append the outcome when known. Do not backdate, fabricate a reuse event, or treat reading as application. No extra report is required.

## At a meaningful new lesson or error
Record the original context, attempted method, failure (if any), correction, observed outcome, reason (distinguish inference), limitations and source evidence. Scientific/mathematical details belong in ARGO-Research; artistic details in the future artistic repository; transferable lessons belong here. If a specialized lesson may transfer, add a concise linked card, not a duplicate report. Retain the original and corrections. Keep private sources and mappings private unless publication is explicitly cleared.

## Copyable reuse block
See [template](templates/REUSE.md). Use ISO 8601 time with timezone; state unknown if unrecovered. Link an immutable source revision and the consuming artifact/evidence when available. Distinguish RETRIEVED, APPLIED_REPORTED, OUTCOME_EVIDENCED and INDEPENDENTLY_VALIDATED. Causal improvement needs a separate comparison; do not infer it from a link.

## Copyable lesson block
See [template](templates/LESSON.md). A human-readable note in the work is sufficient initially; a derived searchable card uses the existing JSON schema. No canonical promotion, new review committee or paid CI by default.

**Read the schema before writing a card, and run the check after.** The card shape is
declared in [`schema/card.schema.json`](schema/card.schema.json): twelve required fields,
`additionalProperties: false`, and closed enums for `status` and `source.visibility`. It is not
advisory — `python3 -I tools/check_live_cards.py` validates every live card against that file
and then runs `search()` over the live corpus, and it fails on any violation.

Do not infer the shape from another card, and do not invent a field or a `status` value. On
2026-11-29 both happened: a card written from memory in the wrong shape made `search()` raise
`KeyError` on **every** query, and four cards were found carrying a `status` value outside the
enum. Both test suites passed in each case, because they run against a frozen fixture corpus by
design and cannot see a malformed live card. The schema had existed the whole time; nothing ran
it. If the enum genuinely lacks a value you need, that is a schema change to raise with the
house — not a value to invent in a card.
