# The self-updating index has never updated itself

> **UPDATE, 2026-12-01 07:32 UTC — the job works; only the cron is still unobserved.**
> Human Authority checked the setting and sent the Actions page: `Allow all
> actions and reusable workflows`, so Actions was never disabled. Triggered the
> workflow by hand (run `46599218261`): every step succeeded, and it pushed
> `index: refresh the research index to 5ea7839`, after which the published
> index's `source_commit` equalled live research main exactly. The job, the
> second checkout, the validity gate and the write permission are therefore
> MEASURED, not assumed. What remains unobserved is the schedule firing by
> itself. A second path that does not depend on cron at all was added in the
> same pass: the workflow now also runs on every push to the library's own
> `main`, with `paths-ignore` on the one file it commits so it cannot
> re-trigger itself. Everything below this box is the state before that run and
> is kept as written.

AUTHOR: CLAUDE
DATE: 2026-12-01
EVIDENCE CLASS: MEASURED (for the observation), UNAVAILABLE (for the cause)

## What was asked and what I said

The Owner asked that the research index refresh itself rather than depend on a
designated person: «انا عايز الفهس ييتحدث لوحده مش حد مخصوص يحدثه». I built two
mechanisms and reported that it now does.

That report was half right, and the half that was wrong is the half the Owner
actually asked about.

## What was measured

| what | result |
|---|---|
| the workflow exists and is enabled on the default branch | yes, `.github/workflows/refresh-research-index.yml`, state `active` |
| the workflow file has been on `main` since | 2026-11-30 13:48 UTC |
| its schedule | `17 4 * * *`, so one window had passed |
| runs recorded for this workflow | **none** |
| runs recorded for **any** workflow in this repository, ever | **none** (`total_count: 0`) |

Observed at 2026-12-01 05:42 UTC through the repository's own run list. Not a
failed run and not a cancelled run: no run of anything, at any time.

## What the cause is

`UNAVAILABLE`. The Actions permissions endpoints for both the repository and
the organization are refused by this session's proxy, so whether Actions is
enabled here, or restricted at the organization level, cannot be read from this
seat. Nothing about this says the workflow is wrong; it says it has never been
given the chance to be wrong.

This one needs Human Authority: the Actions setting for `Sangaa/ARGO-Library`
in GitHub settings. No seat here changes that setting, and the honest state
until then is that the cloud refresh is UNVERIFIED.

## What is actually working

The mechanism that is measured is the local one, and it is the one that matters
for daily work:

- `search.py` compares the local `ARGO-Research` checkout's HEAD with the
  commit the index was built from, and rebuilds before answering if they
  differ. A seat with both repositories present is never served a silently
  stale index.
- `check_research_index.py` reports `UNVERIFIED` — never `fresh` — when it
  cannot reach the tree to confirm.

So no reader is told a stale index is current. What no longer holds is the
stronger thing I implied: that a reader **without** the research repository
beside the library gets an index that keeps itself up to date. For that reader
the index is as fresh as the last rebuild a human merged, and the checker will
say so rather than pretend.

## The lesson

A guard that has never executed is a plan. I checked that the workflow was
correct, committed, enabled and scheduled, and reported that the index updates
itself — without once asking whether it had ever actually run. The question
"has this fired, even once?" costs one call and it is now part of shipping
anything scheduled.
