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

## Confirmation of the second path, 2026-12-01 07:34 UTC

Merging the change that added the `push` trigger exercised it immediately, as
intended. Run `46599465933`, event `push`, head `5545c42a`: completed,
success.

The loop guard holds and is measured rather than argued: the run history shows
exactly two runs — the manual one and this push one — and no third. The push
run found the index already current and therefore committed nothing, so there
was no push of `index/research_index.json` to ignore; had there been one,
`paths-ignore` would have dropped it. Either way the chain terminates.

State after this:

| path | status |
|---|---|
| local self-heal in `search.py` when a research checkout is present | MEASURED, covered by tests |
| manual `workflow_dispatch` | MEASURED, one successful run that pushed a real refresh |
| `push` to the library's own `main` | MEASURED, one successful run, no loop |
| `schedule` (`17 4 * * *`) firing by itself | **still unobserved** |

Three of four paths measured. The remaining one is re-checked after the next
window; nothing now depends on it alone.

## Third state: the job prepares, a seat merges

The branch rule that now protects `main` refuses this job's push — correctly,
and measured: run `46618151166` rebuilt and validated the index and failed
only at `git push`, with `GH013: Repository rule violations found`.

The exemptions GitHub offers in that ruleset's bypass list are installed Apps,
roles, teams, users and deploy keys. **GitHub Actions is not among them**, so
the only route to a fully automatic push was a stored deploy key whose single
purpose is updating one generated file. Human Authority declined that trade:
«خليه يعمل واي حد يدمج» — let the job do the work and let a person merge it.

So the job now publishes its commit on `index/auto-refresh`, a branch the
ruleset does not cover, and stops there with a link in its own log.

It deliberately does **not** open the pull request itself. A pull request
opened with `GITHUB_TOKEN` does not trigger workflows, so the `tests` check
would never run on it, it could never satisfy the rule, and it would sit
unmergeable for ever while looking like a bug in the gate. Opened by a seat,
the gate runs normally.

That is the better property anyway, and worth stating plainly: **nothing in
this house is exempt from the gate, including the house's own robot.** The
index change is now reviewed and checked exactly like anyone else's.

| path | status |
|---|---|
| local self-heal in `search.py` when a research checkout is present | MEASURED, covered by tests |
| `push` to the library's own `main` triggering a rebuild | MEASURED |
| manual `workflow_dispatch` | MEASURED |
| the daily job writing to `main` by itself | **retired** — refused by the branch rule, and not restored |
| the daily job publishing a branch for a seat to merge | this change |
