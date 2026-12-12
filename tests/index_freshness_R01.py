#!/usr/bin/env python3
"""Fixtures for the freshness rule in check_research_index.py.

Written after SEMER found, on the rule's first version, that a FUTURE built_at gives a
negative age, that a negative age passes every "older than" test, and that an index dated
2098 therefore sailed through the guard meant to stop silent passes.

Rewritten after WASL's review of #134: the first version computed the verdict itself --
`if age < -SKEW: ... elif age > STALE: ...` -- which is a copy of the decision, not the
decision. A copy passes even when the real rule is deleted, so it tested nothing that
mattered. Every case below now runs `check_research_index.main()` against a temporary
index file and reads its real exit code, and the mutation control removes the rejection
branch from the module's own source and proves the cases stop failing.

Run: python3 -I tests/index_freshness_R01.py   ->  RESULT=PASS / exit 0
"""
import contextlib
import datetime
import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile

# This file lives in tests/ so that the CI runner's glob (tests/*_R[0-9][0-9].py)
# finds it. WASL's review of #134: as tools/test_check_research_index.py it was
# outside that glob, so CI never ran it -- a self-check that only runs when its
# author remembers is not a check.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import check_research_index as c  # noqa: E402

NOW = datetime.datetime.now(datetime.timezone.utc)
FAILS = []
SRC = pathlib.Path(c.__file__)


def index_doc(hours_ago=None, built_at=None):
    """A structurally valid index whose only variable is built_at."""
    if built_at is None:
        built_at = (NOW - datetime.timedelta(hours=hours_ago)).isoformat().replace("+00:00", "Z")
    return {
        "schema": "ARGO-RESEARCH-INDEX/V1",
        "source_repository": "Sangaa/ARGO-Research",
        "source_commit": "ee147b1de8ac187a52aaf6898dfc1fe0b0d5af59",
        "built_at": built_at,
        "match_basis": "token_set_of_whole_document",
        # The checker also requires an input_source and the full per-document field
        # set. Section E caught their absence on the first run of this harness: the
        # fixture failed for reasons that had nothing to do with freshness, which
        # would have made every "pass" case below a false negative.
        "input_source": "committed_blobs",
        "document_count": 1,
        "scope_note": "fixture",
        "documents": [{"path": "fixture.md", "title": "Fixture",
                       "headings": ["Fixture"], "excerpt": "a fixture document",
                       "url": "https://example.invalid/fixture.md",
                       "tokens": ["fixture"]}],
    }


def run(module, doc):
    """Drive module.main() against a temp index with no research checkout available.

    Returns (exit_code, stdout). sys.argv and ARGO_RESEARCH_PATH are both cleared so
    git_head() finds nothing and the freshness branch under test is the one taken.
    """
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "research_index.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        saved_index, saved_argv = module.INDEX, sys.argv
        saved_env = os.environ.pop("ARGO_RESEARCH_PATH", None)
        saved_root = module.ROOT
        module.INDEX = path
        # ROOT.parent/"argo-research" must not exist, or head would be found.
        module.ROOT = pathlib.Path(d) / "nowhere" / "root"
        sys.argv = ["check_research_index.py"]
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = module.main()
        finally:
            module.INDEX, module.ROOT, sys.argv = saved_index, saved_root, saved_argv
            if saved_env is not None:
                os.environ["ARGO_RESEARCH_PATH"] = saved_env
        return rc, buf.getvalue()


def load_mutant(drop_marker):
    """Import a copy of the module with the branch containing `drop_marker` removed.

    The branch is found by its marker line and cut to the start of the next sibling
    `elif`/`else` at the same indentation, so the mutation is the rule's removal and
    nothing else. Raises if the marker is absent or the cut leaves invalid source.
    """
    lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)
    hits = [i for i, L in enumerate(lines) if drop_marker in L]
    if len(hits) != 1:
        raise AssertionError(f"marker {drop_marker!r} matched {len(hits)} lines, need exactly 1")
    start = hits[0]
    indent = len(lines[start]) - len(lines[start].lstrip())
    end = start + 1
    while end < len(lines):
        s = lines[end].lstrip()
        if s and (len(lines[end]) - len(s)) == indent and s.startswith(("elif ", "else:")):
            break
        end += 1
    else:
        raise AssertionError("no sibling elif/else found after the dropped branch")
    mutated = "".join(lines[:start] + lines[end:])
    spec = importlib.util.spec_from_loader("mutant_check", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = str(SRC)
    exec(compile(mutated, str(SRC), "exec"), mod.__dict__)
    return mod


def case(name, want_rc, doc, must_mention=None):
    rc, out = run(c, doc)
    if rc != want_rc:
        FAILS.append(f"{name}: expected exit {want_rc}, got {rc}\n    output: {out.strip()[-300:]}")
        print(f"  FAIL  {name}")
        return
    if must_mention and must_mention not in out:
        FAILS.append(f"{name}: output did not mention {must_mention!r}; said: {out.strip()[-300:]}")
        print(f"  FAIL  {name}")
        return
    print(f"  ok    {name}")


print("A. SEMER's cases, driven through the real main()")
case("an index dated 2098 must FAIL", 1, index_doc(built_at="2098-01-01T00:00:00Z"),
     must_mention="in the FUTURE")
case("24h in the future must FAIL", 1, index_doc(hours_ago=-24), must_mention="in the FUTURE")

print()
print("B. the two bounds, exercised either side of the line")
case("just inside the age limit passes", 0, index_doc(hours_ago=c.STALE_AFTER_HOURS - 0.5),
     must_mention="AGE_POLICY")
case("just outside the age limit fails", 1, index_doc(hours_ago=c.STALE_AFTER_HOURS + 0.5),
     must_mention="limit")
case("inside the clock-skew tolerance passes", 0,
     index_doc(hours_ago=-(c.SKEW_TOLERANCE_HOURS - 0.5)), must_mention="AGE_POLICY")
case("outside the clock-skew tolerance fails", 1,
     index_doc(hours_ago=-(c.SKEW_TOLERANCE_HOURS + 0.5)), must_mention="in the FUTURE")

print()
print("C. an unreadable built_at is a failure, not a skip")
case("built_at 'not-a-date' must FAIL", 1, index_doc(built_at="not-a-date"),
     must_mention="unreadable")

print()
print("D. mutation control: with the rejection branch deleted from the source, the cases pass")
try:
    mutant = load_mutant("elif age < -SKEW_TOLERANCE_HOURS")
except AssertionError as e:
    FAILS.append(f"mutation could not be constructed: {e}")
    print(f"  FAIL  mutation setup: {e}")
else:
    leaked = []
    for label, doc in (("2098", index_doc(built_at="2098-01-01T00:00:00Z")),
                       ("-24h", index_doc(hours_ago=-24))):
        rc, _ = run(mutant, doc)
        if rc == 0:
            leaked.append(label)
    if len(leaked) == 2:
        print("  ok    without the branch both future-dated indexes exit 0 -> the rule is load-bearing")
    else:
        FAILS.append(f"mutation: expected both future cases to pass without the rule, "
                     f"got {leaked or 'neither'}")
        print("  FAIL  mutation control did not reproduce the original defect")
    rc, out = run(c, index_doc(built_at="2098-01-01T00:00:00Z"))
    if rc == 1 and "in the FUTURE" in out:
        print("  ok    the unmutated module still refuses it -> the mutation did not leak")
    else:
        FAILS.append("the real module stopped refusing the 2098 index after the mutation ran")
        print("  FAIL  mutation leaked into the real module")

print()
print("E. the harness itself must be able to fail")
_rc, _out = run(c, index_doc(hours_ago=1))
if _rc != 0:
    FAILS.append("a one-hour-old index should pass; the harness is not exercising main() correctly")
    print("  FAIL  harness sanity")
elif "AGE_POLICY" not in _out:
    FAILS.append("the freshness branch under test was not the one taken (no AGE_POLICY line)")
    print("  FAIL  harness took the wrong branch")
else:
    print("  ok    a fresh index passes through the same path, so the failures above are the rule's")

print()
if FAILS:
    for f in FAILS:
        print("FAIL  " + f)
    print("\nRESULT=FAIL")
    raise SystemExit(1)
print("RESULT=PASS -- every case ran the real checker, and deleting its rejection rule breaks them.")
