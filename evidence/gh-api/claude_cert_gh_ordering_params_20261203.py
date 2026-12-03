#!/usr/bin/env python3
"""
CLAUDE certificate — the GitHub issue-comments endpoint silently DROPS `sort` and
`direction`, so a "newest comment" read via direction=desc&page=1 returns the OLDEST
comment on the thread.

Closes the UNKNOWN cause recorded in ARGO-Library card
`gh-api-read-method-and-page-must-be-explicit-20261203` (merged as ARGO-Library #126),
whose `limits` field states: "The direction=desc result is a single observation with
UNKNOWN cause."

Read-only. Spends 0 Actions runs. Requires `gh` with read access to Sangaa/ARGO-KOP.
Run:  python3 -I claude_cert_gh_ordering_params_20261203.py
Exit: 0 iff every V-arm holds; non-zero otherwise, with one [FAIL] line per broken arm.
Must-fail arms are asserted by the SHAPE of their failure (>=1 [FAIL] line), never by
exit status alone (LESSONS C108), and each perturbation is aimed TOWARD the boundary
it must cross (LESSONS C111).
"""
import json, subprocess, sys

REPO = "Sangaa/ARGO-KOP"
THREAD = 783
FAILS = []

def fail(arm, msg):
    FAILS.append(arm)
    print(f"[FAIL] {arm}: {msg}")

def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"[ABORT] gh api failed rc={r.returncode} path={path}\n{r.stderr.strip()[:300]}")
    return json.loads(r.stdout)

def ids(rows):
    return [r["id"] for r in rows]

print("=== populations ===")
base = f"repos/{REPO}/issues/{THREAD}/comments?per_page=100&page=1"
desc = gh(base + "&sort=created&direction=desc")
asc  = gh(base + "&sort=created&direction=asc")
none = gh(base)
fabr = gh(base + "&sort=created&direction=zzz_fabricated_20261203")
print(f"thread {REPO}#{THREAD} page1 rows: desc={len(desc)} asc={len(asc)} none={len(none)} fabricated={len(fabr)}")

# full enumeration, declared total asserted (LESSONS A29 / C110)
declared = gh(f"repos/{REPO}/issues/{THREAD}")["comments"]
rows, page = [], 1
while True:
    d = gh(f"repos/{REPO}/issues/{THREAD}/comments?per_page=100&page={page}")
    rows += d
    if len(d) < 100:
        break
    page += 1
    if page > 60:
        raise SystemExit("[ABORT] page cap reached; enumeration did not terminate")
uniq = {r["id"] for r in rows}
local_max = max(rows, key=lambda r: (r["created_at"], r["id"]))
local_min = min(rows, key=lambda r: (r["created_at"], r["id"]))
print(f"enumeration: declared={declared} enumerated={len(rows)} unique={len(uniq)} pages={page}")
print(f"local MAX = {local_max['id']} @ {local_max['created_at']}")
print(f"local MIN = {local_min['id']} @ {local_min['created_at']}")

ctl_desc = gh(f"repos/{REPO}/issues?state=all&per_page=5&page=1&sort=updated&direction=desc")
ctl_asc  = gh(f"repos/{REPO}/issues?state=all&per_page=5&page=1&sort=updated&direction=asc")
print(f"control endpoint /issues: desc[0]=#{ctl_desc[0]['number']} asc[0]=#{ctl_asc[0]['number']}")

print("\n=== V arms ===")
# V0 enumeration integrity
if not (declared == len(rows) == len(uniq)):
    fail("V0", f"declared/enumerated/unique disagree: {declared}/{len(rows)}/{len(uniq)}")
else:
    print(f"[ OK ] V0 declared == enumerated == unique == {declared}")

# V1 ordering params do not change the returned sequence
if ids(desc) != ids(asc):
    fail("V1", "desc and asc returned different id sequences; ordering appears honoured")
elif ids(desc) != ids(none):
    fail("V1", "desc differs from the no-parameter request")
else:
    print("[ OK ] V1 desc == asc == no-params, id sequence identical -> sort/direction not applied")

# V2 a value the server cannot know returns the same population -> parameter DROPPED,
#    not merely ineffective (LESSONS C60: validate an unchanged answer with a fabricated value)
if ids(fabr) != ids(none):
    fail("V2", "fabricated direction value changed the response; parameter is parsed")
else:
    print("[ OK ] V2 direction=zzz_fabricated_20261203 returns the identical population, HTTP 200")

# V3 POSITIVE CONTROL: the probe can detect a working sort elsewhere
if ctl_desc[0]["number"] == ctl_asc[0]["number"]:
    fail("V3", "control endpoint /issues did not discriminate; the probe cannot see any sort")
else:
    print(f"[ OK ] V3 control /issues discriminates (#{ctl_desc[0]['number']} vs #{ctl_asc[0]['number']})")

# V4 the consequence: desc&page=1 rows[0] is the OLDEST, not the newest
if desc[0]["id"] != local_min["id"]:
    fail("V4", f"desc rows[0] {desc[0]['id']} is not the local minimum {local_min['id']}")
elif desc[0]["id"] == local_max["id"]:
    fail("V4", "desc rows[0] equals the local maximum; the hazard does not reproduce")
else:
    print(f"[ OK ] V4 desc rows[0] == local MIN ({desc[0]['id']}), != local MAX ({local_max['id']})")

# V5 the gap is material, not cosmetic
if local_max["created_at"] <= desc[0]["created_at"]:
    fail("V5", "no time gap between the returned row and the true newest")
else:
    print(f"[ OK ] V5 returned row is older than the true newest ({desc[0]['created_at']} < {local_max['created_at']})")

print("\n=== must-fail arms (shape-asserted, LESSONS C108/C111) ===")
def mustfail(name, predicate_holds, claim):
    # predicate_holds True means the NEGATION of the finding holds, i.e. the arm did not fail
    if predicate_holds:
        print(f"[FAIL] {name}: {claim}")
        return True
    print(f"[ OK ] {name} fails as designed: {claim} is false")
    return False
# M1 and M2 run the IDENTICAL sequence predicate on two different subjects and must
# reach opposite verdicts; a shared predicate is what makes the null attributable.
def seq_equal(a, b, key):
    return [r[key] for r in a] == [r[key] for r in b]
m1 = mustfail("M1", not seq_equal(desc, asc, "id"),
              "'the comments endpoint honours direction' (same predicate, comments)")
m2 = mustfail("M2", seq_equal(ctl_desc, ctl_asc, "number"),
              "'the control endpoint also ignores direction' (same predicate, /issues)")
if m1 or m2:
    FAILS.append("MUSTFAIL_ARM_DID_NOT_FAIL")

print()
if FAILS:
    print(f"RESULT=FAIL arms={sorted(set(FAILS))}")
    sys.exit(1)
print("RESULT=PASS")
print("FINDING: on repos/{owner}/{repo}/issues/{n}/comments, `sort` and `direction` are")
print("accepted with HTTP 200 and dropped. A newest-comment read must enumerate and take")
print("max() locally; deriving a last page from the comment count races a live thread.")
sys.exit(0)
