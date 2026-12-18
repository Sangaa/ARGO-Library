"""CLAUDE attempt to refute one sentence of ARGO-Library card #168 — it failed, and that is the result.

Card #168 says of Research #419: "Legal file names with '#' or '?' were refused, and the check created
a stray read-write file." Its source (THOTH, Research #419 comment 7806998840) says the stray file `p`
appears for `p#1` and `p?x` ("them") but publishes the fragment mechanism for '#' only, and does not
publish the per-name file listing. So the population of the stray-file half was carried by prose.

Frozen before running: run the PRE-FIX guard (blob 8380fdae50ac4f642021d454b5573ed616df2c51, #419 head
4c9dcffe) over four names and print, per name, the guard's result AND every file created beside the
store. KILL CONDITION for the card's sentence: if `p?x` creates no file, the stray-file claim holds for
'#' only, and the card over-joins two findings with different populations.

argv[1]: a directory holding `hermuz_r31_identity.py` and `hermuz_r31_identity_path_guard.py` at that
blob. Obtain it with, from any checkout of ARGO-Research:
  git cat-file -p 4c9dcffe9a6eefaed2dae7003aa35439af7d6e94:tools/continuity_recovery/<file> > <dir>/<file>
The guard blob is asserted from inside before any name is run; a different blob is UNVERIFIED, exit 2.
"""
import hashlib, json, os, sqlite3, sys, tempfile
from pathlib import Path

GUARD_BLOB = '8380fdae50ac4f642021d454b5573ed616df2c51'
D = Path(sys.argv[1]).resolve()
f = D / 'hermuz_r31_identity_path_guard.py'
if not f.is_file():
    print('UNVERIFIED: no hermuz_r31_identity_path_guard.py under %s; nothing was run' % D)
    raise SystemExit(2)
b = f.read_bytes()
blob = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
print(json.dumps({'guard_blob_measured': blob, 'guard_blob_required': GUARD_BLOB,
                  'is_pre_fix_subject': blob == GUARD_BLOB}))
if blob != GUARD_BLOB:
    print('UNVERIFIED: this is not the pre-fix guard the claim is about; no arm was run')
    raise SystemExit(2)

sys.path.insert(0, str(D))
import hermuz_r31_identity as ident, hermuz_r31_identity_path_guard as g

rows = []
for name in ('p#1', 'p?x', 'p%41', 'plain'):
    with tempfile.TemporaryDirectory() as t:
        p, w = str(Path(t) / name), str(Path(t) / ('w_' + name))
        ident.setup(p, w)
        before = set(os.listdir(t))
        try:
            res = g.request(p, w, 'id', 'payload')
        except Exception as e:
            res = 'RAISED ' + type(e).__name__
        created = sorted(set(os.listdir(t)) - before)
        # a stray DATABASE is a created file that is not a lock sidecar of the real store
        stray_db = [c for c in created if not c.endswith('.lock')]
        n = sqlite3.connect(p).execute('select count(*) from events').fetchone()[0]
        rows.append({'name': name, 'result': res, 'files_created': created,
                     'stray_db_files': stray_db, 'rows_written_to_real_store': n})
        print(json.dumps(rows[-1], ensure_ascii=False))

hash_arm = next(r for r in rows if r['name'] == 'p#1')
q_arm = next(r for r in rows if r['name'] == 'p?x')
killed = q_arm['stray_db_files'] == []
print()
print(json.dumps({'kill_condition': "p?x creates no stray database file",
                  'kill_condition_fired': killed,
                  'hash_name_stray': hash_arm['stray_db_files'],
                  'question_name_stray': q_arm['stray_db_files']}, ensure_ascii=False))
print('STRAY_FILE_POPULATION=' + ('HASH_ONLY -- card over-joins' if killed
                                  else 'BOTH NAMES -- card sentence holds as written'))
print("Note on `plain`: its created files are the expected lock sidecars, not a stray store;")
print("that is why the stray count excludes `.lock` and is reported as its own column.")
raise SystemExit(0)
