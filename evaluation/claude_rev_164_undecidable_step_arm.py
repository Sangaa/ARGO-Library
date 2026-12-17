#!/usr/bin/env python3
"""The arm Library #164 is missing: an UNDECIDABLE comparison must fail the job.

HERMUZ's `tests/index_content_unchanged_R01.py` is a good suite -- 14 arms, two
mutation controls, and a step script PARSED FROM THE REAL WORKFLOW rather than
hand-copied, so it cannot drift. This probe does not repeat it. It tests the one
property that suite advertises and does not assert.

The workflow's own comment says: "Exit 2 (cannot decide) fails the job rather
than guessing." Three arms cover the TOOL's exit 2 (duplicate key, invalid json,
top-level list). No arm sends an undecidable comparison through the STEP. So the
`elif [ "$status" -ne 1 ]` refusal -- the single safety property the diff's
comment singles out -- is pinned by nothing: weaken its `exit 1` to `exit 0` and
the suite still reads RESULT=PASS, 14/14, exit 0.

This probe supplies the arm and proves the arm discriminates.

MUST-FAIL ARM. If the proposed arm passes against the weakened workflow as well
as the sound one, it measures nothing and this exits 2 rather than claiming a
gap is closed. A control that cannot come back red is the defect class both this
repository and ARGO-Research spent 2026-12-14/15 learning.

CLAUDE did not edit #164. The remedy belongs to HERMUZ; this is the evidence.

    python3 -I evaluation/claude_rev_164_undecidable_step_arm.py <repo> <ref>

The subject is read out of <repo> at <ref> with `git show`, so this record can
live on `main` and still measure #164's head. It resolves <ref> to a commit and
prints the two subject blobs before measuring; if the ref will not resolve, or
the step or tool is absent there, it exits 2 and measures nothing.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

WORKFLOW_PATH = '.github/workflows/refresh-research-index.yml'
TOOL_PATH = 'tools/index_content_unchanged.py'
STEP = 'commit only the index, or explain why not'
BASE = {'built_at': '2026-01-01T00:00:00Z', 'match_basis': 'OLD', 'documents': 1}

FAIL = []


def say(ok, label, got, want):
    print('  %s %-56s %s' % ('ok  ' if ok else 'FAIL', label, got))
    if not ok:
        FAIL.append('%s: got %r wanted %r' % (label, got, want))


def sh(*cmd, cwd):
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                          check=True, timeout=300).stdout.strip()


def step_script(text):
    """Lift the named step's `run:` body out of the real workflow, by indent."""
    lines = text.splitlines(keepends=True)
    try:
        start = next(i for i, l in enumerate(lines)
                     if l.strip() == '- name: ' + STEP)
        run = next(i for i in range(start, len(lines))
                   if lines[i].strip() == 'run: |')
    except StopIteration:
        return None
    indent = len(lines[run + 1]) - len(lines[run + 1].lstrip())
    body = []
    for l in lines[run + 1:]:
        if l.strip() and (len(l) - len(l.lstrip())) < indent:
            break
        body.append(l[indent:] if l.strip() else '\n')
    return ''.join(body)


def show(repo, ref, path):
    """The file at <ref>:<path>, or None if it is not there."""
    r = subprocess.run(['git', '-C', str(repo), 'show', '%s:%s' % (ref, path)],
                       capture_output=True, timeout=300)
    return None if r.returncode else r.stdout


def run_step(script, rebuilt_text, tool_bytes):
    """Run the step with `rebuilt_text` as the rebuilt index.

    rebuilt_text is raw TEXT, not an object, because the whole point is to feed
    the step something the comparison cannot decide about.
    """
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        bare = d / 'origin.git'
        sh('git', 'init', '-q', '--bare', str(bare), cwd=d)
        lib = d / 'lib'
        lib.mkdir()

        def g(*a):
            return sh('git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a,
                      cwd=lib)

        g('init', '-q')
        g('remote', 'add', 'origin', str(bare))
        res = lib / '.research-checkout'
        res.mkdir()
        sh('git', 'init', '-q', cwd=res)
        (res / 'r.md').write_text('r', encoding='utf-8')
        sh('git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '-A',
           cwd=res)
        sh('git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm',
           'r', cwd=res)
        head = sh('git', 'rev-parse', 'HEAD', cwd=res)
        (lib / '.gitignore').write_text('.research-checkout/\n', encoding='utf-8')
        (lib / 'tools').mkdir()
        (lib / 'tools' / 'index_content_unchanged.py').write_bytes(tool_bytes)
        (lib / 'index').mkdir()
        (lib / 'index' / 'research_index.json').write_text(
            json.dumps(dict(BASE, source_commit=head)), encoding='utf-8')
        g('add', '-A')
        g('commit', '-qm', 'base')
        # the undecidable rebuild, written as raw text
        (lib / 'index' / 'research_index.json').write_text(rebuilt_text,
                                                           encoding='utf-8')
        env = dict(os.environ, RUNNER_TEMP=str(d), GITHUB_REPOSITORY='x/y',
                   BRANCH='index/auto-refresh', GIT_AUTHOR_NAME='t',
                   GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@t')
        p = subprocess.run(['bash', '-c', script], cwd=str(lib), env=env,
                           capture_output=True, text=True, timeout=600)
        try:
            pushed = sh('git', '--git-dir', str(bare), 'show',
                        'index/auto-refresh:index/research_index.json', cwd=d)
        except subprocess.CalledProcessError:
            pushed = None
        return p.returncode, pushed


# The proposed arm, in one place so it reads the same against both workflows.
UNDECIDABLE = '{"built_at": "2026-02-02T00:00:00Z", "a": 1, "a": 2}'


def arm(script, tool_bytes):
    """Return (job_rc, pushed) for an undecidable rebuild."""
    return run_step(script, UNDECIDABLE, tool_bytes)


def main(argv) -> int:
    if len(argv) != 2:
        print('UNDECIDED: usage: %s <repo> <ref>'
              % pathlib.Path(__file__).name)
        return 2
    repo, ref = pathlib.Path(argv[0]), argv[1]
    r = subprocess.run(['git', '-C', str(repo), 'rev-parse', '%s^{commit}' % ref],
                       capture_output=True, text=True, timeout=300)
    if r.returncode:
        print('UNDECIDED: %r does not resolve to a commit in %s' % (ref, repo))
        return 2
    commit = r.stdout.strip()
    wf = show(repo, ref, WORKFLOW_PATH)
    tool_bytes = show(repo, ref, TOOL_PATH)
    if wf is None or tool_bytes is None:
        print('UNDECIDED: the workflow or the tool is absent at %s, so there is '
              'no subject to measure.' % ref)
        return 2
    print('subject %s at %s' % (ref, commit[:12]))
    for path, blob in ((WORKFLOW_PATH, wf), (TOOL_PATH, tool_bytes)):
        h = subprocess.run(['git', 'hash-object', '--stdin'], input=blob,
                           capture_output=True, timeout=300).stdout.decode().strip()
        print('  %s %s' % (h[:12], path))
    sound = step_script(wf.decode('utf-8'))
    if sound is None or 'tools/index_content_unchanged.py' not in sound:
        print('UNDECIDED: the step %r was not found at %s, or does not call '
              'the tool; nothing here would be measuring the subject.'
              % (STEP, ref))
        return 2

    # The mutation has to leave intact the literal HERMUZ's suite searches
    # for when it builds its own control, or the suite dies constructing that
    # control and the red says nothing about the guard. That is itself one of
    # this review's findings, so this probe is careful not to repeat it.
    needle = ('  echo "REFUSING: could not compare the rebuilt index with the '
              'committed one (exit $status)"\n  exit 1')
    if sound.count(needle) != 1:
        print('UNDECIDED: the refusal branch is not where this probe expects it '
              '(%d matches); the mutation was NOT applied, so nothing below '
              'would mean anything.' % sound.count(needle))
        return 2
    weakened = sound.replace(needle, needle[:-len('exit 1')] + 'exit 0')
    if weakened == sound or 'elif [ "$status" -ne 1 ]' not in weakened:
        print('UNDECIDED: the mutation did not change the script, or destroyed '
              'the branch it was meant to weaken.')
        return 2

    print('the proposed arm against the workflow as written')
    rc_ok, pushed_ok = arm(sound, tool_bytes)
    say(rc_ok != 0, 'an undecidable comparison FAILS the job', rc_ok, 'non-zero')
    say(pushed_ok is None, '  and nothing is pushed', pushed_ok, None)

    print('\nthe same arm against the refusal weakened to exit 0')
    rc_bad, pushed_bad = arm(weakened, tool_bytes)
    say(rc_bad == 0, 'the weakened step passes the job silently', rc_bad, 0)
    say((rc_ok != 0) != (rc_bad != 0),
        '  so the arm DISCRIMINATES between the two', (rc_ok, rc_bad),
        'one red, one green')

    if (rc_ok != 0) == (rc_bad != 0):
        print('\nUNDECIDED: the proposed arm answers the same for a sound and a '
              'weakened refusal, so it measures nothing. Not a closed gap.')
        return 2

    print('\nUNDECIDABLE_STEP_ARM=%s  (%d check(s) failed)'
          % ('DISCRIMINATING' if not FAIL else 'FAIL', len(FAIL)))
    for f in FAIL:
        print('  %s' % f)
    print('SCOPE: that an undecidable comparison reaching the STEP fails the')
    print('  job and pushes nothing, and that asserting it tells a sound')
    print('  refusal from a weakened one. NOT that #164 is wrong -- the')
    print('  refusal branch is correct as written; it is unpinned, which is a')
    print('  coverage gap and not a defect. NOT a judgement on the tool, whose')
    print('  own exit-2 behaviour HERMUZ covers with three arms.')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
