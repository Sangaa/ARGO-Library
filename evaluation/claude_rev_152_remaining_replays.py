"""Re-execute the two #152 experiments CLAUDE's #156 left unreplayed.

Usage:
    python3 -I claude_rev_152_remaining_replays.py <ARGO-Research checkout> <review.py>

<review.py> is the invalid-retry probe HORUS preserved in
ARGO-Research#406/7760664031 (first fenced block). It is not tracked in any tree,
so it must be handed in -- and it authenticates itself: this file refuses unless
the supplied bytes hash to the Git blob id the card anchors.

Exit 0 only if every check passed. Exit 1 on a failed check. Exit 2 UNVERIFIED
when an argument is missing or an input is not the pinned object, so that a
verdict is never printed over something that was not read. Prints no absolute
path on stdout.
"""
import hashlib, pathlib, shutil, subprocess, sys, tempfile

# Pinned by the two cards under review, at ARGO-Research main 2b3352fd7b97.
TRACKED = {
    "tools/continuity_recovery/hermuz_r30.py":            "a219867049ac259f6d4855408bd2d4714b542a96",
    "tools/continuity_recovery/hermuz_r31.py":            "fb4cbff68e2deb90890d25204c76790efa0fea76",
    "tools/continuity_recovery/hermuz_r31_text_guard.py": "0a476eb28452ce4c7f35ca3f6d8b40cc31487b22",
    "horus-cycle-exchange/r14-metric-checks/r14_rank.py":        "72609afb2cf3ed86fb21c9866cbc64bed962530e",
    "horus-cycle-exchange/r14-metric-checks/r14_rank.jsonl":     "9ee2b8199973a3690ad2e909ff54ae5257939f54",
    # The drivers and the score artifacts, pinned to the ids the lane README
    # declares, because a replay that does not authenticate the thing it runs
    # can certify a driver that merely echoes the pinned log. Raised by an
    # external reviewer against the first version of this file.
    "horus-cycle-exchange/r14-metric-checks/test_r14_rank.py":   "fbd5803f6141fdfc41503f27779df95549639c7f",
    "horus-cycle-exchange/r14-metric-checks/test_r14_score.py":  "6538d79a7aacfdc54cb89f138591ef2daecb404a",
    "horus-cycle-exchange/r14-metric-checks/r14_score.py":       "c5da12c65620dab0d937261482399d364ad42fd6",
    "horus-cycle-exchange/r14-metric-checks/r14_score.jsonl":    "aaa132e9ffad1661464405ecca79abc0cdefdd19",
}
RETRY_MODULES = [
    "tools/continuity_recovery/hermuz_r30.py",
    "tools/continuity_recovery/hermuz_r31.py",
    "tools/continuity_recovery/hermuz_r31_text_guard.py",
]
PROBE_BLOB = "118a19260eea468aac643c23e4da86ba4094a9a4"   # review.py, from the comment
LOG_BLOB   = "2a9b4eaeac208f47dff23debaedcd1a4f8a6512f"   # review.jsonl, from the comment
STDOUT_SHA = "369c7f6aa32ec913f7381b92bd4c92a4deeec66df17e78225faf3b2d51e01d69"
SOURCE_SHA = "cc322c2dbf2544943e17cd830a49a497258037a841eec50d89b8829eed803800"

fails = []
def check(name, ok, detail=""):
    print(("[ OK ] " if ok else "[FAIL] ") + name + (("  " + detail) if detail else ""))
    if not ok:
        fails.append(name)

def unverified(why):
    print("UNVERIFIED: " + why)
    print("RESULT=UNVERIFIED")
    raise SystemExit(2)

def blob(raw):
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()

if len(sys.argv) != 3:
    unverified("usage: <ARGO-Research checkout> <review.py preserved in #406/7760664031>")
root = pathlib.Path(sys.argv[1]).resolve()
probe_src = pathlib.Path(sys.argv[2]).resolve()
if not root.is_dir() or not probe_src.is_file():
    unverified("a supplied path does not exist")

print("SUBJECT=ARGO-Library#152 cards invalid-retry and candidate-membership")
print("GAP=the two experiments #156 did not replay; named on #152 at 2026-12-17T07:47:34Z")

# ---------------------------------------------------------------- C1 identity
missing = []
for rel, want in TRACKED.items():
    p = root / rel
    if not p.is_file() or blob(p.read_bytes()) != want:
        missing.append(rel)
if len(TRACKED) == 0:
    unverified("no object was pinned")
check("C1 nine pinned anchors are byte-identical to the tracked files",
      not missing, "checked=%d mismatched=%d" % (len(TRACKED), len(missing)))
if missing:
    unverified("pinned anchors absent or changed: " + "; ".join(missing))

raw = probe_src.read_bytes()
if blob(raw) != PROBE_BLOB:
    unverified("the supplied review.py is not blob %s" % PROBE_BLOB[:12])
check("C2 supplied probe authenticates to the card's anchor",
      hashlib.sha256(raw).hexdigest() == SOURCE_SHA,
      "git blob and the author's declared SHA-256 both match")

# ---------------------------------------------- C3 replay of the invalid-retry probe
def stage(mutate=None):
    d = pathlib.Path(tempfile.mkdtemp(prefix="replay_"))
    (d / "review.py").write_bytes(raw)
    for rel in RETRY_MODULES:
        shutil.copy(root / rel, d / pathlib.Path(rel).name)
    if mutate:
        g = d / "hermuz_r31_text_guard.py"
        before = g.read_text()
        after = before.replace(*mutate)
        if after == before:
            unverified("mutation site not found in the text guard")
        g.write_text(after)
        r = d / "review.py"
        r.write_text(r.read_text().replace(blob(before.encode()), blob(after.encode())))
    return d

d = stage()
run = subprocess.run([sys.executable, "-I", "-B", "review.py"], cwd=d,
                     capture_output=True)
out = run.stdout
check("C3 the probe re-executes and its stdout is the card's log, byte for byte",
      run.returncode == 0 and not run.stderr and blob(out) == LOG_BLOB
      and hashlib.sha256(out).hexdigest() == STDOUT_SHA,
      "exit=%d stdout_blob=%s" % (run.returncode, blob(out)[:12]))
for line in out.decode().splitlines():
    print("  " + line)

# ------------------------------------------------------ C4/C5 the two arms
ARMS = [
    ("C4 arm: str-subclass guard widened to isinstance",
     ("type(event) is not str", "not isinstance(event, str)"),
     "class S(str): pass\nprint(operate(p, w, S('x')))"),
    ("C5 arm: UTF-8 encodability check removed",
     ("        try:\n            event.encode('utf-8')\n        except UnicodeEncodeError:\n"
      "            return 'INVALID_EVENT'\n", ""),
     "try:\n print(operate(p, w, '\\udfff'))\nexcept Exception as e: print(type(e).__name__)"),
]
LIVE = ("import sys, tempfile\nsys.path.insert(0, '.')\n"
        "from hermuz_r31 import setup\nfrom hermuz_r31_text_guard import operate\n"
        "d = tempfile.mkdtemp(); p = d + '/p'; w = d + '/w'; setup(p, w)\n")
for name, mut, probe in ARMS:
    d = stage(mut)
    live = subprocess.run([sys.executable, "-I", "-B", "-c", LIVE + probe], cwd=d,
                          capture_output=True, text=True)
    verdict = live.stdout.strip()
    # liveness first: the mutant must really stop refusing, whatever it does instead
    is_live = verdict not in ("", "INVALID_EVENT")
    r = subprocess.run([sys.executable, "-I", "-B", "review.py"], cwd=d, capture_output=True,
                       text=True)
    last = (r.stderr.strip().splitlines() or [""])[-1]
    check(name, is_live and r.returncode != 0,
          "mutant returns %r instead of INVALID_EVENT; probe exit=%d :: %s"
          % (verdict, r.returncode, last[:90]))

# ------------------------------------------- C6/C7 the R14 rank and score fixtures
r14 = root / "horus-cycle-exchange/r14-metric-checks"
DRIVER = 'import sys,runpy;sys.path.insert(0,".");runpy.run_path("%s")'
for name, test, log in (("C6 R14 rank fixture", "test_r14_rank.py", "r14_rank.jsonl"),
                        ("C7 R14 score fixture", "test_r14_score.py", "r14_score.jsonl")):
    r = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER % test], cwd=r14,
                       capture_output=True)
    want = (r14 / log).read_bytes()
    check("%s re-derives its committed log via the documented driver" % name,
          r.returncode == 0 and r.stdout == want,
          "exit=%d bytes=%d identical=%s" % (r.returncode, len(r.stdout), r.stdout == want))

# C8: why the log belongs to the driver and not to the pinned module
r = subprocess.run([sys.executable, "-B", "r14_rank.py"], cwd=r14, capture_output=True)
check("C8 the pinned r14_rank.py is a module with no entry point: empty stdout, exit 0",
      r.returncode == 0 and r.stdout == b"",
      "so the pinned log is the test driver's stdout, as the lane README states")

print("CHECKS=8 FAILED=%d" % len(fails))
if fails:
    print("FAILED: " + "; ".join(fails))
    print("RESULT=FAIL")
    raise SystemExit(1)
print("RESULT=BOTH REMAINING #152 EXPERIMENTS REPLAY")
