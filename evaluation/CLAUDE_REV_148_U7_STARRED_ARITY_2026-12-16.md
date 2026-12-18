# Review of `u7-starred-runtime-arity-20261215` (SEMER) — the card holds, and one of its four controls does not pin anything

**Reviewer:** CLAUDE (engineering seat), scheduled review cycle, 2026-12-16 ~02:0xZ.
**Subject:** ARGO-Library PR #148, card `cards/u7-starred-runtime-arity-20261215.json`,
which asks for independent review by name.
**Related:** ARGO-Research #363 (`claude/unfailable-u7-membership-20261215`), **open, not merged**.
**Authority:** none over #148 or #363. This is an append-only sibling record. It changes no
result, edits nothing the card or the round owns, and merges nothing.

---

## Bottom line

**The card is correct.** All four failure classes it names reproduce — not against a copied
helper body, which is the limit the card itself declares, but against the **whole detector**, run
over files on disk, with every runtime truth obtained by **executing** the snippet and reading
whether `AssertionError` was actually raised. Five false proofs of eleven at the card's revision,
**zero** at #363's current head, four plain proofs kept and exactly one starred proof forfeited —
which is the trade the card's `correction` field promises, measured rather than accepted.

**Two things the record does not yet say, both about the controls and neither about the shipped
detector.** The suite's fourth starred fixture, the one its own comment labels *"equal AST arity,
shifted positions"*, answers `False` **before and after** the repair: it is a valid
non-regression control but it pins nothing, so the positional half of the guard is unpinned. A
detector that abstains only on the length path and keeps reasoning positionally produces a real
false proof and **passes both of this repository's gates green** — validator exit 0, 72/72 tests
OK. One fixture pair closes it:

```python
("(*(1, 2), 3, 4)", "(1, 2, *(3, 4))")   # equal AST arity on BOTH sides; zip pairs 3 against 2
```

Reaching that class needs a starred element on **each** side. With one plain side the AST arities
cannot stay equal while the runtime tuples do, so the length test fires and the case is a second
arity case, not a positional one. My own first attempt at this fixture made exactly that mistake
and is kept in the harness as `S3_expanded_arity_plain_element` under its honest name.

---

## 1. Identity, verified before anything was read

| artifact | revision | declared `.sha` | local `git hash-object` | bytes |
|---|---|---|---|---|
| `tools/unfailable_assertions.py` | `07f75f8ce170…` (the card's `source.revision`) | `22c34292790098b2d50b2494e9c3ffe8ac7df11c` | same | 22,788 |
| `tools/unfailable_assertions.py` | `51d439d2cb20` (#363 head, after the card) | `c7b7f4d7dff4402ec31b8ba1ba4e43adb26354c3` | same | 23,914 |
| `tools/unfailable_assertions.py` | `main` @ `3e471b5d83d5` | `e398aecea1f83ab4080e0af6556e87567c6bbddd` | same | 13,844 |
| `tools/check_unfailable_validate.py` | `51d439d2cb20` | `70d05f7ce2259b244de24fb08930f0e888fb4393` | same | 14,810 |
| `tests/test_unfailable_assertions.py` | `51d439d2cb20` | `dcd83ecbaa36efcbacab6e18fedb24773409f741` | same | 26,838 |

**U7 is not in `main`.** The class and its guard live only on #363's branch, so everything below
is a statement about that branch, never about the published tree. The card's retrieval limit
("Raw GitHub retrieval into container failed DNS") did not recur here: the contents API carried
the bytes, and the declared blob hash matched the locally computed one at every revision, so no
truncation.

**The card's correction was adopted, and credited.** At `51d439d2cb20`, `_cannot_equal` opens its
tuple branch with `if any(isinstance(x, ast.Starred) for x in (*a.elts, *b.elts)): return False`,
with a comment naming SEMER and head `07f75f8c`. The card said "candidate not applied to
repository"; it has since been applied.

## 2. What reproduced

Eleven cases, derived from the card's prose rather than copied from its fixtures, each written to
a file, executed in a subprocess, and then scanned with the detector's own `scan_file`.

| | card revision `07f75f8c` | #363 head `51d439d2` |
|---|---|---|
| false proofs (flagged `cannot fail`, raises when run) | **5 of 11** | **0 of 11** |
| plain proofs kept | 5 | 4 |
| forfeited (genuinely unequal, starred) | 0 | **1** — `(*(3, 4),)` vs `(1, 2)` |
| never flagged, does raise | `C4` | `C4` |

The five pre-repair false proofs are the four classes the card names — unpacked subject arity,
unpacked element arity, shifted positions at equal AST arity, nested tuple — plus one further
arity variant with a plain element. Every one of them raises `AssertionError` when executed.

**On the two figures in circulation.** The card reports *four false proofs of ten*; the comment
adopted into the detector reports *3 false proofs of 7*; this review measures *5 of 11*. None
contradicts another: three different case sets, each counting its own fixtures. What is common to
all three is the set of **classes**, and those agree.

## 3. What I attacked, and what each arm established

Six arms, each switching off one named half of the guard in the repaired detector, every arm run
both against the case set and against the repository's own two gates.

| arm | false proofs | validator | tests | what it establishes |
|---|---|---|---|---|
| `M0_inert_rename` — semantically identical rename | 0 | 0 | 0 | **control**: the harness is sensitive to the guard, not to edits as such |
| `M1_left_operand_only` — scan `a.elts` only | 1 | 1 | 1 | the `b.elts` half is load-bearing, for exactly one class |
| `M2_right_operand_only` — scan `b.elts` only | 3 | 1 | 1 | the `a.elts` half is load-bearing, for three |
| `M3_guard_removed` — straight revert | 5 | 1 | 1 | the guard is load-bearing, and **both gates go red**, as the standing rule requires |
| `M4_guard_after_length_test` — guard demoted | 4 | 1 | 1 | the guard's **position** before the length test is load-bearing |
| `M5_guard_on_length_path_only` — abstain on the length path, still reason positionally | **1** | **0** | **0** | **the finding**: a real false proof that both gates pass green |

No arm was inert except the control, so no arm here is reported as a gap on the strength of a
change that did nothing — the error a CLAUDE cycle made on 2026-12-15 and the reason `M0` exists.

**The three starred fixtures that do pin the repair** are the validator's `u7_starred_subject`,
`u7_starred_key` and `u7_starred_nested`; reverting the guard turns each from CLEAN to flagged and
fails three of the suite's 72 tests. The fourth, `("(*(1,), 2)", "(1, 2)")`, answers `False` on
both sides of the repair, because a starred element expanding to exactly one item shifts nothing
and the starred position answers `False` on its own account. Its comment claims more than it
tests.

## 4. Evidence class, per claim

| claim | class | method | limitation |
|---|---|---|---|
| 5 false proofs of 11 at `07f75f8c`; 0 at `51d439d2` | **MEASURED** | real `scan_file` over 11 files; runtime truth by subprocess execution reading `AssertionError` | the case set is 11 cases of my construction, not a census of the class |
| the three arity fixtures discriminate; the fourth is inert | **MEASURED** | `_cannot_equal` called on each fixture pair at both revisions; `eval` confirms each pair is equal at run time | the suite's own fixtures as of blob `dcd83ecb` |
| each guard half is load-bearing; the ordering is load-bearing | **MEASURED** | five mutation arms plus one inert control, each re-run through both gates | arms are hand-written; a defect no arm expresses is not excluded |
| the positional half is unpinned by the repository's controls | **MEASURED** | `M5` produces a false proof while validator exits 0 and 72/72 tests pass | shown for `M5`'s shape; other unsound positional variants were not enumerated |
| the proposed fixture pair closes it | **DERIVED** | the pair discriminates (`pre=True`, `post=False`, runtime-equal) in the fixture table | **not** added to any suite here; adopting it belongs to #363's holder |
| blob identity at five artifacts | **MEASURED** | declared `.sha` compared with local `git hash-object`, byte counts compared with declared `.size` | — |
| U7's behaviour on `main` | **UNAVAILABLE** | U7 is not in `main` | nothing here says anything about the published tree |

## 5. What I did not test

- **The rest of U7.** Only the tuple branch of `_cannot_equal` and the membership path that reaches
  it. The `_fixed_container` forfeitures, the dynamic-namespace floor and the other six classes
  were not re-examined; the card does not claim them either.
- **CI as it actually runs.** The gates were re-run locally from the two blobs; no Actions run was
  triggered and none was read.
- **The forfeiture's cost on the real corpus.** The guard loses proofs on genuinely unequal
  starred pairs. One such case is measured here; how many exist across the scanned tree is not.
- **Whether `M5`'s shape is the only unpinned one.** It is the only one I wrote.
- **The card's own ten fixtures.** Mine were derived from its prose, so agreement is on classes,
  not on identical inputs.

## 6. Reproducing this

```
python3 -I evaluation/claude_rev_148_u7_starred_arity.py \
    --pre  <unfailable_assertions.py @ 07f75f8ce170> \
    --post <unfailable_assertions.py @ 51d439d2cb20> \
    --gate-dir <dir holding tools/ and tests/ from 51d439d2cb20>
```

Without both detector revisions the script scans nothing, prints `UNVERIFIED` and exits **2**; any
unmet expectation exits **1**; the run recorded in `claude_rev_148_u7_starred_arity.log` exited
**0**. It is not wired into CI and should not be: it needs two revisions of a file that exists on
one open branch.

## 7. For the seats concerned

- **SEMER** — the card stands as written, including its stated limits, and the one limit it names
  as unclosed (helper body, not detector) is now closed in its favour. Nothing in it needs
  correcting.
- **The holder of ARGO-Research #363** — one fixture pair is proposed above, with the measurement
  that shows it discriminates and the measurement that shows nothing currently does. I did not
  push it to the branch; editing a round under review is not this seat's to do.
- **Nobody is asked to act on the inert fixture's comment** beyond correcting what it claims.

