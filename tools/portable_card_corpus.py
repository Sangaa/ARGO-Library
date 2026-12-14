#!/usr/bin/env python3
"""Export and read a selected-card capsule, without Git at the destination.

The trusted source revision and exact capsule Git blob must be acquired
separately through an authorized source observation. Identity is not proof of
authenticity or completeness of a Library corpus. No automatic code execution.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

OID = re.compile(r"[0-9a-f]{40}")
CARD = re.compile(r"cards/([a-z0-9-]+)\.json")
MAX_BYTES = 4_000_000
MAX_CARDS = 1000


def blob(raw):
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(raw, expected_blob, revision):
    require(isinstance(expected_blob, str) and OID.fullmatch(expected_blob),
            "expected full capsule Git blob")
    require(isinstance(revision, str) and OID.fullmatch(revision), "expected full revision")
    require(len(raw) <= MAX_BYTES and blob(raw) == expected_blob, "capsule identity mismatch")
    doc = json.loads(raw)
    require(isinstance(doc, dict) and doc.get("format") == "ARGO_SELECTED_CARD_CORPUS_R01"
            and doc.get("repository") == "Sangaa/ARGO-Library"
            and doc.get("revision") == revision
            and doc.get("scope") == "SELECTED_CARDS_ONLY", "capsule source/scope mismatch")
    rows = doc.get("cards")
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_CARDS, "invalid selected corpus size")
    entries, sources = {}, {}
    for row in rows:
        require(isinstance(row, dict) and isinstance(row.get("path"), str)
                and isinstance(row.get("source"), str), "invalid card entry")
        match = CARD.fullmatch(row["path"])
        require(match is not None, "unexpected card path")
        cid = match.group(1)
        data = row["source"].encode("utf-8")
        require(cid not in entries and row.get("blob") == blob(data),
                "duplicate or altered card")
        entries[cid] = (row["path"], row["blob"])
        sources[cid] = data
    return entries, sources


def git(repo, *args):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                          check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=30, env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1",
                                              GIT_NO_LAZY_FETCH="1")).stdout


def export(repo, revision, ids):
    require(isinstance(revision, str) and OID.fullmatch(revision), "full revision required")
    require(git(repo, "cat-file", "-t", revision).strip() == b"commit", "not a commit")
    require(0 < len(ids) <= MAX_CARDS and len(set(ids)) == len(ids), "invalid selected IDs")
    rows = []
    for cid in sorted(ids):
        path = "cards/" + cid + ".json"
        require(CARD.fullmatch(path) is not None, "invalid card ID")
        record = git(repo, "--literal-pathspecs", "ls-tree", "-z", "--full-tree",
                     revision, "--", path)
        entries = [x for x in record.split(b"\0") if x]
        require(len(entries) == 1, "missing exact card")
        meta, name = entries[0].split(b"\t", 1)
        mode, kind, sha = meta.decode("ascii").split()
        require(name.decode() == path and kind == "blob" and mode in ("100644", "100755"),
                "not an exact regular card")
        raw = git(repo, "cat-file", "blob", sha)
        require(blob(raw) == sha, "source blob mismatch")
        rows.append(dict(path=path, blob=sha, source=raw.decode("utf-8")))
    doc = dict(format="ARGO_SELECTED_CARD_CORPUS_R01", repository="Sangaa/ARGO-Library",
               revision=revision, scope="SELECTED_CARDS_ONLY", cards=rows)
    raw = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    load(raw, blob(raw), revision)
    return raw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--card", action="append", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    try:
        raw = export(a.repo, a.revision, a.card)
        with Path(a.output).open("xb") as f:
            f.write(raw)
        if Path(a.output).read_bytes() != raw:
            raise ValueError("export readback mismatch")
    except (ValueError, OSError, TypeError, subprocess.SubprocessError) as e:
        print(json.dumps({"status": "UNAVAILABLE", "error": str(e)}))
        return 2
    print(json.dumps({"status": "SELECTED_CORPUS_EXPORTED", "blob": blob(raw),
                      "revision": a.revision, "scope": "SELECTED_CARDS_ONLY",
                      "cards": len(a.card), "bytes": len(raw), "authority": "NONE"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
