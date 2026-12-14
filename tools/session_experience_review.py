#!/usr/bin/env python3
"""Task-scoped experience review using the existing Library search engine.

Read committed card blobs, not a mutable worktree. Partition lexical candidates
by explicit author labels or caller-declared own card IDs. Retrieval is not
application, validation, permission or a verified attribution of seat identity.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

# Load the existing engine from this tool's own trusted checkout, not from the
# arbitrary corpus checkout. Isolated Python mode does not add tools/ to sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import search
import portable_card_corpus as portable

OID = re.compile(r"[0-9a-f]{40}")
CARD_PATH = re.compile(r"cards/([a-z0-9-]+)\.json")
MAX_CARDS = 10000


def git(repo, *args):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                          check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=env, timeout=30).stdout


def review(repo, revision, query, own_authors, own_ids, limit):
    if not isinstance(revision, str) or not OID.fullmatch(revision):
        raise ValueError("full observed Library commit OID required")
    if git(repo, "cat-file", "-t", revision).strip() != b"commit":
        raise ValueError("revision is not a commit")
    raw = git(repo, "ls-tree", "-rz", "--full-tree", revision, "--", "cards/")
    entries = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        meta, path = item.split(b"\t", 1)
        mode, kind, sha = meta.decode("ascii").split()
        path = path.decode("utf-8")
        # The Library has a documented non-card entry alongside JSON cards.
        if path == "cards/README.md" and kind == "blob" and mode in ("100644", "100755"):
            continue
        match = CARD_PATH.fullmatch(path)
        if not match or kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("unsupported cards entry: " + path)
        card_id = match.group(1)
        if card_id in entries:
            raise ValueError("duplicate card ID: " + card_id)
        entries[card_id] = (path, sha)
    return rank(entries, lambda cid, sha: git(repo, "cat-file", "blob", sha),
                revision, query, own_authors, own_ids, limit, "COMMITTED_CARD_DIRECTORY")


def rank(entries, read_blob, revision, query, own_authors, own_ids, limit, scope):
    if not query.strip() or not own_authors or any(not x.strip() for x in own_authors):
        raise ValueError("task query and explicit own author labels required")
    if not 1 <= limit <= 20:
        raise ValueError("limit must be 1..20 per group")
    if not entries or len(entries) > MAX_CARDS:
        raise ValueError("empty or over-limit corpus")
    if set(own_ids) - entries.keys():
        raise ValueError("declared own card not found in pinned corpus")
    engine = Path(search.__file__).resolve()
    engine_digest = hashlib.sha256(engine.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "cards").mkdir()
        for card_id, (path, sha) in entries.items():
            blob = read_blob(card_id, sha)
            if hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest() != sha:
                raise ValueError("blob identity mismatch")
            card = json.loads(blob)
            if not isinstance(card, dict) or card.get("id") != card_id:
                raise ValueError("card identity mismatch: " + card_id)
            for key in ("title", "problem", "failure", "correction", "transfer", "limits",
                        "author", "extractor", "status"):
                if not isinstance(card.get(key), str):
                    raise ValueError("missing card text: " + card_id + ":" + key)
            if not isinstance(card.get("source"), dict):
                raise ValueError("missing source: " + card_id)
            if card["status"] not in ("SOURCE_ONLY", "USER_REPORTED", "VERIFIED_BOUNDED", "UNRESOLVED"):
                raise ValueError("unknown card status: " + card_id)
            if not isinstance(card.get("mechanisms"), list) or not card["mechanisms"] or \
                    any(not isinstance(x, str) for x in card["mechanisms"]):
                raise ValueError("invalid mechanisms: " + card_id)
            (root / path).write_bytes(blob)
        hits = search.search(query, root=root, limit=len(entries), with_concepts=True)
    groups = {"own_author_exact": [], "own_card_declared": [], "other_or_mixed_author": []}
    counts = dict.fromkeys(groups, 0)
    for score, card, matched in hits:
        cid = card["id"]
        group = ("own_author_exact" if card["author"] in own_authors else
                 "own_card_declared" if cid in own_ids else "other_or_mixed_author")
        counts[group] += 1
        if len(groups[group]) == limit:
            continue
        path, blob = entries[cid]
        groups[group].append({
            "card_id": cid, "path": path, "blob": blob, "revision": revision,
            "author_label": card["author"], "extractor_label": card["extractor"],
            "card_status": card["status"], "score": score, "matched": matched,
            "title": card["title"], "transfer": card["transfer"], "limits": card["limits"],
            "source": card["source"], "reuse_status": "RETRIEVED",
            "outcome": "NOT_APPLIED", "relevance": "NOT_ASSESSED"
        })
    return {
        "status": "LEXICAL_CANDIDATES" if hits else "NO_LEXICAL_HIT_IN_PINNED_CARDS",
        "authority": "NONE", "library_revision": revision,
        "corpus_scope": scope,
        "engine_sha256": engine_digest, "cards_read": len(entries),
        "query": query, "own_author_labels": sorted(set(own_authors)),
        "declared_own_card_ids": sorted(set(own_ids)),
        "matching_counts": counts, "per_group_limit": limit, "groups": groups,
        "own_journey_checkpoint": "RETRIEVE_SEPARATELY_IF_RELEVANT",
        "next": "ASSESS_SCOPE_AND_REUSE_OR_PROCEED_INDEPENDENTLY",
        "limit": "Lexical candidates only; exact author label/declared IDs do not "
                 "authenticate identity; mixed labels may contain own contributions. "
                 "A selected capsule covers ONLY its included cards. No journey or research-index coverage, no current remote "
                 "freshness, no semantic relevance, application or learning proof."
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    p.add_argument("--revision", required=True)
    p.add_argument("--capsule", help="explicit selected-card capsule; no Git read in this mode")
    p.add_argument("--expected-capsule-blob", help="trusted exact Git blob of capsule")
    p.add_argument("--query", required=True)
    p.add_argument("--own-author", action="append", required=True)
    p.add_argument("--own-card", action="append", default=[])
    p.add_argument("--limit", type=int, default=3)
    a = p.parse_args()
    try:
        if a.capsule is not None:
            with open(a.capsule, "rb") as f:
                raw = f.read(portable.MAX_BYTES + 1)
            entries, sources = portable.load(raw, a.expected_capsule_blob, a.revision)
            out = rank(entries, lambda cid, sha: sources[cid], a.revision, a.query,
                       a.own_author, a.own_card, a.limit, "SELECTED_CARDS_ONLY")
            out["capsule_blob"] = a.expected_capsule_blob
        else:
            if a.expected_capsule_blob is not None:
                raise ValueError("capsule blob requires explicit capsule")
            out = review(a.repo, a.revision, a.query, a.own_author, a.own_card, a.limit)
    except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError) as e:
        print(json.dumps({"status": "UNAVAILABLE", "authority": "NONE",
                          "error": str(e), "next": "CONTINUE_ELIGIBLE_WORK_WITH_LIMIT"},
                         ensure_ascii=False))
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
