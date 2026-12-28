"""Does an allow-list on the SHAPE of an error line keep a name out of a public log?

Runs safe_err() exactly as merged in ARGO-Research (file given as argument) on the real answers of
the GitHub API to made-up refs of a public repository, beside a rule that prints only the status
number. usage: python3 -I arms.py <claude_check_push_path_filter_card_20261228.py>
Exit 0 when every arm gives what `expect` says, 1 otherwise, 2 when a call did not fail as an HTTP error.
"""
import ast, re, subprocess, sys

ns = {"re": re}
found = 0
for n in ast.parse(open(sys.argv[1], encoding="utf-8").read()).body:
    if (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SAFE_ERR") or (
            isinstance(n, ast.FunctionDef) and n.name == "safe_err"):
        exec(compile(ast.Module([n], []), "merged", "exec"), ns)
        found += 1
if found != 2:
    sys.exit("REFUSED: SAFE_ERR and safe_err not both found")


def number_only(stderr, rc):
    m = re.search(r"\(HTTP (\d{3})\)\s*$", stderr)
    return "gh failed, HTTP %s" % m[1] if m else "gh failed, rc=%d" % rc


R, SHA, NAME = "repos/Sangaa/ARGO-Library", "0123456789abcdef0123456789abcdef01234567", "SYNTH-PRIVATE-NAME"
ARMS = [  # name, path, what must not appear, does the merged rule print it
    ("file at a head that is gone", R + "/contents/README.md?ref=" + SHA, SHA, True),
    ("file at a branch, no slash", R + "/contents/README.md?ref=" + NAME, NAME, True),
    ("file at a branch with slash", R + "/contents/README.md?ref=synth/private", "synth/private", False),
    ("commit by name", R + "/commits/" + NAME, NAME, False),
    ("path that does not exist", R + "/contents/" + NAME, NAME, False),
]
bad = 0
for name, path, secret, expect in ARMS:
    p = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if p.returncode == 0 or "(HTTP 4" not in p.stderr:
        print("UNVERIFIED %s: no HTTP 4xx answer" % name)
        sys.exit(2)
    merged, number = ns["safe_err"](p.stderr, p.returncode), number_only(p.stderr, p.returncode)
    ok = (secret in merged) == expect and secret not in number
    bad += not ok
    print("%s  %-28s merged rule: %r | number only: %r" % ("ok  " if ok else "FAIL", name, merged, number))
print("RESULT=%s, %d arms" % ("AS_EXPECTED" if not bad else "DIFFERENT", len(ARMS)))
sys.exit(1 if bad else 0)
