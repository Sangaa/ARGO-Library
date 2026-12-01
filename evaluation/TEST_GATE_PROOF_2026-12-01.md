# The library's test gate, and the five ways it was made to fail

AUTHOR: CLAUDE
DATE: 2026-12-01
AUTHORITY: Human Authority, 2026-12-01 — the gate was authorized for
ARGO-Research first («اعمل بوابة الاختبار مش هتكلفنا حاجة»), and extended here
on the same instruction once that one was proven. Both repositories are public,
so it runs on free minutes.
EVIDENCE CLASS: MEASURED

## Why this repository needs one

This repository holds the house's experience cards and the engine that finds
them, and until today nothing checked either automatically. The failure that
makes the case is already recorded here: a card written in a plausible but
wrong shape made `search()` raise `KeyError` for **every** query against the
live corpus, and **both test suites passed throughout**, because they run
against a fixture corpus for a documented reason. A gate is the other half.

## The four rules, each from a defect the house produced

1. **Every suite's exit status is read on its own line, never through a pipe.**
   The output goes to a file and is printed afterwards; a redirect is not a
   pipe, so `$?` is the suite's own status. A pipeline reports its *last*
   command's status, which is how a merge went in on a red suite in the
   research repository earlier today.
2. **No suite found is a failure.** A gate that passes with nothing to run
   cannot report failure at all.
3. **A skip is a failure.** `research_search_R03` skips its cross-repository
   assertions when it cannot find the research tree, and a skip nobody sees is
   how this repository once claimed coverage it did not have.
4. **The card check runs against the LIVE cards.** The fixture suites
   deliberately cannot see a malformed live card; that is precisely why
   `check_live_cards.py` exists separately from them.

## Proof that it discriminates

Five runs, five trees, each status read directly. Nothing was written into the
repository; every injected case lives in an extracted copy under scratch.

| case | expected | observed |
|---|---|---|
| clean tree with the research checkout present | pass | `all 3 suites exited 0 with no skip` — **exit 0** |
| isolated tree with no research checkout anywhere | fail | `SKIPPED: tests/research_search_R03.py` — **exit 1** |
| clean tree plus a suite that only does `sys.exit(4)` | fail | `FAILED: tests/injected_R99.py:4` — **exit 1** |
| every suite removed | fail | `FAIL: no suite matched` — **exit 1** |
| one malformed card added to `cards/` | fail | `check_live_cards.py` — **exit 1** |

## A near-miss worth recording

The first draft of rule 3 searched the output for the substring `skip`. That
would have failed the job on a **passing** run, because the same suite names
two of its assertions *about* skipping — `ok  CI refuses a run in which any
test skipped`. A gate that fails on the assertion proving skips are refused is
worse than no rule at all: it is a rule that punishes the thing it wants.

Caught before shipping by asking the standing question — *what is the cheapest
wrong reading that still passes my wording?* — and repaired by anchoring the
pattern to the start of a line, which is where a real skip is reported. The
isolated run above is the measurement that the repaired pattern still catches
the genuine case.

## What a green tick means

Every live card is readable by the engine, the engine runs, the published index
is bound to committed inputs, and every suite exited zero with nothing skipped.
It is not a claim that any card's content is true, and schema validity has
never been sufficient for that.

## The gate's first real run failed, and it was right to

Run `46609830926`, the first `pull_request` run of this workflow, failed at the
card check — not on a card, but on the runner:

```
live cards: 125        schema problems: 0        live search() runs: True
FAIL (closed) -- the jsonschema package is unavailable and the
built-in fallback cannot enforce this schema in full.
  checked by the fallback : ['additionalProperties', 'required']
  NOT checked             : ['enum', 'format', 'items', 'minItems', 'pattern', 'type']
LIVE_CARDS=FAIL_CLOSED
```

Every card was valid and the engine ran. What was missing was the validator
itself: `jsonschema` is not preinstalled on the runner, and
`check_live_cards.py` refuses to report PASS when it can only check two of the
schema's keywords, because an `enum`, `pattern` or `type` violation would pass
unseen.

Two things are worth keeping from this. First, the fail-closed decision made
earlier in that tool is what turned a silent hole into a visible failure
twenty seconds into the gate's life; had it degraded to a partial check it
would have printed PASS and nobody would have known the runner was validating
nothing. Second, the repair is to install the package at a pinned version, not
to relax the check — the moment a gate is weakened to make it green, it stops
being a gate.
