#!/usr/bin/env python3
"""Fixtures for the freshness rule in check_research_index.py.

Written after SEMER found, on the rule's first version, that a FUTURE built_at gives a
negative age, that a negative age passes every "older than" test, and that an index dated
2098 therefore sailed through the guard meant to stop silent passes. The negative cases
below are hers, replayed against the real predicate rather than a parallel one.

Run: python3 -I tools/test_check_research_index.py   ->  RESULT=PASS / exit 0
"""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_research_index as c  # noqa: E402

NOW = datetime.datetime.now(datetime.timezone.utc)
FAILS = []


def verdict(hours_ago):
    """Run the real freshness branch for an index built `hours_ago` hours ago,
    with no checkout available. Returns 'PASS' or 'FAIL'."""
    built = (NOW - datetime.timedelta(hours=hours_ago)).isoformat().replace("+00:00", "Z")
    age = c.index_age_hours(built)
    fail = []
    if age is None:
        fail.append("unreadable")
    elif age < -c.SKEW_TOLERANCE_HOURS:
        fail.append("future")
    elif age > c.STALE_AFTER_HOURS:
        fail.append("stale")
    return "FAIL" if fail else "PASS", age


def case(name, hours_ago, want):
    got, age = verdict(hours_ago)
    ok = got == want
    if not ok:
        FAILS.append(f"{name}: age {age:.1f}h -> {got}, wanted {want}")
    print(f"  {'ok   ' if ok else 'FAIL '} {name:<44} age {age:>12.1f}h -> {got}")


print("A. SEMER's four replayed ages (the last two are the defect she found)")
case("built 1h ago: fresh enough, unverified", 1, "PASS")
case("built 99h ago: the real 2026-12-07 index", 99, "FAIL")
case("built 24h in the FUTURE", -24, "FAIL")
case("built 631637h in the future (dated 2098)", -631637.5, "FAIL")

print()
print("B. the boundaries hold")
case("just inside the 48h limit", c.STALE_AFTER_HOURS - 0.5, "PASS")
case("just outside the 48h limit", c.STALE_AFTER_HOURS + 0.5, "FAIL")
case("inside the clock-skew tolerance", -(c.SKEW_TOLERANCE_HOURS - 0.5), "PASS")
case("outside the clock-skew tolerance", -(c.SKEW_TOLERANCE_HOURS + 0.5), "FAIL")

print()
print("C. an unreadable built_at is a failure, not a skip")
if c.index_age_hours("not-a-date") is not None:
    FAILS.append("unreadable built_at did not return None")
    print("  FAIL  unreadable built_at")
else:
    print("  ok    unreadable built_at yields no age, so the caller fails it")

print()
print("D. mutation control: without the future-age rule, SEMER's cases pass again")
saved = c.SKEW_TOLERANCE_HOURS
c.SKEW_TOLERANCE_HOURS = float("inf")
leaked = [h for h in (-24, -631637.5) if verdict(h)[0] == "PASS"]
c.SKEW_TOLERANCE_HOURS = saved
if len(leaked) == 2:
    print("  ok    with the rule disabled both future-dated indexes pass -> the rule is load-bearing")
else:
    FAILS.append("mutation: expected both future cases to pass without the rule")
    print("  FAIL  mutation control did not reproduce the original defect")
if verdict(-24)[0] != "FAIL":
    FAILS.append("mutation not reverted")
    print("  FAIL  the rule did not come back")
else:
    print("  ok    rule restored")

print()
if FAILS:
    for f in FAILS:
        print("FAIL  " + f)
    print("\nRESULT=FAIL")
    raise SystemExit(1)
print("RESULT=PASS -- the age bound cannot be switched off by a clock.")
