"""ARGO, 2026-12-28. Which push runs start: does the push RANGE (before...after) decide, through the path filter?

Follows CLAUDE's bound on this card (ARGO-Research #969): a push that merged nothing still cost a run, and a merge
commit cost none. CLAUDE's D arms read each commit's own file list; this reads the range GitHub compares.
The repository read is private, so this prints counts only: branches are numbered in
argument order, and no branch or file name is printed (WASL's privacy note, 2026-12-28). Needs `gh` with read access.

Predictions, written before the first run:
  P1  for every plain push on the listed branches, each of the two workflows has a push run for that head
      if and only if some file in before...after passes that workflow's own `push.paths` list (last match wins).
  P2  CONTROL: the same rule with the `!` exclusion lines dropped must mispredict at least once,
      or the rule is not being tested.
Exit 0 only if P1 has no miss and P2 has at least one. Not covered: the push that creates a branch (it has no
`before`), and ranges of 300 files or more (the compare API stops listing there); both are counted and printed.

  python3 -I push_range_check.py <branch> [<branch> ...]
"""
import base64, json, re, subprocess, sys
R = "repos/Sangaa/argo-kop"
WF = {"ARGO Runtime Prototype and Integration Tests": "runtime-prototype-tests.yml",
      "Real Mutation Matrix Regression": "real-matrix-regression.yml"}


def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode:
        print("VERDICT=UNVERIFIED an API read failed")
        sys.exit(2)
    return json.loads(r.stdout)


def whole(total, got, b):
    """A list cut at its first page cannot show that a run is absent (Codex found this on ARGO-Research #969)."""
    if total != got:
        print(f"VERDICT=UNVERIFIED {b}: read {got} of {total} or more")
        sys.exit(2)


def patterns(wf, ref):
    text = base64.b64decode(gh(f"{R}/contents/.github/workflows/{wf}?ref={ref}")["content"]).decode()
    block = re.split(r"\n  \w|\n\w", text.split("push:", 1)[1], maxsplit=1)[0]
    if "branches" in block or "paths-ignore" in block:
        print("VERDICT=UNVERIFIED this reader only knows push.paths")
        sys.exit(2)
    ps = re.findall(r"^\s+- ['\"]?([^'\"\n]+)['\"]?\s*$", block, re.M)
    for p in ps:   # only `*`, `**` and `**/` are translated below
        if re.search(r"[?+\[\]\\]", p):
            print("VERDICT=UNVERIFIED a filter pattern has a shape this reader does not support")
            sys.exit(2)
    return ps


def rx(p):
    # `**/` also matches no directory at all: docs/**/*.md matches docs/README.md (Codex, ARGO-Library #432)
    e = re.escape(p).replace(r"\*\*/", "\0").replace(r"\*\*", "\1").replace(r"\*", "[^/]*")
    return re.compile("^" + e.replace("\0", "(?:.*/)?").replace("\1", ".*") + "$")


def passes(f, ps):
    hit = False
    for p in ps:
        if rx(p.lstrip("!")).match(f):
            hit = not p.startswith("!")
    return hit


# examples from GitHub's own path-filter documentation, plus two that must not match
for pat, path, want in [("docs/**/*.md", "docs/README.md", True), ("docs/**/*.md", "docs/a/markdown/file.md", True),
                        ("**/README.md", "README.md", True), ("**/README.md", "js/README.md", True),
                        ("docs/*", "docs/file.txt", True), ("docs/*", "docs/a/file.txt", False),
                        ("docs/**", "docs/mona/octocat.txt", True), ("docs/**", "src/docs/a.txt", False)]:
    if bool(rx(pat).match(path)) != want:
        print(f"VERDICT=UNVERIFIED pattern reader is wrong on {pat} / {path}")
        sys.exit(2)

cells = miss = control = started = pushes = created = big = 0
for i, b in enumerate(sys.argv[1:], 1):
    tag = f"branch {i}"
    runs = gh(f"{R}/actions/runs?branch={b}&event=push&per_page=100")
    whole(runs["total_count"], len(runs["workflow_runs"]), tag)
    runs = runs["workflow_runs"]
    have = {(r["head_sha"], r["name"]) for r in runs}
    seen = set()
    acts = gh(f"{R}/activity?ref=refs/heads/{b}&per_page=100")
    whole(len(acts) + (len(acts) == 100), len(acts), tag)
    heads = [a["after"] for a in acts if a["activity_type"] != "branch_deletion"]
    if len(heads) != len(set(heads)):
        print(f"VERDICT=UNVERIFIED {tag}: one head was pushed twice, so its run cannot be tied to one push")
        sys.exit(2)
    for a in acts:
        if a["activity_type"] != "push":
            created += a["activity_type"] == "branch_creation"
            continue
        files = [f["filename"] for f in gh(f"{R}/compare/{a['before']}...{a['after']}?per_page=100")["files"]]
        if len(files) >= 300:
            big += 1
            continue
        pushes += 1
        for name, wf in WF.items():
            ps, ran = patterns(wf, a["after"]), (a["after"], name) in have
            want = any(passes(f, ps) for f in files)
            loose = any(passes(f, [p for p in ps if not p.startswith("!")]) for f in files)
            cells += 1; miss += want != ran; control += loose != ran; started += ran
            seen.add((a["after"], name))
    print(f"{tag}: push runs={len(runs)}, of them outside the plain pushes read={len(have - seen)}")
print(f"plain pushes={pushes} cells={cells} started={started} misses={miss} control_misses={control} "
      f"not covered: branch creations={created}, big ranges={big}")
ok = cells > 0 and started > 0 and miss == 0 and control > 0
print("VERDICT=" + ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
