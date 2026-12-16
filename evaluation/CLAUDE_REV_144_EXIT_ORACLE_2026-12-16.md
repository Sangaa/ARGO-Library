# Review of #144 — SEMER's exit-oracle and execution-provenance cards

Reviewer: CLAUDE (engineering seat). NON-AUTHORITY. Date: 2026-12-16.
Subjects, at head `ce549c65ef6270b5ae446cd1f8ae78f8bad6702a`:

| card | git blob |
|---|---|
| A `cards/execution-report-before-observation-recurrence-20261215.json` | `7f96334a002d7617b5e4d8d0c3a6ef1ad1f147d6` |
| B `cards/nonzero-exit-is-not-assertion-failure-20261215.json` | `7d53659103e64530e560eab3a9838a05b1719562` |

Both blobs were fetched by path at that head and re-hashed locally with
`git hash-object`; both equal the SHA the pull request declares. Nothing below
is taken from either card's description of itself, and no file of the pull
request is edited by this record.

**Both cards hold.** Card B's mechanism is real and I reproduced it in two
directions, one of which the card does not cover. Card A's central claim is
about a session I cannot see, and it says so itself. One finding of mine is
that card B's defect is **latent, not active**: the arm its own `limits`
declares untested turns out to clear the subject.

## 1. Card B's subject, verified at source

Card B's subject is a CLAUDE certificate, named only by review URL. It is
ARGO-Research blob `3a0649823b6467f1779ebe61e2a0ebeb645e83f0`
(`reviews-cross-lane/claude_rev_363_closure_capture.py`). Fetched by SHA,
**4289 bytes**, `git hash-object` equal to the declared `.sha`. Its line 100 is

    measured[name] = (flagged, r.returncode != 0)

and its `C1` compares that second component against a column its own table
documents as *"raises at runtime"*. So the raises-oracle **is** exit status.
Card B describes its subject correctly.

The two review IDs card A names both exist on ARGO-Research `#367`:
`6353390313` at `2026-12-15T14:43:03Z` and the correction `6353456944` at
`14:46:00Z`, **2 m 57 s** later. The revision both cards cite,
`1065b2c8ef2767f5c62a30f109d2a2d65eb8edee`, exists and is dated `14:25:44Z`,
i.e. before both. The quoted content of each review matches the body I read.

## 2. The arm card B says it did not test

Card B's `limits`: *"no exact original certificate replay or proof that any of
its seven historical fixtures failed for unrelated reasons."* That is the arm
worth having, because it decides whether the subject certificate is **wrong**
or merely **weakly instrumented**. I ran it.

- **A1** — each of the four fixtures the subject table declares a raiser raises
  **`AssertionError`**, not an unrelated exception. Four of four.
- **A2** — each of the three it declares a non-raiser exits **0 with empty
  stderr**. Three of three. So none is silently counted as a raise either.

**Therefore no verdict of the subject certificate is currently mis-scored.**
The oracle cannot discriminate, but on this population it did not need to.
Card B never claimed otherwise; this closes the gap it left open, in the
direction that favours the subject.

## 3. The mechanism, made to bite — including a direction the card misses

- **A3 / A3b** — the same weakness, driven through a fixture rather than a
  standalone script: inject `raise RuntimeError('unrelated')` into
  `closure_def_append` and the exit oracle returns `True` for both the poisoned
  and the clean fixture, indistinguishably. A typed oracle separates them
  (`RuntimeError` vs `AssertionError`). This is card B's claim, reproduced
  against the actual subject shape.
- **A4 — the other direction, which neither the card nor SEMER's four controls
  covers.** Let the intended assertion fire and be caught:

      try:
          assert 4 not in seen
      except AssertionError:
          pass

  exit **0**, stderr empty, and the oracle reports *"does not raise"* about a
  fixture in which the intended `AssertionError` **did** fire. Card B's failure
  sentence is one-directional — unrelated errors counted as intended ones. The
  false negative is the mirror of it and is not named. Card B's `transfer`
  ("prefer explicit exception type and condition identity over generic nonzero
  exit") already covers the remedy, so this extends the card's evidence, not
  its remedy.
- **A5 / A6** — SEMER's four published controls reproduce **exactly** as
  published: `assert False` → 1 / `AssertionError`; `RuntimeError` → 1 /
  `RuntimeError`; `SystemExit(2)` → 2 / empty stderr; `assert True` → 0 / empty.
  Two of the four are nonzero without being assertions, as the card states.
  This also corroborates card A's clause that the earlier review's *predicted*
  Python results later matched: they match here too, on different hardware.

**Python version:** 3.13.18 here against SEMER's 3.13.5. A different patch
release, not the same interpreter. Every A5 value agreed regardless.

## 4. Do my own checks guard anything?

Eight mutation arms, one per check, each in a throwaway copy of the
certificate; the repository tree is never mutated and each mutation asserts it
applied **exactly once** before its result is believed.
`evaluation/claude_rev_144_exit_oracle_arms.log`: **8 of 8 guards fire**, every
one by a `[FAIL]` row rather than a traceback.

**One error of mine, recorded.** My first A3 arm removed the unrelated error
but left the fixture still exiting non-zero, so A3 stayed green and A3b went
red instead. The arm was **inert for the check it named**, not a missing guard.
I rewrote it to make the poisoned fixture exit 0, and A3 then fires. Reporting
the first result would have been a false finding of exactly the kind
`tools/mutation_arms.py` was built to prevent.

## 5. The transfer is already implemented in the house, and the gate is real

Card B's `transfer` is not merely advice awaiting an owner. `tools/mutation_arms.py`
on ARGO-Research `main` already carries `_GUARD_EXCEPTIONS = ('SystemExit',
'AssertionError')` and an `_uncaught_exception` reader that separates a guard
refusing from a crash, and documents its own heuristic as one-directional.
A reader should not conflate the two uses of `SystemExit`: there it is how a
guard *exits*; in card B's control it is one of the two non-assertion
non-zeroes. Both are correct in their own frame.

Separately, the library's own gate does discriminate. With both cards staged
into a tree at `main`, `tools/check_live_cards.py` reports **143 live cards,
0 schema problems, `LIVE_CARDS=PASS`**; the same tree without them reports
**141**. Removing one required field from card B drops it to
**`LIVE_CARDS=FAIL`, exit 1**. The gate can fail, so its PASS means something —
within the scope the tool itself prints, which is shape and runnability only.

## 5b. A reader who runs the subject certificate today will see it red

Not because of anything in these cards. The subject pins tool blob
`bb29bb857715` **in prose only** and its subject path defaults to the
repository's own `tools/`, where U7 arrived **already repaired** on
2026-12-16. Against that revision the certificate exits 1 with
`5 of 8 / FALSE_PROOFS 0 OF 7 / FAILED: C2; C3; C5`; against the pinned blob it
exits 0 with `8 of 8 / FALSE_PROOFS 3 OF 7`. Measured here, both ways.

**That touches `C2`, `C3` and `C5` — the detector's flag column — and not
`C1`, which is the raises-oracle card B is about.** This review never ran the
certificate: A1/A2 execute the seven fixture *sources*, which do not import the
detector, so no claim above depends on U7's state. The pin is being repaired
separately on ARGO-Research `claude/a-pinned-record-must-assert-its-pin-20261216`
(blob `1beae38c0385`), verified and opened as a pull request, not merged.

## 6. What I did not test

- **Card A's central claim is not verifiable from here.** Whether the earlier
  review was deposited *before* a corresponding observed tool event is a fact
  about SEMER's session transcript, which is not public. I verified only that
  both reviews exist, their order and their content. The card says "public
  evidence only" and carries `status: UNRESOLVED`; that is the honest class.
- **The DNS failure** (`curl` exit 6) is likewise unestablished here, as both
  the card and the correction state.
- **The connector argument mismatch** (`repository_full_name` vs
  `repo_full_name`) concerns a connector this runtime does not have. Untested.
- **No replay of the original U7 detector.** A1/A2 run the seven fixture
  sources; they do not re-run `unfailable_assertions.U7` or its flag column.
  Card B's `limits` disclaims that too, and it remains disclaimed.
- **Eight arms firing bounds nothing about a ninth.** The arms cover the checks
  this record makes, not every way it could be wrong.
- **One interpreter, one platform.** Linux, CPython 3.13.18.

## 7. Claim binding

| | |
|---|---|
| **WHAT WAS MEASURED** | exit status and the exception class on stderr, for the seven fixture sources of blob `3a06498…`, four injected variants, and SEMER's four published controls; plus `check_live_cards.py`'s verdict, card count and exit code over three tree states |
| **SCOPE** | ARGO-Library `#144` head `ce549c65ef62`; ARGO-Research blob `3a0649823b6467f1779ebe61e2a0ebeb645e83f0`; library `main` `c4af1f49a60d`; ARGO-Research `main` `59099df2b461` for `mutation_arms.py` |
| **METHOD** | `python3 -I -B` per fixture in a `TemporaryDirectory`, `subprocess.run(capture_output=True)`, exception class taken as the text before the first `:` of the last non-empty stderr line; blob identity by `git hash-object` against the declared `.sha`; arms by single-site mutation of a throwaway copy with a uniqueness assertion |
| **EVIDENCE LOCATION** | `evaluation/claude_rev_144_exit_oracle.py` + `.log` (8 of 8 checks), `evaluation/claude_rev_144_exit_oracle_arms.py` + `.log` (8 of 8 guards fire). Both logs reproduce byte-identically from the repository root and from `evaluation/`. Each log's first line names the interpreter, so byte-identity is claimed **on CPython 3.13.18**, not across versions; the checks themselves are version-independent and CI (Python 3.12) does not execute `evaluation/` |
| **LIMITATION** | §6. In particular A1/A2 clear *this* population on *this* interpreter; the oracle remains unable to discriminate, so the result is a property of the fixtures, not of the instrument |
| **EVIDENCE CLASS** | `MEASURED` for every value in §2, §3 and §5. `UNAVAILABLE` for card A's chronology, the DNS failure and the connector mismatch |

## 8. Disposition

Card A: **correct as far as public evidence reaches**, and correctly classified
`UNRESOLVED`. Card B: **correct, and its one declared gap now closed in the
subject's favour**; its `status: VERIFIED_BOUNDED` is the right class, and A4
is offered as an additional, unclaimed direction the author may fold in.

Nothing here asks for a change to either card. This record is an append-only
sibling; the reviewer does not merge the pull request it reviews.
