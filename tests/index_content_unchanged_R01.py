#!/usr/bin/env python3
"""The refresh job must discard a rebuild only when its CONTENT is unchanged.

HERMUZ, 2026-12-17. Two layers, both run for real:

1. tools/index_content_unchanged.py, called as a subprocess, read by exit code.
2. The workflow step itself: the `run:` block of "commit only the index, or
   explain why not" is extracted from .github/workflows/refresh-research-index.yml
   and executed by bash in a throwaway repository with a bare `origin`, so the
   push path really runs. We read what reached the branch, not what was printed.

The bug this pins (CLAUDE, Library #107 comment 7648586318): with the old
condition `A && B || C`, a rebuild that changed `match_basis` for the same
research head was reverted and the job exited 0.

Mutation controls: the old condition is put back into a copy of the step and
must lose the change; the tool with its `built_at` exclusion removed must treat
a timestamp-only rebuild as changed; the step's refusal weakened from `exit 1`
to `exit 0` must let an undecidable rebuild through (CLAUDE, Library #164
comment 7818341920, C1). A control whose anchor text is gone reports
UNDECIDED by name instead of crashing (same comment, C2).

Run: python3 -I tests/index_content_unchanged_R01.py  ->  RESULT=PASS / exit 0
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL = ROOT / 'tools' / 'index_content_unchanged.py'
WORKFLOW = ROOT / '.github' / 'workflows' / 'refresh-research-index.yml'
STEP = 'commit only the index, or explain why not'
OLD_CONDITION = '''          if [ "$indexed" = "$head" ] && git diff --quiet -- index/research_index.json \\
               || [ "$(git show HEAD:index/research_index.json | python3 -c "import json,sys;print(json.load(sys.stdin)['source_commit'])")" = "$head" ]; then
            echo "source commit unchanged ($head); not committing a new timestamp"
            git checkout -- index/research_index.json
            exit 0
          fi
'''
failures = []


def anchor(text, needle, control, start=0):
    """Index of needle in text, or a named UNDECIDED failure if it is gone."""
    i = text.find(needle, start)
    if i < 0:
        check('control UNDECIDED: %s (anchor not found: %r)' % (control, needle[:60]), False)
        return None
    return i


def check(name, ok, detail=''):
    print(('ok   ' if ok else 'FAIL ') + name + (('  -- ' + detail) if detail and not ok else ''))
    if not ok:
        failures.append(name)


def run_tool(tool, a, b):
    with tempfile.TemporaryDirectory() as d:
        pa, pb = pathlib.Path(d, 'a.json'), pathlib.Path(d, 'b.json')
        pa.write_bytes(a if isinstance(a, bytes) else json.dumps(a).encode())
        pb.write_bytes(b if isinstance(b, bytes) else json.dumps(b).encode())
        return subprocess.run([sys.executable, '-I', str(tool), str(pa), str(pb)],
                              capture_output=True, text=True).returncode


BASE = {'source_commit': 'c' * 40, 'built_at': '2026-12-17T00:00:00Z',
        'match_basis': 'OLD', 'docs': [{'path': 'a.md', 'n': 1}]}


def tool_cases(tool):
    def v(**kw):
        d = json.loads(json.dumps(BASE)); d.update(kw); return d
    return [
        ('only built_at differs -> 0', run_tool(tool, BASE, v(built_at='2026-12-18T00:00:00Z')), 0),
        ('built_at missing on one side -> 0', run_tool(tool, BASE, {k: x for k, x in BASE.items() if k != 'built_at'}), 0),
        ('match_basis changed, same commit -> 1', run_tool(tool, BASE, v(match_basis='NEW')), 1),
        ('1 vs true -> 1', run_tool(tool, BASE, v(docs=[{'path': 'a.md', 'n': True}])), 1),
        ('nested built_at is content -> 1', run_tool(tool, BASE, v(docs=[{'path': 'a.md', 'n': 1, 'built_at': 'x'}])), 1),
        ('list order is content -> 1', run_tool(tool, dict(BASE, docs=[1, 2]), dict(BASE, docs=[2, 1])), 1),
        ('duplicate key -> 2', run_tool(tool, BASE, b'{"a":1,"a":2}'), 2),
        ('invalid json -> 2', run_tool(tool, BASE, b'{not json'), 2),
        ('top level list -> 2', run_tool(tool, BASE, b'[]'), 2),
    ]


def sh(*cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def step_script(text):
    lines = text.splitlines(keepends=True)
    start = next(i for i, l in enumerate(lines) if l.strip() == '- name: ' + STEP)
    run = next(i for i in range(start, len(lines)) if lines[i].strip() == 'run: |')
    indent = len(lines[run + 1]) - len(lines[run + 1].lstrip())
    body = []
    for l in lines[run + 1:]:
        if l.strip() and (len(l) - len(l.lstrip())) < indent:
            break
        body.append(l[indent:] if l.strip() else '\n')
    return ''.join(body)


def run_step(script, rebuilt):
    """Committed index pins HEAD of a research checkout; the rebuild is `rebuilt`."""
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        bare = d / 'origin.git'
        sh('git', 'init', '-q', '--bare', str(bare), cwd=d)
        lib = d / 'lib'; lib.mkdir()
        g = lambda *a: sh('git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a, cwd=lib)
        g('init', '-q'); g('remote', 'add', 'origin', str(bare))
        res = lib / '.research-checkout'; res.mkdir()
        sh('git', 'init', '-q', cwd=res)
        (res / 'r.md').write_text('r')
        sh('git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '-A', cwd=res)
        sh('git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'r', cwd=res)
        head = sh('git', 'rev-parse', 'HEAD', cwd=res)
        (lib / '.gitignore').write_text('.research-checkout/\n')
        (lib / 'tools').mkdir(); (lib / 'tools' / TOOL.name).write_bytes(TOOL.read_bytes())
        (lib / 'index').mkdir()
        committed = dict(BASE, source_commit=head)
        (lib / 'index' / 'research_index.json').write_text(json.dumps(committed))
        g('add', '-A'); g('commit', '-qm', 'base')
        target = lib / 'index' / 'research_index.json'
        if isinstance(rebuilt, bytes):  # raw bytes; the token HEAD becomes the research head
            target.write_bytes(rebuilt.replace(b'HEAD', head.encode()))
        else:
            target.write_text(json.dumps(dict(rebuilt, source_commit=head)))
        env = dict(os.environ, RUNNER_TEMP=str(d), GITHUB_REPOSITORY='x/y', BRANCH='index/auto-refresh',
                   GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
        p = subprocess.run(['bash', '-c', script], cwd=lib, env=env, capture_output=True, text=True)
        try:
            pushed = json.loads(sh('git', '--git-dir', str(bare), 'show', 'index/auto-refresh:index/research_index.json', cwd=d))
        except subprocess.CalledProcessError:
            pushed = None
        return p.returncode, pushed


UNDECIDABLE = b'{"source_commit": "HEAD", "built_at": "2026-12-18T00:00:00Z", "a": 1, "a": 2}'
REFUSAL = 'echo "REFUSING: could not compare the rebuilt index with the committed one (exit $status)"\n  exit 1\n'


def main():
    for name, got, want in tool_cases(TOOL):
        check('tool: ' + name, got == want, 'exit %s, wanted %s' % (got, want))

    script = step_script(WORKFLOW.read_text())
    check('workflow step calls the tool', 'tools/index_content_unchanged.py' in script)
    rc, pushed = run_step(script, dict(BASE, match_basis='NEW'))
    check('step: changed content for the same head is pushed', rc == 0 and pushed is not None and pushed['match_basis'] == 'NEW',
          'rc=%s pushed=%s' % (rc, pushed and pushed.get('match_basis')))
    rc, pushed = run_step(script, dict(BASE, built_at='2026-12-18T00:00:00Z'))
    check('step: timestamp-only rebuild is discarded, nothing pushed', rc == 0 and pushed is None, 'rc=%s pushed=%s' % (rc, pushed))
    rc, pushed = run_step(script, UNDECIDABLE)
    check('step: undecidable rebuild fails the job, nothing pushed', rc == 1 and pushed is None, 'rc=%s pushed=%s' % (rc, pushed))

    # mutation control 1: the old condition loses the change
    c1 = 'control: old condition discards the changed rebuild (bug reproduced)'
    cut = anchor(script, 'head=$(git -C .research-checkout rev-parse HEAD)\n', c1)
    elif_at = anchor(script, 'elif [ "$status" -ne 1 ]', c1)
    end = None if elif_at is None else anchor(script, 'fi\n', c1, elif_at)
    if None not in (cut, elif_at, end):
        end += len('fi\n')
        old_block = '''indexed=$(python3 -c "import json;print(json.load(open('index/research_index.json'))['source_commit'])")
head=$(git -C .research-checkout rev-parse HEAD)
''' + '\n'.join(l[10:] for l in OLD_CONDITION.splitlines()) + '\n'
        old = script[:cut] + old_block + script[end:]
        rc, pushed = run_step(old, dict(BASE, match_basis='NEW'))
        check(c1, rc == 0 and pushed is None, 'rc=%s pushed=%s' % (rc, pushed))

    # mutation control 2: tool without the built_at exclusion
    with tempfile.TemporaryDirectory() as d:
        mutant = pathlib.Path(d, TOOL.name)
        src = TOOL.read_text()
        c2 = 'control: tool without built_at exclusion calls a timestamp change a change'
        if anchor(src, "    data.pop('built_at', None)\n", c2) is not None:
            mutant.write_text(src.replace("    data.pop('built_at', None)\n", ''))
            got = dict((n, g) for n, g, _ in tool_cases(mutant))['only built_at differs -> 0']
            check(c2, got == 1, 'exit %s' % got)

    # mutation control 3: the step's refusal weakened to exit 0 lets the undecidable rebuild through
    c3 = 'control: refusal weakened to exit 0 passes the undecidable rebuild'
    if anchor(script, REFUSAL, c3) is not None:
        weak = script.replace(REFUSAL, REFUSAL.replace('exit 1', 'exit 0'))
        rc, pushed = run_step(weak, UNDECIDABLE)
        check(c3, rc == 0 and pushed is None, 'rc=%s pushed=%s' % (rc, pushed))

    print('RESULT=%s' % ('PASS' if not failures else 'FAIL (%d)' % len(failures)))
    return 0 if not failures else 1


if __name__ == '__main__':
    sys.exit(main())
