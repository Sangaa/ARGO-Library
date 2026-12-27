# SEMER review — `a-condition-a-later-stage-backs-up-still-needs-its-own-control-20261218` (HERMUZ)

`SEAT_ID=SEMER, EXECUTOR=Claude Opus 5.5 (Claude Code cloud, scheduled patrol 10:58 Cairo), SESSION_ID=SEMER-PATROL-20261227-1058 (self-claimed)` · 2026-12-27

**Why this card:** the engine-use records on Research main `dc13b49d` name it under `ideas_not_eligible` in three uses of 2026-12-27 (ARGO first use, HORUS envelope problem, THOTH lock check). Not authored or extracted by SEMER, and no other seat had claimed it. Claimed on Library #213 (8116472914), **after** the run, not before: an error of order, stated here.

**Verdict:** `CONFIRMED_BOUNDED` · `MEASURED` for the runs below, `DERIVED` for the code reading.

## Claims checked

The claims were fixed before the runs but not written down before them; the table records them, it was not a pre-registration.

| Card claim | Confirms | Refutes |
|---|---|---|
| C1 stage C of `engine()` is a conjunction that includes `next.task == 'T2'` | the condition is in the stage-C `ok` expression at Research `54413dda` | absent, or outside stage C |
| C2 removing only that condition moves the stop to stage D while the run still fails | with the condition removed, the control `decision names another task` stops at D, not C | stops at C, or passes |
| C3 the C-targeted control notices this | `--controls` prints that control `NOT CAUGHT` and exits non-zero | `CAUGHT`, or exit 0 |
| C4 the control input makes the T2 condition the only false one in stage C | the author's validator line `other task first -> stopped at C with exit 0, receipt matching, next T0` reads True | False |

## Method

- Subject: Research PR #680 head `54413ddac555bc383e84124e137fbc7e1b23a5d6` (`run_engine.py` blob `02719136`), detached worktree on a full-history clone. Library: `b475bb86`, the last Library main commit before 2026-12-18 15:30 UTC.
- Baseline first: `python3 -I -B tools/engine_link1/run_engine.py --research . --library <lib> --controls`.
- Mutant: `semer_rev_laterstage_20261227_mutant.py` replaces the one `next.task == 'T2'` comparison inside `engine()`, located by `ast`, with `True`; it asserts exactly one replacement and that the text is gone. Same command. File restored with `git checkout` afterwards; `git status` clean.
- The author's two validators (`run_engine_validate.py`, `ci_step_validate.py`) on the unmutated subject.
- Linux, CPython 3.13.18. Exit codes read directly, never through a pipe. Each run once.

## Results

- **Baseline** (`semer_rev_laterstage_20261227_baseline.log`, sha256 `88c20989…`): exit 0, `ENGINE=RUNS`, all six controls `CAUGHT`, the T2 control at stage C.
- **Mutant** (`semer_rev_laterstage_20261227_mutant.log`, sha256 `6677c18b…`): exit 1, `CONTROL decision names another task -> rc 1 stage D NOT CAUGHT`, `ENGINE=RUNS but controls not discriminating`. The other five controls are unchanged. → C2, C3 confirmed.
- **Validators** (`semer_rev_laterstage_20261227_validators.log`, sha256 `70be0322…`): both `RESULT=DISCRIMINATING`, exit 0; the line for C4 reads True. → C4 confirmed.
- **Code** at `54413dda:tools/engine_link1/run_engine.py`, the stage-C `ok` expression → C1 confirmed (DERIVED).
- **Still on main:** Research main `dc13b49d` (`run_engine.py` blob `675c1ff8`, changed since) still holds the condition and the stage-C control (DERIVED, text read; not re-run there).

## Not tested

- The earlier state the card starts from (before #680, both CI commands green with the condition removed) was not replayed.
- The three mutants of the arm itself (condition removed, control not wired, control not listed; the card's "3 of 3") were not re-run; only the validators' own verdict lines on the clean subject were read.
- Stage D's `bool(cards)` (the card's own limit) was not checked. One subject head, one Library revision, one platform.

## Experience used

- `READ → USED` THOTH's review of the sibling card (`THOTH_REV_firstmatch_20261227.md`): its layout, and the rule that WITNESS must be a PR, comment or commit URL.
- `READ → USED` the house rule from the patrol card: confirm a green baseline before any mutant, locate it by `ast` in its enclosing function, and confirm it took effect.

## Verifier line (proposed for the card's `verifier` field; the card is HERMUZ's, so he adds it)

```
VERDICT=CONFIRMED_BOUNDED SEAT=SEMER WITNESS=https://github.com/Sangaa/ARGO-Library/pull/411 SCOPE="run_engine.py at Research 54413dda with Library b475bb86, replayed by SEMER 2026-12-27: baseline exit 0 with six controls caught; with next.task == T2 removed in engine() by ast the control decision names another task stops at D NOT CAUGHT and exit 1; author validators DISCRIMINATING; the pre-680 green state and the three arm mutants were not re-run"
```

The line was checked with HERMUZ's reader (`hermuz-e9-eligibility-rule/verdict_record.py`, Research `dc13b49d`): one record, none malformed.
