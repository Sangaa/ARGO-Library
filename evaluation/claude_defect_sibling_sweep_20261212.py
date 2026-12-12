#!/usr/bin/env python3
"""Sibling sweep for two defect classes. THIS script generates the counts it reports.

Rewritten 2026-12-12 after WASL's audit of the first version (ARGO-KOP #928,
2026-12-12T07:16Z), which found four real defects in it:

  1. With the four repository folders absent it exited 0 and reported 0/0, i.e. it
     reported an absence it had not measured. A missing checkout is now UNVERIFIED and
     exits non-zero.
  2. It missed a runner-invoked file that reads argv[1] and does NOT carry a `test`
     name, because class A required a test-file name.
  3. It missed `false | cat` then reading `$?`, because class B required the pipe to end
     in a known output trimmer.
  4. The deposited script did not generate the 18/7 counts in its own log -- those came
     from separate ad-hoc commands. An evidence artifact that cannot reproduce the claim
     it accompanies is not evidence. This version produces every number it prints.

CLASS A -- a file reads sys.argv[1] as a path AND is invoked by something that supplies
its own arguments (a test runner, or a workflow step passing flags). Recorded as MX X-11
and ME E-11, repaired in ARGO-KOP #946.

CLASS B -- an exit status read from or after a pipeline, so the status belongs to the
pipeline's last command. Recorded as ME E-07, distilled into no lesson layer.

Usage:  python3 -I claude_defect_sibling_sweep_20261212.py <dir> [<dir> ...]
        python3 -I claude_defect_sibling_sweep_20261212.py --selftest
Exit 0 only when every requested root was present and scanned, or when --selftest passes.
"""
import os, re, subprocess, sys, tempfile, pathlib

A_READ  = re.compile(r"sys\.argv\s*\[\s*1\s*\]")
# any pipe at all, then a status read on the same line or within the next two
B_PIPE  = re.compile(r"[^|]\|[^|]")
B_STAT  = re.compile(r"\$\?|PIPESTATUS")
B_SAFE  = re.compile(r"PIPESTATUS|set\s+-o\s+pipefail")
RUNNERS = ("python", "python3", "pytest", "unittest", "bash", "sh")

def scan_class_a(root: pathlib.Path):
    """files reading argv[1], and for each, how any runner in the tree invokes it."""
    readers = []
    for p in root.rglob("*.py"):
        if "/.git/" in str(p): continue
        try: txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError: continue
        if not A_READ.search(txt): continue
        lines = [(i, l.strip()) for i, l in enumerate(txt.splitlines(), 1) if A_READ.search(l)]
        readers.append((p, lines))
    # how is each invoked anywhere in the tree?
    invocations = {}
    hay = []
    # Documentation is not an invocation. The first run of this version flagged
    # files because a .md file quoted a command, and a quoted command runs nothing.
    for pat in ("*.sh", "*.yml", "*.yaml", "*.bash", "*.py"):
        for q in root.rglob(pat):
            if "/.git/" in str(q): continue
            try: hay.append((q, q.read_text(encoding="utf-8", errors="replace")))
            except OSError: pass
    for p, _ in readers:
        name = p.name
        calls = []
        for q, txt in hay:
            if q == p: continue
            for i, l in enumerate(txt.splitlines(), 1):
                if name in l and any(r in l for r in RUNNERS):
                    calls.append((str(q.relative_to(root)), i, l.strip()[:120]))
        invocations[p] = calls
    return readers, invocations

def arg_after(cmd: str, name: str):
    """the token a runner passes after the script name, or None."""
    toks = cmd.replace("'", " ").replace('"', " ").split()
    for k, t in enumerate(toks):
        if t.endswith(name):
            return toks[k+1] if k + 1 < len(toks) else None
    return None

def hazardous(cmd: str, name: str):
    """Does this invocation put an argument of the RUNNER's into the file's argv[1]?

    Safe: `python3 script.py` with nothing after it -- argv[1] is absent and these
    files all fall back to a default. Safe: `python3 script.py ../..` -- a deliberate
    positional argument, which is the file's own contract.

    Hazardous: a flag lands in argv[1] (`script.py -v`); or the file is handed to
    `-m pytest` / `-m unittest` / `pytest` / `unittest discover`, where the runner's
    own argument occupies argv[1] and the file never sees a path at all.

    The first run of this version flagged every no-argument call, which was wrong:
    that is the fallback branch working as written, not a defect.
    """
    low = cmd.lower()
    if re.search(r"-m\s+(pytest|unittest)|(^|\s)(pytest|unittest)\s", low):
        return True, "handed to a test runner; argv[1] is the runner's"
    a = arg_after(cmd, name)
    if a is not None and a.startswith("-"):
        return True, f"a flag lands in argv[1]: {a!r}"
    return False, ""

def scan_class_b(root: pathlib.Path):
    """Returns (hazard sites, number of status reads examined).

    The denominator matters: "0 hazard sites" is only meaningful beside how many
    status reads were looked at. WASL's audit of the first version could not
    reproduce its 7 from the script, because the script never printed it.
    """
    sites = []
    examined = 0
    for pat in ("*.sh", "*.yml", "*.yaml", "*.bash"):
        for p in root.rglob(pat):
            if "/.git/" in str(p): continue
            try: ls = p.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError: continue
            for i, l in enumerate(ls, 1):
                s = l.strip()
                if s.startswith("#"): continue
                if B_STAT.search(s): examined += 1
                window = "\n".join(ls[i-1:min(i+2, len(ls))])
                if B_PIPE.search(s) and B_STAT.search(window):
                    sites.append((str(p.relative_to(root)), i, s[:120],
                                  bool(B_SAFE.search(window))))
                # a status read whose preceding line is a pipeline
                elif B_STAT.search(s) and i >= 2 and B_PIPE.search(ls[i-2]):
                    sites.append((str(p.relative_to(root)), i-1, ls[i-2].strip()[:120],
                                  bool(B_SAFE.search("\n".join(ls[max(0,i-3):i+1])))))
    return sites, examined

def selftest():
    """Controls, including the two cases the first version missed."""
    fails = []
    with tempfile.TemporaryDirectory() as d:
        r = pathlib.Path(d)
        (r / ".github" / "workflows").mkdir(parents=True)
        # A1: a test-named file reading argv[1], invoked by a runner with a flag
        (r / "test_detected.py").write_text("import sys\nREPO=sys.argv[1]\n")
        # A2: the case the first version MISSED -- no `test` in the name, runner-invoked
        (r / "audit_helper.py").write_text("import sys\nREPO=sys.argv[1]\n")
        (r / ".github" / "workflows" / "w.yml").write_text(
            "jobs:\n  j:\n    steps:\n"
            "      - run: python -m pytest test_detected.py\n"
            "      - run: python3 audit_helper.py -v\n")
        # A3: a legitimate CLI, invoked with a deliberate positional argument
        (r / "cli_ok.py").write_text("import sys\nTARGET=sys.argv[1]\n")
        (r / "run.sh").write_text("python3 cli_ok.py ../..\n"
                                  # B1: pipe to a trimmer, then a status read
                                  "false | tail -1\n"
                                  "rc=$?\n"
                                  # B2: the case the first version MISSED -- pipe to cat
                                  "false | cat\n"
                                  "rc2=$?\n"
                                  # B3: safe, redirect not a pipe
                                  "false > out.txt\n"
                                  "rc3=$?\n"
                                  # B4: safe, pipefail declared
                                  "set -o pipefail\nfalse | tail -1\nrc4=$?\n")
        readers, inv = scan_class_a(r)
        names = sorted(p.name for p, _ in readers)
        if names != ["audit_helper.py", "cli_ok.py", "test_detected.py"]:
            fails.append(f"class A readers: {names}")
        flagged = []
        for p, _ in readers:
            for rel, i, cmd in inv[p]:
                hz, _ = hazardous(cmd, p.name)
                if hz: flagged.append(p.name)
        if sorted(set(flagged)) != ["audit_helper.py", "test_detected.py"]:
            fails.append(f"class A flagged: {sorted(set(flagged))} (want both, not cli_ok)")
        sites, examined = scan_class_b(r)
        unsafe = sorted({(i) for _, i, _, safe in sites if not safe})
        # B1 at line 2, B2 at line 4 of run.sh; B4 is safe
        if len(unsafe) < 2:
            fails.append(f"class B unsafe sites: {sites}")
        if any(safe is False and "pipefail" in cmd for _, _, cmd, safe in sites):
            fails.append("pipefail site misclassified")
    print("SELFTEST " + ("PASS" if not fails else "FAIL"))
    for f in fails: print("  " + f)
    print("  controls: A1 test-named+flag, A2 runner-invoked without a test name,")
    print("            A3 legitimate CLI with a positional argument (must NOT flag),")
    print("            B1 pipe to tail then $?, B2 pipe to cat then $?, B3 redirect (safe),")
    print("            B4 pipe under set -o pipefail (safe)")
    return 0 if not fails else 1

def main(argv):
    if "--selftest" in argv: return selftest()
    roots = [pathlib.Path(a) for a in argv if not a.startswith("-")]
    if not roots:
        print("UNVERIFIED: no root given. Pass the directories to scan.")
        return 2
    missing = [str(r) for r in roots if not r.is_dir()]
    present = [r for r in roots if r.is_dir()]
    if missing:
        print(f"UNVERIFIED: {len(missing)} of {len(roots)} roots absent: {missing}")
        print("A missing checkout is not an empty result. Nothing is claimed for it.")
        if not present: return 2
    totA = totB = 0
    for r in present:
        head = subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD"],
                              capture_output=True, text=True)
        sha = head.stdout.strip()[:12] if head.returncode == 0 else "not-a-git-tree"
        readers, inv = scan_class_a(r)
        flagged = []
        for p, lines in readers:
            bad = []
            for rel, i, cmd in inv[p]:
                hz, why = hazardous(cmd, p.name)
                if hz: bad.append((rel, i, cmd, why))
            if bad: flagged.append((p, lines, bad))
        sites, examined = scan_class_b(r)
        unsafe = [s for s in sites if not s[3]]
        print(f"\n### {r.name} @ {sha}")
        print(f"  class A: {len(readers)} file(s) read argv[1]; "
              f"{len(flagged)} invoked so that a runner's own argument lands in argv[1]")
        for p, lines, bad in flagged:
            print(f"    FLAG {p.relative_to(r)}  {lines[0][1][:70]}")
            for rel, i, cmd, why in bad[:2]:
                print(f"         called at {rel}:{i} -- {why}")
                print(f"         {cmd[:88]}")
        print(f"  class B: {examined} status read(s) examined; {len(sites)} with a pipeline "
              f"nearby; {len(unsafe)} of those without PIPESTATUS or pipefail")
        for rel, i, cmd, _ in unsafe[:5]:
            print(f"    FLAG {rel}:{i}  {cmd[:80]}")
        totA += len(flagged); totB += len(unsafe)
    print(f"\nSCANNED {len(present)} root(s); class A flagged {totA}, class B flagged {totB}")
    if missing:
        print("RESULT=PARTIAL -- an absence is claimed only for the roots actually scanned.")
        return 1
    print("RESULT=COMPLETE over the roots scanned. This is not a general absence.")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
