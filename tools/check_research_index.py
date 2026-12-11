#!/usr/bin/env python3
"""
Is the Library's research index still telling the truth?

The index is a snapshot of Sangaa/ARGO-Research at one commit. A snapshot goes
stale silently: searches keep returning results, and the results quietly
describe a repository that has moved. That is worse than no index, because a
seat trusts what it is shown.

This check fails when the index is missing a declared field, when it is empty,
when its shape does not match what search.py reads, and -- when a local
research checkout is reachable -- when the indexed commit is not that
checkout's HEAD. It does NOT reach the network: a tree it cannot see is
reported as unverified, never as fresh.

An unverified index used to pass. On 2026-12-11 the index on main was found
pinned 15 commits behind ARGO-Research, having sat that way since 2026-12-07,
while every run of this check printed UNVERIFIED and exited 0. The check was
honest and the honesty was read as a pass.

So freshness that cannot be verified is now bounded by AGE, which needs no
network and no checkout: an index whose own built_at is older than
STALE_AFTER_HOURS and whose commit identity could not be checked is a FAIL.
A recently built one still passes with the warning. The rule catches exactly
the case that occurred -- an index nobody verified, quietly ageing.

    python3 -I tools/check_research_index.py [path-to-ARGO-Research]
"""
import datetime, json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index" / "research_index.json"
STALE_AFTER_HOURS = 48   # how long an unverified index may go unchecked
SKEW_TOLERANCE_HOURS = 1  # a built_at this far ahead is clock skew; further is a fault
REQUIRED = ("schema", "source_repository", "source_commit", "built_at",
            "match_basis", "document_count", "scope_note", "documents")
DOC_FIELDS = ("path", "title", "headings", "tokens", "excerpt", "url")


def git_head(root):
    try:
        r = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=60, check=True)
        return r.stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return None


def index_age_hours(built_at):
    """Age of the index from its own built_at. Local only: no network, no checkout."""
    if not built_at:
        return None
    try:
        s = str(built_at).replace("Z", "+00:00")
        then = datetime.datetime.fromisoformat(s)
        if then.tzinfo is None:
            then = then.replace(tzinfo=datetime.timezone.utc)
        return (datetime.datetime.now(datetime.timezone.utc) - then).total_seconds() / 3600.0
    except (ValueError, TypeError):
        return None


def main():
    fail = []
    if not INDEX.is_file():
        print(f"RESEARCH_INDEX=ABSENT  {INDEX}")
        print("  Card search still works. Research search returns nothing until")
        print("  tools/build_research_index.py has been run.")
        return 0                      # absent is a state, not a defect

    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    for k in REQUIRED:
        if k not in idx:
            fail.append(f"MISSING_FIELD {k}")
    docs = idx.get("documents") or []
    if not docs:
        fail.append("EMPTY_INDEX no documents")
    if idx.get("document_count") != len(docs):
        fail.append(f"COUNT_MISMATCH declared {idx.get('document_count')}, actual {len(docs)}")
    if idx.get("match_basis") != "token_set_of_whole_document":
        fail.append(f"MATCH_BASIS is {idx.get('match_basis')!r}; search.py reads whole-document "
                    f"token sets, so an excerpt-based index would silently narrow every query")
    for d in docs[:len(docs)]:
        missing = [f for f in DOC_FIELDS if f not in d]
        if missing:
            fail.append(f"DOC_MISSING {d.get('path','<no path>')}: {', '.join(missing)}")
            break
    # The guarantee: the index holds only bytes the commit it names actually
    # contains. There are two ways to meet it, and an index must say which.
    #
    #   committed_blobs -- the builder read blobs out of the pinned commit, so
    #                      the working tree cannot leak in at all. Strictly
    #                      stronger: prevention rather than detection. This is
    #                      HERMUZ's R16 design (Library #107/#108).
    #   working_tree    -- the builder read files from disk and recorded whether
    #                      the tree was clean. Weaker, and only as good as the
    #                      status check.
    #
    # Stated this way because the first version demanded source_tree_clean
    # outright, which would have FAILED EVERY INDEX built the stronger way --
    # measured, not guessed: resolving #107+#108 onto this main crashed the
    # builder with KeyError('source_tree_clean') and then failed the checker
    # with NO_TREE_STATE on a perfectly sound index.
    src = idx.get("input_source")
    if src == "committed_blobs":
        pass
    elif src == "working_tree" or "source_tree_clean" in idx:
        if idx.get("source_tree_clean") is False:
            fail.append(
                f"BUILT_FROM_DIRTY_TREE {len(idx.get('source_tree_dirty_paths') or [])} "
                f"path(s) differed from the commit this index names, so it holds bytes "
                f"that commit does not contain")
        elif "source_tree_clean" not in idx:
            fail.append("WORKING_TREE_WITHOUT_STATE declared input_source=working_tree "
                        "but did not record whether the tree was clean")
    else:
        fail.append("NO_INPUT_SOURCE this index does not say whether it was built from "
                    "committed blobs or from a working tree, so it cannot say whether it "
                    "holds uncommitted bytes; rebuild it")

    empty = [d["path"] for d in docs if not d.get("tokens")]
    if empty:
        fail.append(f"NO_TOKENS {len(empty)} document(s) indexed with an empty token set, "
                    f"e.g. {empty[0]}")

    arg = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("ARGO_RESEARCH_PATH")
    cand = pathlib.Path(arg) if arg else ROOT.parent / "argo-research"
    head = git_head(cand) if cand.is_dir() else None
    print(f"indexed commit   {idx.get('source_commit')}")
    print(f"built at         {idx.get('built_at')}")
    print(f"documents        {len(docs)}")
    if head is None:
        print(f"freshness        UNVERIFIED -- no research checkout at {cand}")
        print("                 The index may be current or stale; this check cannot tell,")
        print("                 and does not claim it is fresh.")
        age = index_age_hours(idx.get("built_at"))
        if age is None:
            fail.append("built_at is unreadable, so the index's age cannot bound its freshness")
        elif age < -SKEW_TOLERANCE_HOURS:
            # A future built_at makes the age negative, and a negative age passes every
            # "older than" test. Found by SEMER on the first version of this rule: an
            # index dated 2098 sailed through. An age bound that a bad clock can switch
            # off is not a bound.
            fail.append(
                f"built_at is {-age:.0f}h in the FUTURE (skew tolerance "
                f"{SKEW_TOLERANCE_HOURS}h): the age bound cannot be applied to it, and a "
                f"negative age must never stand in for a fresh one")
        elif age > STALE_AFTER_HOURS:
            fail.append(
                f"UNVERIFIED and {age:.0f}h old (limit {STALE_AFTER_HOURS}h): freshness has "
                f"not been checked against a research tree since it was built. Pass a checkout "
                f"path or set ARGO_RESEARCH_PATH, or rebuild with tools/build_research_index.py")
        else:
            print(f"                 built {age:.0f}h ago, within the {STALE_AFTER_HOURS}h "
                  f"limit for an unverified index.")
            print("freshness_basis  AGE_POLICY -- not verified against any research tree")
    elif head != idx.get("source_commit"):
        fail.append(f"STALE indexed {idx.get('source_commit')[:12]} but {cand} is at {head[:12]}")
        print(f"freshness        STALE -- rebuild with tools/build_research_index.py")
    else:
        print(f"freshness        current with {cand}")
        print("freshness_basis  VERIFIED_IDENTITY -- indexed commit equals that checkout's HEAD")

    if fail:
        print(f"\nRESEARCH_INDEX=FAIL ({len(fail)})")
        for f in fail:
            print("  -", f)
        return 1
    print("\nRESEARCH_INDEX=PASS")
    print("SCOPE: the index's shape, completeness and commit identity. It says")
    print("  nothing about whether any indexed document is correct, current in")
    print("  substance, or relevant to any query.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
