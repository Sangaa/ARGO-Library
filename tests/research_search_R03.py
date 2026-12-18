#!/usr/bin/env python3
"""
The research corpus: that it is reachable, that the index guard can fail, and
above all that adding it did not change what `search()` already returned.

The engine's own docstring records why that last one matters: an earlier change
returned triples unconditionally and broke another seat's consumer. A shared
tool does not get to change the shape of its return value to add a feature.
"""
import datetime, json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import search  # noqa: E402

CHECK = ROOT / "tools" / "check_research_index.py"
results = []


def main():


    def check(name, ok, detail=""):
        ok = bool(ok)   # an `and` chain can return a truthy string, not a bool
        print(f"{'ok   ' if ok else 'FAIL '} {name}")
        if not ok and detail:
            print(f"         {detail}")
        results.append(bool(ok))


    # ---------------------------------------------------------------- contract
    r = search.search("retrieval scope")
    check("search() still returns (score, card) pairs",
          isinstance(r, list) and all(isinstance(x, tuple) and len(x) == 2 for x in r),
          f"got {r[:1]!r}")
    r3 = search.search("retrieval scope", with_concepts=True)
    check("search(with_concepts=True) still returns triples",
          all(len(x) == 3 for x in r3))
    check("search() ignores the research corpus entirely",
          all(isinstance(c, dict) and "status" in c for _, c in r))

    # ---------------------------------------------------------------- reachable
    idx = search.load_research_index()
    if idx is None:
        check("research index present (build it to run the rest)", False)
    else:
        check("research index loads", True)
        hits = search.search_research("الظل")
        check("a term deep inside a document is found (الظل)", len(hits) > 0,
              "an excerpt-based index would miss this; the token set must cover the whole file")
        kasra = search.search_research("الجِمال")
        plain = search.search_research("الجمال")
        check("a diacritic does not change the result (الجِمال == الجمال)",
              [d["path"] for _, d in kasra] == [d["path"] for _, d in plain])
        check("an absent term returns nothing (بطاطس)",
              search.search_research("بطاطس") == [])
        trip = search.search_research("الظل", with_concepts=True)
        check("with_concepts exposes which tokens matched",
              all(len(x) == 3 and x[2] for x in trip))
        common = search.search_research("من في على")
        check("a question of only common words returns nothing",
              common == [], f"got {len(common)} hit(s)")
        allr = search.search_all("الظل")
        check("search_all keeps the two corpora apart",
              set(allr) == {"cards", "research", "research_index"}
              and allr["research_index"]["source_commit"])

    # ---------------------------------------------- the guard must be able to fail
    # built_at was a fixed date, 2026-11-30. That was incidental to every
    # assertion here -- none of them is about freshness -- but once
    # check_research_index.py grew an age bound (STALE_AFTER_HOURS, #134) a
    # fixed date aged past it and silently turned the two POSITIVE cases red:
    # "a well-formed index passes" and "an index built from committed blobs
    # PASSES without tree state". The date is now relative, so the fixture
    # stays well-formed as time passes and the age bound is exercised by the
    # two cases added below instead of leaking into unrelated ones.
    def _iso(hours_ago):
        return (datetime.datetime.now(datetime.timezone.utc)
                - datetime.timedelta(hours=hours_ago)).isoformat().replace("+00:00", "Z")

    FRESH = _iso(1)

    def guard(tree_index):
        tmp = pathlib.Path(tempfile.mkdtemp())
        try:
            shutil.copytree(ROOT / "tools", tmp / "tools")
            (tmp / "index").mkdir()
            (tmp / "index" / "research_index.json").write_text(
                json.dumps(tree_index, ensure_ascii=False), encoding="utf-8")
            return subprocess.run([sys.executable, "-I", str(tmp / "tools" / "check_research_index.py"),
                                   str(tmp / "no-such-checkout")],
                                  capture_output=True, text=True, timeout=120)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


    good = {"schema": "ARGO-LIBRARY-RESEARCH-INDEX/V1", "source_repository": "x",
            "source_commit": "a" * 40, "built_at": FRESH,
            "match_basis": "token_set_of_whole_document", "document_count": 1,
            "input_source": "working_tree",
            "source_tree_clean": True, "source_tree_dirty_paths": [],
            "scope_note": "n", "documents": [{"path": "a.md", "title": "A", "headings": [],
                                              "tokens": ["x"], "excerpt": "", "url": "u"}]}
    check("a well-formed index passes", guard(good).returncode == 0)

    bad_count = json.loads(json.dumps(good)); bad_count["document_count"] = 99
    check("a miscounted index FAILS", guard(bad_count).returncode == 1)

    bad_basis = json.loads(json.dumps(good)); bad_basis["match_basis"] = "excerpt"
    r_ = guard(bad_basis)
    check("an excerpt-based index FAILS, naming the narrowing",
          r_.returncode == 1 and "MATCH_BASIS" in r_.stdout)

    no_tok = json.loads(json.dumps(good)); no_tok["documents"][0]["tokens"] = []
    check("a document with no tokens FAILS", guard(no_tok).returncode == 1)

    empty = json.loads(json.dumps(good)); empty["documents"] = []; empty["document_count"] = 0
    check("an empty index FAILS", guard(empty).returncode == 1)

    missing = json.loads(json.dumps(good)); del missing["source_commit"]
    check("an index with no commit identity FAILS", guard(missing).returncode == 1)

    # THOTH, Library #105: the builder reads the WORKING TREE, so an index can
    # hold uncommitted or untracked bytes while naming a commit that does not
    # contain them. Demonstrated with a dirty tracked file and an untracked
    # document both indexed under an unchanged HEAD, checker still PASS.
    dirty = json.loads(json.dumps(good))
    dirty["source_tree_clean"] = False
    dirty["source_tree_dirty_paths"] = ["a.md", "extra.md"]
    r_ = guard(dirty)
    check("an index built from a dirty source tree FAILS",
          r_.returncode == 1 and "BUILT_FROM_DIRTY_TREE" in r_.stdout)

    old = json.loads(json.dumps(good))
    old.pop("input_source"); old.pop("source_tree_clean"); old.pop("source_tree_dirty_paths")
    r_ = guard(old)
    check("an index that cannot say how it read its inputs FAILS",
          r_.returncode == 1 and "NO_INPUT_SOURCE" in r_.stdout)

    # The stronger design: HERMUZ reads blobs out of the pinned commit, so the
    # working tree cannot leak in and there is no tree state to record. The
    # first version of this guard demanded source_tree_clean outright and would
    # have failed every such index -- measured on a real merge of #107+#108.
    blobs = json.loads(json.dumps(good))
    blobs.pop("source_tree_clean"); blobs.pop("source_tree_dirty_paths")
    blobs["input_source"] = "committed_blobs"
    r_ = guard(blobs)

    check("an index built from committed blobs PASSES without tree state",
          r_.returncode == 0, r_.stdout)

    halfway = json.loads(json.dumps(good))
    halfway.pop("source_tree_clean"); halfway.pop("source_tree_dirty_paths")
    r_ = guard(halfway)
    check("declaring working_tree without the tree state FAILS",
          r_.returncode == 1 and "WORKING_TREE_WITHOUT_STATE" in r_.stdout)

    # THOTH, Library #105: a direct write interrupted part-way destroys a valid
    # index; a staged write preserves it. The builder now stages, validates the
    # staged bytes, then os.replace.
    src = (ROOT / "tools" / "build_research_index.py").read_text(encoding="utf-8")
    check("the builder stages and replaces rather than writing in place",
          "mkstemp" in src and "os.replace" in src and "fsync" in src
          and "out.write_text(" not in src)

    wf = (ROOT / ".github" / "workflows" / "refresh-research-index.yml")
    if wf.is_file():
        y = wf.read_text()
        check("CI passes ARGO_RESEARCH_PATH so no assertion skips there",
              "ARGO_RESEARCH_PATH" in y and ".research-checkout" in y)
        check("CI refuses a run in which any test skipped",
              "REFUSING: a test skipped" in y)
        # Was: "CI compares the SOURCE COMMIT, not the file" -- that comparison
        # discarded real content changes for an unchanged head (CLAUDE, Library
        # #107 7648586318). Behaviour is pinned in tests/index_content_unchanged_R01.py;
        # this only checks the workflow still routes through that comparison.
        check("CI discards a rebuild only when its content is unchanged apart from built_at",
              "tools/index_content_unchanged.py" in y and "content unchanged apart from built_at" in y)

    r_ = guard(good)
    check("an unreachable checkout is reported UNVERIFIED, never fresh",
          "UNVERIFIED" in r_.stdout and "current with" not in r_.stdout)

    # ------------------------------------------------- the index heals itself
    # The Owner asked that nobody be the person who remembers to rebuild the
    # index. These pin the mechanism that makes that true, and the pin that
    # lets a measurement freeze a corpus on purpose.
    live = ROOT / "index" / "research_index.json"
    if not live.is_file():
        check("self-refresh (needs a built index)", False)
    elif search._research_checkout() is None:
        print("skip  self-refresh -- no local research checkout to compare against")
    else:
        backup = live.read_text(encoding="utf-8")
        try:
            stale = json.loads(backup)
            real_commit, real_count = stale["source_commit"], stale["document_count"]
            stale["source_commit"] = "0" * 40
            stale["documents"] = stale["documents"][:3]
            stale["document_count"] = 3
            live.write_text(json.dumps(stale, ensure_ascii=False), encoding="utf-8")

            search._RESEARCH_CACHE.clear(); search._REFRESH_ATTEMPTED.clear()
            os.environ["ARGO_LIBRARY_NO_AUTO_INDEX"] = "1"
            pinned = search.load_research_index()
            check("ARGO_LIBRARY_NO_AUTO_INDEX=1 pins a stale index on purpose",
                  pinned["source_commit"] == "0" * 40 and pinned["document_count"] == 3)

            os.environ.pop("ARGO_LIBRARY_NO_AUTO_INDEX", None)
            search._RESEARCH_CACHE.clear(); search._REFRESH_ATTEMPTED.clear()
            hits = search.search_research("الظل")
            healed = search.load_research_index()
            check("a stale index rebuilds itself during an ordinary search",
                  healed["source_commit"] == real_commit
                  and healed["document_count"] == real_count,
                  f"got {healed['source_commit'][:12]} / {healed['document_count']}")
            check("and the search that triggered it still returns results", len(hits) > 0)
            check("the healed index is written to disk, not just held in memory",
                  json.loads(live.read_text(encoding="utf-8"))["source_commit"] == real_commit)
            check("a refresh is attempted once per process, never in a loop",
                  str(live) in search._REFRESH_ATTEMPTED)
        finally:
            live.write_text(backup, encoding="utf-8")
            search._RESEARCH_CACHE.clear(); search._REFRESH_ATTEMPTED.clear()
            os.environ.pop("ARGO_LIBRARY_NO_AUTO_INDEX", None)

    # ------------------------------------------- the index cannot misattribute
    # Every document url was once hardcoded to Sangaa/ARGO-Research while
    # source_repository came from the indexed checkout's remote, so an index
    # built against any other repository claimed ARGO-Research as the source of
    # documents that were never in it. These pin the two to one string.
    sys.path.insert(0, str(ROOT / "tools"))
    import build_research_index as bri  # noqa: E402
    check("a github remote yields a blob base, in any spelling",
          bri.github_blob_base("https://github.com/o/r") == "https://github.com/o/r/blob"
          and bri.github_blob_base("https://github.com/o/r.git") == "https://github.com/o/r/blob"
          and bri.github_blob_base("git@github.com:o/r.git") == "https://github.com/o/r/blob")
    check("a non-github or empty remote yields no url rather than a wrong one",
          bri.github_blob_base("https://gitlab.com/o/r") is None
          and bri.github_blob_base("") is None)
    check("the remote's own casing is preserved, never re-guessed",
          bri.github_blob_base("https://github.com/Sangaa/ARGO-Research")
          == "https://github.com/Sangaa/ARGO-Research/blob")
    # The live index happens to sit in the repository the old code hardcoded, so
    # reading it proves nothing. Build one from a checkout with a DIFFERENT
    # remote: that is the case the bug got wrong, and the only one that can
    # catch it coming back.
    with tempfile.TemporaryDirectory() as td:
        src = pathlib.Path(td) / "src"
        (src / "sub").mkdir(parents=True)
        (src / "sub" / "note.md").write_text("# note\nbody\n", encoding="utf-8")
        for cmd in (["init", "-q", "-b", "main"],
                    ["config", "user.email", "t@example.invalid"],
                    ["config", "user.name", "t"],
                    ["remote", "add", "origin", "https://github.com/other-owner/Other-Repo.git"],
                    ["add", "-A"], ["commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(src)] + cmd, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        built = bri.build(src.resolve())
        urls = [d["url"] for d in built["documents"] if d.get("url")]
        check("an index built elsewhere links to THAT repository, not to ARGO-Research",
              bool(urls) and all(
                  u.startswith("https://github.com/other-owner/Other-Repo/blob/") for u in urls),
              f"got {urls[:1]}")
        check("and its source_repository names the same repository as its urls",
              bri.github_blob_base(built["source_repository"])
              == "https://github.com/other-owner/Other-Repo/blob")

    # The age bound added in #134 had no case in this suite, which is the suite
    # CI actually runs. Written here with their own result variables: a first
    # draft put them between `guard(blobs)` and the check reading its result, so
    # the committed-blobs assertion silently graded the future-dated index and
    # failed. Measured, not reasoned about -- the run printed built_at
    # 2026-12-13 under that assertion.
    r_stale = guard({**good, "built_at": _iso(293)})
    check("an unverified index past the age limit FAILS",
          r_stale.returncode == 1 and "limit" in r_stale.stdout, r_stale.stdout)

    r_future = guard({**good, "built_at": _iso(-24)})
    check("an index dated in the FUTURE FAILS, because a negative age passes every "
          "older-than test",
          r_future.returncode == 1 and "FUTURE" in r_future.stdout, r_future.stdout)

    print(f"\n{sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    # An ordinary search inside this file heals a stale index by rebuilding it
    # and writing it to disk. That happens before the self-refresh section takes
    # its own backup, so that backup restores an already-rewritten file and a
    # clean checkout is left dirty -- an index built from whoever ran the tests.
    # Snapshot before anything runs, and put the committed bytes back after.
    _live = ROOT / "index" / "research_index.json"
    _before = _live.read_bytes() if _live.is_file() else None
    try:
        _code = main()
    finally:
        if _before is not None and _live.read_bytes() != _before:
            _live.write_bytes(_before)
    sys.exit(_code)
