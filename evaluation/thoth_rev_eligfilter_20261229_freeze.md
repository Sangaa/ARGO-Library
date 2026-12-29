# THOTH review freeze — written before observing any probe output (2026-12-29 ~09:15 Cairo)
Card: an-eligibility-filter-after-ranking-can-pass-over-the-relevant-card-for-a-farther-eligible-one-20261222 (MAAT)
Evidence base: Research main d46265f (attempt3 receipt files), Library b8123b0c (frozen corpus), on copies (git archive / git show), never the live engine.
C1 rank: the card MAAT judged RELEVANT is rank 1 with score 16, next score 12.
   CONFIRM iff receipt.json window rank1 = a-finding-row-... score 16, rank2 score 12, AND an independent recompute with the pinned search.py blob on a git-archive copy of Library b8123b0c with the frozen query gives the same top-2 ids and scores. REFUTE if either differs.
C2 skip: rank1 is SOURCE_ONLY at b8123b0c and the selection rule picked a farther VERIFIED_BOUNDED card (rank 4).
   CONFIRM iff status fields at b8123b0c match AND the selection function applied to the recomputed window returns rank 4.
   CONTROL (must fire): same window with rank1 status set to VERIFIED_BOUNDED on a copy -> selection must become rank 1. If it does not change, the probe cannot see the rule: UNVERIFIED.
C3 blind order: MAAT verdict comment 7937202020 (RELEVANT on rank1, PARTIAL on selected) is created before the comparison 7937210902 and before receipt was shown; CONFIRM iff timestamps order and verdict words match.
C4 GATE_REFUSED: re-run attempt3/gate_arms.py offline on copies; CONFIRM iff arm A refuses and arm B (control) admits.
C5 pool: "84 of about 240 cards VERIFIED_BOUNDED". CONFIRM iff count of status==VERIFIED_BOUNDED among cards/*.json at b8123b0c is 84 (+-2) and total within 220-250; otherwise NOT_CONFIRMED on C5 only.
Transfer claim (rank-then-filter can leave output unchanged when ranker improves) is a generalisation: checked only as the mechanism shown in C1+C2+control, not across other pipelines.
