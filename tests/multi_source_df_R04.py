#!/usr/bin/env python3
"""R04 — a satellite collection must not vote on what counts as rare.

WHY THIS EXISTS. On 2026-12-13 the index was widened to hold the Library's own
records as well as the research repository, because the Owner searched GitHub
for an Egyptian word, found it in two Library documents, and the Library's own
engine could not reach them -- they were in no corpus it read.

Widening the corpus the obvious way was WRONG, and measurably so. The Library's
evaluation records are documents ABOUT queries: they quote the terms they study.
Pooling them into the document-frequency statistics inverted those statistics
for exactly those terms:

    الظل    research alone  df  6/645  weight 4.68  -> admitted
            pooled          df 11/664  weight 4.10  -> REJECTED
    بطاطس   research alone  df  0             -> nothing, correctly
            pooled          df  4/664  weight 5.11  -> ADMITTED, and all four
                            are documents using it as the example of a word
                            nothing contains.

Per-source df was tried next and is also wrong: IDF over a 19-document
collection is noise, so the Library's records became unfindable by the words
they are about.

What works is a REFERENCE collection: df is read off the first source, and every
document is scored with those weights. This file holds that behaviour.

Run: python3 -I tests/multi_source_df_R04.py     exit 0 only if every case holds.
"""
import json, os, pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import search as E

FAILS = []


def check(name, ok, detail=""):
    print(("ok    " if ok else "FAIL  ") + name + (f"   [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def doc(path, source, tokens, title="t"):
    return {"path": path, "source": source, "title": title, "headings": [],
            "tokens": sorted(set(tokens)), "excerpt": "", "chars": 1, "url": None}


def index(reference_docs, satellite_docs):
    """Two sources; the first is the reference collection."""
    return {
        "schema": "ARGO-LIBRARY-RESEARCH-INDEX/V1",
        "sources": [{"name": "REF", "document_count": len(reference_docs)},
                    {"name": "SAT", "document_count": len(satellite_docs)}],
        "source_commit": "0" * 40,
        "documents": reference_docs + satellite_docs,
        "document_count": len(reference_docs) + len(satellite_docs),
    }


def main():
    # Pin the fixture. A stale index rebuilds itself during an ordinary search,
    # so with a research checkout in reach -- which CI provides and a bare
    # developer machine may not -- the engine replaces this file's fixture with
    # the real corpus and the test measures the wrong thing. It passed locally
    # and failed in CI for exactly that reason before this line existed.
    os.environ["ARGO_LIBRARY_NO_AUTO_INDEX"] = "1"
    try:
        return _main()
    finally:
        os.environ.pop("ARGO_LIBRARY_NO_AUTO_INDEX", None)


def _main():
    # A reference corpus of 200 documents. `rare` is in 2 of them, so its weight
    # is log(200/2) = 4.6, just over the 4.5 admission bar -- the fixture has to
    # be big enough for the real threshold, which a 40-document first attempt
    # was not: log(40/2) = 3.0 admitted nothing and the test failed for a reason
    # that had nothing to do with what it measures.
    ref = [doc(f"r{i}.md", "REF",
               (["rare"] if i < 2 else []) + (["common"] if i < 150 else []) + [f"u{i}"])
           for i in range(200)]
    # A satellite of 6 documents that TALK ABOUT the queries: every one of them
    # names `rare`, and they also name `absent`, which the reference never uses.
    sat = [doc(f"s{i}.md", "SAT", ["rare", "absent", f"v{i}"]) for i in range(6)]
    idx = index(ref, sat)
    E._DF_CACHE.clear()
    tmp = pathlib.Path(tempfile.mkdtemp()) / "fixture_index.json"
    tmp.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")

    df, n = E._document_frequency(idx)
    check("df is read off the reference collection only",
          n == 200 and df.get("rare") == 2 and df.get("absent", 0) == 0,
          f"N={n} rare={df.get('rare')} absent={df.get('absent', 0)}")

    hits = E.search_research("rare", index=tmp)
    check("a reference-rare term still admits, with the satellite present",
          len(hits) > 0, f"{len(hits)} hits")

    check("and it reaches the satellite documents too, which is the point of indexing them",
          any(d["source"] == "SAT" for _, d in hits),
          "satellite documents must be findable by reference-weighted terms")

    absent = E.search_research("absent", index=tmp)
    check("a term the reference corpus never uses admits NOTHING, "
          "even though satellite documents name it",
          absent == [], f"{len(absent)} hits")

    common = E.search_research("common", index=tmp)
    check("a term in most of the reference corpus admits nothing",
          common == [], f"{len(common)} hits")

    # The mutation this file exists to catch: pool the statistics.
    pooled = dict(idx)
    pooled["documents"] = [dict(d, source=None) for d in idx["documents"]]
    pooled["sources"] = []
    E._DF_CACHE.clear()
    df2, n2 = E._document_frequency(pooled)
    check("CONTROL: pooling really does change the statistics "
          "(so this test can fail)",
          n2 == 206 and df2.get("rare") == 8 and df2.get("absent", 0) == 6,
          f"N={n2} rare={df2.get('rare')} absent={df2.get('absent', 0)}")
    E._DF_CACHE.clear()

    print()
    if FAILS:
        for f in FAILS:
            print("FAILED: " + f)
        print(f"RESULT=FAIL -- {len(FAILS)} case(s)")
        return 1
    print("RESULT=PASS -- a satellite collection is searchable and does not vote "
          "on rarity.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
