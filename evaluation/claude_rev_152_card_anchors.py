#!/usr/bin/env python3
"""Review certificate for ARGO-Library #152 -- HORUS's three capture cards.

WHAT IT ASKS. A card is a claim with an anchor. This checks the ANCHORS, which is
the half a schema cannot see: that each card validates against the library's own
declared schema, that its `source.url` names a public comment on a real
ARGO-Research pull request, and that every 40-hex blob id the card cites as its
preserved source or log is REPRODUCED BYTE FOR BYTE by a fenced block of that
comment -- recomputing the Git blob hash here rather than trusting the id.

That last one is the point. Four of the seven ids these cards cite are not
tracked at ARGO-Research `main`, so a reader following the card from the tree
finds nothing; the cards say the sources are "preserved in" the comment, and this
is what decides whether that sentence is true.

INPUTS IT CANNOT FETCH ITSELF, and what it does without them. This file makes no
network call. Give it the cards directory and a directory of comment bodies:

    for c in 7759451571 7760029293 7760664031; do
      gh api repos/Sangaa/ARGO-Research/issues/comments/$c --jq .body > bodies/$c.txt
    done
    python3 -I claude_rev_152_card_anchors.py <cards-dir> <bodies-dir> [<research-clone>]

An id is ANCHORED if the comment reproduces it OR the research tree tracks it at the
path given. The first version of this file tested only the comment and reported the
three TRACKED ids as unreproduced -- a false finding of the reviewer's own making,
since a blob in the tree needs no copy in a comment. Where no research clone is
given those ids are UNRESOLVED, which is not a pass and not a failure.

With no argument the cards resolve relative to this file's repository. A missing
input, an unparsable card, an absent schema validator or a card citing no blob is
UNVERIFIED with exit 2 -- never a pass. A verdict needs something to have been read.

EXIT: 0 every row ok | 1 one or more [FAIL] | 2 UNVERIFIED.
"""
import hashlib, json, pathlib, re, sys

CARDS = ("sealed-trace-integrity-is-not-effect-coverage-20261216",
         "invalid-retry-must-preserve-pending-recovery-20261216",
         "candidate-membership-metrics-do-not-measure-rank-20261216")
rows = []


def row(tag, ok, detail):
    rows.append((tag, bool(ok)))
    print(f"[{'ok  ' if ok else 'FAIL'}] {tag}: {detail}")


def unverified(why):
    print(f"\nUNVERIFIED: {why}")
    print("RESULT=UNVERIFIED. Not a pass and not a failure: nothing was measured.")
    sys.exit(2)


def blob_hash(text: str) -> str:
    b = text.encode()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def main():
    here = pathlib.Path(__file__).resolve().parent
    cards_dir = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else here.parent / "cards"
    bodies_dir = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    print(f"cards:  {cards_dir}")
    print(f"bodies: {bodies_dir or '(none given)'}")
    print(f"python: {sys.version.split()[0]}\n")

    missing = [c for c in CARDS if not (cards_dir / f"{c}.json").is_file()]
    if missing:
        unverified(f"{len(missing)} of {len(CARDS)} cards absent under {cards_dir}: {missing}. "
                   f"#152 is unmerged, so from `main` this is expected; pass its cards directory.")

    docs = {}
    for c in CARDS:
        try:
            docs[c] = json.loads((cards_dir / f"{c}.json").read_text())
        except json.JSONDecodeError as e:
            unverified(f"{c}.json does not parse: {e}")

    # 1. shape, against the library's own declared schema -- never a hand-written copy
    schema_path = here.parent / "schema" / "card.schema.json"
    if not schema_path.is_file():
        unverified(f"no schema at {schema_path}: there is nothing declared to validate against")
    try:
        import jsonschema
    except ImportError:
        unverified("jsonschema is not installed, so the declared shape was not checked; the "
                   "library's own gate installs 4.23.0 before running its card engine")
    schema = json.loads(schema_path.read_text())
    bad = []
    for c, d in docs.items():
        try:
            jsonschema.validate(d, schema)
        except jsonschema.ValidationError as e:
            bad.append((c, e.message[:70]))
    row("1 every card validates against schema/card.schema.json", not bad,
        f"{len(docs) - len(bad)} of {len(docs)} valid under jsonschema {jsonschema.__version__}"
        + (f"; {bad}" if bad else ""))

    # 2. each card's source is a public comment on a real pull request of the research repo
    srcs = {}
    for c, d in docs.items():
        u = d.get("source", {}).get("url", "")
        m = re.fullmatch(r"https://github\.com/Sangaa/ARGO-Research/pull/(\d+)#issuecomment-(\d+)", u)
        srcs[c] = (m.group(1), m.group(2)) if m else None
    row("2 every source url names a pull request and a comment id",
        all(srcs.values()) and all(d.get("source", {}).get("visibility") == "public"
                                  for d in docs.values()),
        f"{ {c: (f'#{v[0]}/{v[1]}' if v else 'UNPARSEABLE') for c, v in srcs.items()} }")

    # 3. the blob ids: reproduced byte for byte by a fenced block of the cited comment
    cited = {c: sorted(set(re.findall(r"\b[0-9a-f]{40}\b", d.get("limits", ""))))
             for c, d in docs.items()}
    if not all(cited.values()):
        unverified(f"a card cites no blob id, so there is no identity to reproduce: "
                   f"{ {c: len(v) for c, v in cited.items()} }")
    if bodies_dir is None or not bodies_dir.is_dir():
        print(f"\n{len(rows)} row(s) ok so far; blob reproduction NOT attempted")
        unverified("no comment-body directory given, so the anchors these cards rest on were "
                   "not checked. The docstring prints the two commands that fetch them.")
    research = pathlib.Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
    tracked = {}
    if research and (research / ".git").exists():
        import subprocess
        out = subprocess.run(["git", "-C", str(research), "ls-tree", "-r", "HEAD"],
                             capture_output=True, text=True)
        for line in out.stdout.splitlines():
            parts = line.split(maxsplit=3)
            if len(parts) == 4:
                tracked[parts[2]] = parts[3]
    hit, miss = {}, {}
    for c, ids in cited.items():
        cid = srcs[c][1]
        f = bodies_dir / f"{cid}.txt"
        if not f.is_file():
            unverified(f"comment body {cid}.txt absent under {bodies_dir}, so {c}'s anchor "
                       f"could not be checked")
        blocks = re.findall(r"```[a-zA-Z0-9_+-]*\n(.*?)```", f.read_text(), re.S)
        by_hash = {blob_hash(b): i for i, b in enumerate(blocks)}
        hit[c] = {i: (f"comment block {by_hash[i]}" if i in by_hash else f"tree {tracked[i]}")
                  for i in ids if i in by_hash or i in tracked}
        miss[c] = [i for i in ids if i not in by_hash and i not in tracked]
    total = sum(len(v) for v in cited.values())
    reproduced = sum(len(v) for v in hit.values())
    row("3 every cited blob id is anchored: reproduced by its comment, or tracked in the tree",
        reproduced == total,
        f"{reproduced} of {total} anchored"
        + (f", of which {sum(1 for v in hit.values() for x in v.values() if x.startswith('comment'))}"
           f" by recomputing the Git blob hash over a fenced block"
           f" and {sum(1 for v in hit.values() for x in v.values() if x.startswith('tree'))} by path"
           if reproduced else "")
        + (f"; NOT reproduced {{k: v for k, v in miss.items() if v}}".replace("{k: v for k, v in miss.items() if v}",
           str({k: v for k, v in miss.items() if v})) if any(miss.values()) else ""))
    for c in CARDS:
        row(f"3.{CARDS.index(c)+1} {c[:46]}", not miss[c],
            f"{len(hit[c])} of {len(cited[c])} anchored: {sorted(hit[c].values())}"
            + (f"; UNRESOLVED {miss[c]}"
               + ("" if research else " (no research clone given, so the tree was not read)")
               if miss[c] else ""))

    print()
    bad_rows = [t for t, ok in rows if not ok]
    print(f"{len(rows) - len(bad_rows)} of {len(rows)} rows ok"
          + (f"; FAILING {bad_rows}" if bad_rows else ""))
    print("SCOPE: shape, source form and blob reproduction for three cards. It says nothing "
          "about whether a card's claim is true, whether its experiment reproduces, or "
          "whether a blob not reproduced here is absent rather than stored elsewhere.")
    print("RESULT=" + ("ANCHORS HOLD" if not bad_rows else "FLAGGED / UNRESOLVED"))
    sys.exit(1 if bad_rows else 0)


if __name__ == "__main__":
    main()
