#!/usr/bin/env python3
"""Sibling sweep for two defect classes. THIS script generates the counts it reports.

Rewritten 2026-12-12 after an independent reviewer's audit of the first version, which
found four real defects in it:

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
its own arguments (a test runner, or a workflow step passing flags). Recorded in this
seat's own defect ledger and repaired in the originating repository.

CLASS B -- an exit status read from or after a pipeline, so the status belongs to the
pipeline's last command. Recorded in this seat's own defect ledger.

Usage:  python3 -I claude_defect_sibling_sweep_20261212.py <dir> [<dir> ...] [--name-roots]
        python3 -I claude_defect_sibling_sweep_20261212.py --selftest
Exit 0 only when every requested root was present and scanned, or when --selftest passes.
"""
import ast, os, re, subprocess, sys, tempfile, pathlib

# Publication control: see the note in the output loop.
NAME_ROOTS = "--name-roots" in sys.argv

A_READ  = re.compile(r"sys\.argv\s*\[\s*1\s*\]")
# A guard here means the VALUE is validated as a path before use: is_dir / isdir /
# exists / is_file. A length test is NOT a guard and must never be counted as one --
# `len(sys.argv) > 1` is TRUE in exactly the situation this class is about, where a
# runner has put its own argument in argv[1]. Counting it as a guard (first attempt,
# 2026-12-13) silently zeroed the class across a whole corpus: 10 real readers in one
# root were reported as 0. Control A6 holds this.
# any pipe at all, then a status read on the same line or within the next two
B_PIPE  = re.compile(r"[^|]\|[^|]")
B_STAT  = re.compile(r"\$\?|PIPESTATUS")
B_SAFE  = re.compile(r"PIPESTATUS|set\s+-o\s+pipefail")
RUNNERS = ("python", "python3", "pytest", "unittest", "bash", "sh")

def _shape(expr):
    return ast.dump(ast.parse(expr, mode="eval").body)


_ARG = _shape("sys.argv[1]")
_CHECKS = {_shape(f"{ctor}(sys.argv[1]).{method}()")
           for ctor in ("Path", "pathlib.Path")
           for method in ("is_dir", "is_file", "exists")}
_CHECKS.update(_shape(f"os.path.{method}(sys.argv[1])")
               for method in ("isdir", "isfile", "exists"))


def argv1_code_lines(txt: str):
    """Potentially unguarded reads, or None for the conservative text fallback.

    Recognize direct positive checks and short-circuit conjunctions. This is
    syntactic screening, not alias analysis, filesystem or argument validation.
    """
    try:
        tree = ast.parse(txt)
    except SyntaxError:
        return None
    found = set()

    def validates(node):
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
            return any(validates(term) for term in node.values)
        return isinstance(node, ast.Call) and ast.dump(node) in _CHECKS

    def visit(node, guarded=False):
        if isinstance(node, ast.Subscript) and ast.dump(node) == _ARG:
            if not guarded:
                found.add(node.lineno)
            return
        if isinstance(node, ast.Call) and validates(node):
            return  # the operand of the check itself
        if isinstance(node, (ast.If, ast.IfExp)):
            visit(node.test, guarded)
            yes = guarded or validates(node.test)
            if isinstance(node, ast.IfExp):
                visit(node.body, yes)
                visit(node.orelse, guarded)
            else:
                # Do not carry an assumption across intervening statements.
                for i, stmt in enumerate(node.body):
                    visit(stmt, yes and i == 0)
                for stmt in node.orelse:
                    visit(stmt, guarded)
            return
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
            for term in node.values:
                visit(term, guarded)
                guarded = guarded or validates(term)
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                             ast.Lambda, ast.GeneratorExp)):
            guarded = False
        for child in ast.iter_child_nodes(node):
            visit(child, guarded)

    visit(tree)
    return sorted(found)


def scan_class_a(root: pathlib.Path):
    """files reading argv[1], and for each, how any runner in the tree invokes it."""
    readers = []
    for p in root.rglob("*.py"):
        if "/.git/" in str(p): continue
        try: txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError: continue
        if "argv" not in txt: continue
        # Which lines really READ sys.argv[1] as code? Decided with the parser, not a
        # regex, because a regex counts a docstring that merely NAMES the defect as an
        # occurrence of it -- which is exactly what happened on 2026-12-13: the repaired
        # file documents its own former defect in its docstring, so a text match saw an
        # unguarded read in prose and reported the repair as the defect.
        code_lines = argv1_code_lines(txt)
        if code_lines is None:                      # unparseable: fall back to text
            code_lines = [i for i, l in enumerate(txt.splitlines(), 1) if A_READ.search(l)]
        if not code_lines: continue
        src = txt.splitlines()
        lines = [(i, src[i-1].strip()) for i in code_lines if 0 < i <= len(src)]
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
        # A basename match misses the ORIGINAL form of this defect:
        # `python -m unittest pkg.test_probe`, where the module is dotted and the
        # file name never appears. Added from a reviewer's control case.
        rel = p.relative_to(root)
        dotted = str(rel.with_suffix("")).replace("/", ".")
        needles = {p.name, dotted}
        # also the dotted form from any parent directory, since -m is run from a root
        parts = dotted.split(".")
        for k in range(1, len(parts)):
            needles.add(".".join(parts[k:]))
        calls = []
        for q, txt in hay:
            if q == p: continue
            for i, l in enumerate(txt.splitlines(), 1):
                if not any(r in l for r in RUNNERS): continue
                # longest needle first: a set's arbitrary order once matched
                # "audit_helper" instead of "audit_helper.py", and arg_after then
                # found no token ENDING with it, so a real flag was lost.
                hit = next((n for n in sorted(needles, key=len, reverse=True) if n in l), None)
                if hit: calls.append((str(q.relative_to(root)), i, l.strip()[:120], hit))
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
    status reads were looked at. The independent audit of the first version could not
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
                # pipefail only protects a pipeline that comes AFTER it. Looking at a
                # window let a LATER `set -o pipefail` mark an earlier pipe safe --
                # Reviewer's control case. State is read forward only,
                # and `set +o pipefail` turns it back off.
                def safe_at(line_no, text):
                    on = False
                    for prev in ls[:line_no-1]:
                        if re.search(r"set\s+-o\s+pipefail", prev): on = True
                        elif re.search(r"set\s+\+o\s+pipefail", prev): on = False
                    return on or ("PIPESTATUS" in text)
                if B_PIPE.search(s) and B_STAT.search(window):
                    hit = (str(p.relative_to(root)), i, s[:120], safe_at(i, window))
                    if hit[:2] not in {h[:2] for h in sites}: sites.append(hit)
                # a status read whose preceding line is a pipeline
                elif B_STAT.search(s) and i >= 2 and B_PIPE.search(ls[i-2]):
                    w = "\n".join(ls[max(0,i-3):i+1])
                    hit = (str(p.relative_to(root)), i-1, ls[i-2].strip()[:120], safe_at(i-1, w))
                    if hit[:2] not in {h[:2] for h in sites}: sites.append(hit)
    return sites, examined

def selftest():
    """Controls, including the two cases the first version missed."""
    fails = []
    with tempfile.TemporaryDirectory() as d:
        r = pathlib.Path(d)
        (r / ".github" / "workflows").mkdir(parents=True)
        # A7: check actual expression scope, independent of line layout.
        read = "ROOT = Path(sys.argv[1])"
        check = "Path(sys.argv[1]).is_dir()"
        cases = [
            (read, [1]), (read + " # " + check, [1]),
            (read + "; note=" + repr(check), [1]),
            ("if " + check + ": " + read, []),
            ("if " + check + ":\n    " + read, []),
            ("if not " + check + ": " + read, [1]),
            ("if " + check + " or flag: " + read, [1]),
            ("if Path(other).is_dir(): " + read, [1]),
            ("if " + check + ": pass\nelse: " + read, [2]),
            ("x=sys.argv[1] if " + check + " else None", []),
            (check + "; " + read, [1]), ("x = sys.argv[1", None),
        ]
        for source, expected in cases:
            if argv1_code_lines(source) != expected:
                fails.append(f"A7 guard scope: {source!r}")
        # A1: a test-named file reading argv[1], invoked by a runner with a flag
        (r / "test_detected.py").write_text("import sys\nREPO=sys.argv[1]\n")
        # A2: the case the first version MISSED -- no `test` in the name, runner-invoked
        (r / "audit_helper.py").write_text("import sys\nREPO=sys.argv[1]\n")
        (r / ".github" / "workflows" / "w.yml").write_text(
            "jobs:\n  j:\n    steps:\n"
            "      - run: python -m pytest test_detected.py\n"
            "      - run: python3 audit_helper.py -v\n")
        # A4: reviewer's control -- dotted module invocation, the ORIGINAL form
        (r / "pkg").mkdir()
        (r / "pkg" / "__init__.py").write_text("")
        (r / "pkg" / "test_probe.py").write_text("import sys\nREPO=sys.argv[1]\n")
        (r / "run_dotted.sh").write_text("python -m unittest pkg.test_probe\n")
        # A5: a REPAIRED file -- reads argv[1] only behind a validation guard, and is
        # runner-invoked. Must NOT flag. Added 2026-12-13 after the published version of
        # this script flagged exactly this shape in a tree where the defect had just been
        # fixed, i.e. it reported the repair as the defect.
        (r / "test_repaired.py").write_text(
            "import sys\nfrom pathlib import Path\n"
            "def repo():\n"
            "    if len(sys.argv)>1 and Path(sys.argv[1]).is_dir(): return Path(sys.argv[1])\n"
            "    return Path(__file__).resolve().parent\n")
        (r / "run_repaired.sh").write_text("python -m pytest test_repaired.py\n")
        # A6: guarded ONLY by a length test and runner-invoked. MUST flag: a length
        # test does not stop a runner's own argument from becoming the path.
        (r / "test_lenonly.py").write_text(
            "import sys\nfrom pathlib import Path\n"
            "REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')\n")
        (r / "run_lenonly.sh").write_text("python -m pytest test_lenonly.py\n")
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
        # B5: reviewer's control -- a LATER pipefail must not make an EARLIER pipe safe
        (r / "later_pipefail.sh").write_text(
            "set +o pipefail\nfalse | cat\nrc=$?\nset -o pipefail\nprintf '%s\\n' \"$rc\"\n")
        readers, inv = scan_class_a(r)
        names = sorted(p.name for p, _ in readers)
        if names != ["audit_helper.py", "cli_ok.py", "test_detected.py",
                     "test_lenonly.py", "test_probe.py"]:
            fails.append(f"class A readers: {names}")
        if "test_repaired.py" in names:
            fails.append("A5: a guarded argv[1] read was collected as a class-A reader; "
                         "the repaired shape must not be reported as the defect")
        flagged = []
        for p, _ in readers:
            for rel, i, cmd, hit in inv[p]:
                hz, _ = hazardous(cmd, hit)
                if hz: flagged.append(p.name)
        if sorted(set(flagged)) != ["audit_helper.py", "test_detected.py",
                                   "test_lenonly.py", "test_probe.py"]:
            fails.append(f"class A flagged: {sorted(set(flagged))} "
                         f"(want the three hazardous, including the dotted-module one, not cli_ok)")
        sites, examined = scan_class_b(r)
        unsafe = sorted({(i) for _, i, _, safe in sites if not safe})
        # B1 at line 2, B2 at line 4 of run.sh; B4 is safe
        if len(unsafe) < 2:
            fails.append(f"class B unsafe sites: {sites}")
        later = [s for s in sites if s[0] == "later_pipefail.sh"]
        if len(later) != 1:
            fails.append(f"later-pipefail control: {len(later)} site(s), want exactly 1 (dedupe)")
        elif later[0][3]:
            fails.append("later-pipefail control: a LATER pipefail marked an earlier pipe safe")
        if any(safe is False and "pipefail" in cmd for _, _, cmd, safe in sites):
            fails.append("pipefail site misclassified")
    print("SELFTEST " + ("PASS" if not fails else "FAIL"))
    for f in fails: print("  " + f)
    print("  A7: 12 expression-scope and fallback controls")
    print("  controls: A1 test-named+flag, A2 runner-invoked without a test name,")
    print("            A3 legitimate CLI with a positional argument (must NOT flag),")
    print("            B1 pipe to tail then $?, B2 pipe to cat then $?, B3 redirect (safe),")
    print("            B4 pipe under set -o pipefail (safe), B5 pipe BEFORE a later pipefail (unsafe),")
    print("            A4 dotted-module invocation python -m unittest pkg.test_probe (hazardous),\n"
          "            A5 repaired shape: guarded argv[1] read, runner-invoked (must NOT flag),\n"
          "            A6 length-test-only guard, runner-invoked (MUST flag)")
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
    for i_root, r in enumerate(present, 1):
        head = subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD"],
                              capture_output=True, text=True)
        sha = head.stdout.strip()[:12] if head.returncode == 0 else "not-a-git-tree"
        readers, inv = scan_class_a(r)
        flagged = []
        for p, lines in readers:
            bad = []
            for rel, i, cmd, hit in inv[p]:
                hz, why = hazardous(cmd, hit)
                if hz: bad.append((rel, i, cmd, why))
            if bad: flagged.append((p, lines, bad))
        sites, examined = scan_class_b(r)
        unsafe = [s for s in sites if not s[3]]
        # Root identities are withheld by default: this script and its log are published,
        # and the roots it is normally run over are private repositories. The label is the
        # argument's position, so a published log carries the measurement without carrying
        # the corpus. Pass --name-roots for a private run where the names are wanted.
        label = f"{r.name} @ {sha}" if NAME_ROOTS else f"root {i_root} of {len(present)} (identity withheld)"
        print(f"\n### {label}")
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
