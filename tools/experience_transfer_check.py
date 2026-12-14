#!/usr/bin/env python3
"""Check immutable experience reuse references, not the truth of a reuse claim.

Source: templates/REUSE.md and session operation architecture R01.
Read-only local Git. A consuming artifact must contain the exact source card
revision, blob and ID plus the stated changed action. That is evidence of a
recorded link, not proof of application, causal benefit or independent review.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

OID = re.compile(r"[0-9a-f]{40}")
CARD = re.compile(r"[a-z0-9-]+")


def git(repo, *args):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", repo, *args], check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")
    ).stdout


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def text(x):
    return isinstance(x, str) and bool(x.strip())


def file_at(repo, revision, path):
    require(isinstance(revision, str) and OID.fullmatch(revision), "full commit OID required")
    require(git(repo, "cat-file", "-t", revision).strip() == b"commit", "not a commit")
    require(text(path) and not path.startswith("/") and
            all(p not in ("", ".", "..") for p in path.split("/")), "invalid path")
    raw = git(repo, "--literal-pathspecs", "ls-tree", "-z", "--full-tree", revision, "--", path)
    entries = [x for x in raw.split(b"\0") if x]
    require(len(entries) == 1, "missing exact file")
    meta, name = entries[0].split(b"\t", 1)
    mode, kind, sha = meta.decode("ascii").split()
    require(name.decode("utf-8") == path and kind == "blob" and
            mode in ("100644", "100755"), "not an exact regular file")
    data = git(repo, "cat-file", "blob", sha)
    require(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == sha,
            "blob identity mismatch")
    return sha, data


def check(record, library, work):
    require(isinstance(record, dict), "record must be an object")
    source = record["source_card"]
    cid = source["id"]
    require(isinstance(cid, str) and CARD.fullmatch(cid), "invalid card ID")
    sha, raw = file_at(library, source["revision"], "cards/" + cid + ".json")
    card = json.loads(raw)
    require(sha == source["blob"] and card["id"] == cid, "source binding mismatch")
    stage = record["status"]
    require(stage in ("RETRIEVED", "APPLIED_REPORTED", "OUTCOME_EVIDENCED",
                      "INDEPENDENTLY_VALIDATED"), "unknown reuse stage")
    require(text(record.get("consumer")) and text(record.get("target_problem"))
            and text(record.get("limitations")), "missing reuse context")
    outcome = record["outcome"]
    require(outcome in ("NOT_APPLIED", "UNKNOWN", "SUCCESS", "FAILURE", "MIXED"),
            "unknown outcome")
    out = {"source_card": cid, "source_revision": source["revision"], "source_blob": sha,
           "reported_stage": stage, "reported_outcome": outcome, "authority": "NONE",
           "causal_improvement": "NOT_ESTABLISHED", "independent_validation": "NOT_VERIFIED"}
    if stage == "RETRIEVED":
        require(outcome == "NOT_APPLIED" and not record.get("artifact"),
                "retrieval is not an applied outcome")
        out["status"] = "SOURCE_BOUND_RETRIEVAL_RECORDED"
        return out
    require(text(record.get("changed_action")) and outcome != "NOT_APPLIED",
            "application requires a changed action")
    artifact = record["artifact"]
    artsha, content = file_at(work, artifact["revision"], artifact["path"])
    require(artsha == artifact["blob"], "artifact blob mismatch")
    # All tokens must be on the same structured, explicit reuse record.
    # A random occurrence somewhere in a long document is not sufficient.
    payload = json.loads(content)
    require(isinstance(payload, dict) and payload == record["artifact_record"],
            "consuming artifact record mismatch")
    for key in ("source_card", "consumer", "target_problem", "changed_action", "status",
                "outcome", "limitations"):
        require(key in payload and payload[key] == record[key], "unbound artifact field: " + key)
    out.update(status="APPLICATION_RECORD_BOUND_ONLY", artifact_revision=artifact["revision"],
               artifact_blob=artsha, artifact_path=artifact["path"])
    if stage in ("OUTCOME_EVIDENCED", "INDEPENDENTLY_VALIDATED"):
        evidence = record["result_evidence"]
        require(payload.get("result_evidence") == evidence, "unbound result evidence")
        evsha, _ = file_at(work, evidence["revision"], evidence["path"])
        require(evsha == evidence["blob"], "result evidence blob mismatch")
        require((evidence["revision"], evidence["path"]) !=
                (artifact["revision"], artifact["path"]), "result must be a distinct artifact")
        require(outcome in ("SUCCESS", "FAILURE", "MIXED"), "observed outcome must be specified")
        out.update(status="OUTCOME_RECORD_AND_EVIDENCE_BOUND_ONLY", result_blob=evsha)
    if stage == "INDEPENDENTLY_VALIDATED":
        # A claimed independent review remains outside the checker, even with a
        # reference. Never emit an independent-validation pass.
        require(text(payload.get("independent_review_ref")), "missing reported review reference")
        out["status"] = "INDEPENDENT_REVIEW_REPORTED_NOT_VERIFIED"
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record")
    p.add_argument("--library", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    try:
        with open(a.record, encoding="utf-8") as f:
            out = check(json.load(f), a.library, a.work)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as e:
        print(json.dumps({"status": "UNVERIFIED", "authority": "NONE", "error": str(e)}))
        return 2
    out["limit"] = "Only committed reference identity and structured record consistency; " \
                   "not semantic proof of application, observed outcome or independent review."
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
