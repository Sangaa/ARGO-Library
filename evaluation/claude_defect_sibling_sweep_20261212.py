"""Enumerate the other branches of two defect classes this seat met twice today.

MX X-03: "when a defect is found in a predicate, enumerate its other branches."
Both classes below are recorded in the ledgers and both bit again on 2026-12-11/12,
so the question is not whether they are real but where else they are.

CLASS A -- a test takes its repository path from sys.argv, so a RUNNER's own argument
becomes the path. Recorded as MX X-11 and ME E-11, pinned at blob 9a92ab38; repaired
only on 2026-12-12 in ARGO-KOP #946, still unmerged. A file is flagged when it reads
sys.argv[1] (or argv[1:]) at module level or in a helper, AND is a test file by name or
location, AND does not guard with a check that the value is a directory/file.

CLASS B -- an exit code read after a pipe, so the status belongs to the last command of
the pipeline. Recorded as ME E-07; distilled into no lesson layer; it ate an exit code
twice in this session. Flagged when a pipeline is followed by a use of $? or when a
status is captured from a piped command, in shell scripts and workflow run: blocks.
"""
import os, re, pathlib, sys

REPOS = ["ARGO-KOP", "ARGO-Research", "ARGO-Library", "PHONE_MAINTENANCE"]
root = pathlib.Path(".")

def is_test(path: str) -> bool:
    p = path.lower()
    return ("/tests/" in p or p.endswith(("_test.py",)) or
            os.path.basename(p).startswith("test_") or "/test/" in p)

A_HIT = re.compile(r"sys\.argv\s*\[\s*1\s*\]|sys\.argv\s*\[\s*1\s*:|len\s*\(\s*sys\.argv\s*\)")
A_GUARD = re.compile(r"is_dir\(\)|is_file\(\)|os\.path\.isdir|os\.path\.exists|argparse|"
                     r"show-toplevel|__file__")

classA, classB = [], []

for repo in REPOS:
    base = root / repo
    if not base.is_dir(): continue
    for p in base.rglob("*.py"):
        if ".git/" in str(p): continue
        try: txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError: continue
        rel = str(p.relative_to(root))
        if A_HIT.search(txt) and is_test(rel):
            guarded = bool(A_GUARD.search(txt))
            lines = [f"{i}: {l.strip()}" for i, l in enumerate(txt.splitlines(), 1)
                     if A_HIT.search(l)]
            classA.append((rel, guarded, lines[:3]))

    # CLASS B: shell scripts and workflow run blocks
    for pat in ("*.sh", "*.yml", "*.yaml", "*.bash"):
        for p in base.rglob(pat):
            if ".git/" in str(p): continue
            try: txt = p.read_text(encoding="utf-8", errors="replace")
            except OSError: continue
            rel = str(p.relative_to(root))
            ls = txt.splitlines()
            for i, l in enumerate(ls, 1):
                s = l.strip()
                if "|" not in s or s.startswith("#"): continue
                if re.search(r"\|\s*(tail|head|grep|tee|sed|awk|jq|sort|wc|cut)\b", s) is None:
                    continue
                # does a status get read from this pipeline, or right after it?
                same = re.search(r"(status|rc|RC|code)\s*=\s*\$\?|\bexit\s+\$\?", s)
                nxt = ""
                for j in range(i, min(i + 3, len(ls))):
                    nxt += ls[j] + "\n"
                after = re.search(r"\$\?|PIPESTATUS", nxt)
                if same or (after and "PIPESTATUS" not in (same.group(0) if same else "") ):
                    uses_pipestatus = "PIPESTATUS" in (nxt + s)
                    classB.append((rel, i, s[:110], uses_pipestatus))

print("CLASS A — a test file reading sys.argv where a runner's argument lands")
if not classA: print("  none found")
for rel, guarded, lines in sorted(classA):
    print(f"  {rel}")
    print(f"      guard present: {guarded}")
    for l in lines: print(f"      {l[:104]}")

print("\nCLASS B — an exit code read from or after a pipeline")
if not classB: print("  none found")
seen = set()
for rel, i, s, ps in sorted(classB):
    k = (rel, i)
    if k in seen: continue
    seen.add(k)
    print(f"  {rel}:{i}  PIPESTATUS used nearby: {ps}")
    print(f"      {s}")

print(f"\ntotals: class A {len(classA)} file(s), class B {len(seen)} site(s)")
