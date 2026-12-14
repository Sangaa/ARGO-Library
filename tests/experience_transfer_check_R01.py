"""Run against actual disposable Git objects; no fabricated passing references."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "experience_transfer_check.py"


class Transfer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.lib = self.root / "lib"
        self.work = self.root / "work"
        for repo in (self.lib, self.work):
            repo.mkdir()
            self.git(repo, "init", "-q")
            self.git(repo, "config", "user.name", "Fixture")
            self.git(repo, "config", "user.email", "fixture@example.invalid")
            self.git(repo, "config", "commit.gpgsign", "false")
        rev, blob = self.write(self.lib, "cards/source.json", {"id": "source"})
        self.record = {"source_card": {"id": "source", "revision": rev, "blob": blob},
                       "consumer": "fixture", "target_problem": "retry",
                       "status": "RETRIEVED", "outcome": "NOT_APPLIED",
                       "limitations": "synthetic no causal inference"}

    def git(self, repo, *args):
        return subprocess.check_output(["git", "-C", str(repo), *args],
                                       text=True, stderr=subprocess.PIPE).strip()

    def write(self, repo, path, value):
        f = repo / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(value), encoding="utf-8")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-qm", "fixture")
        return self.git(repo, "rev-parse", "HEAD"), self.git(repo, "rev-parse", "HEAD:" + path)

    def applied(self, stage="APPLIED_REPORTED", outcome="UNKNOWN"):
        r = copy.deepcopy(self.record)
        r.update(status=stage, outcome=outcome, changed_action="use alternate method")
        if stage in ("OUTCOME_EVIDENCED", "INDEPENDENTLY_VALIDATED"):
            rev, blob = self.write(self.work, "result.json", {"exit": 0})
            r["result_evidence"] = dict(revision=rev, blob=blob, path="result.json")
        payload = copy.deepcopy(r)
        if stage == "INDEPENDENTLY_VALIDATED":
            payload["independent_review_ref"] = "reported-review"
        rev, blob = self.write(self.work, "reuse.json", payload)
        r.update(artifact=dict(revision=rev, blob=blob, path="reuse.json"), artifact_record=payload)
        return r

    def run_check(self, r):
        f = self.root / "record.json"
        f.write_text(json.dumps(r), encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", str(TOOL), str(f),
                            "--library", str(self.lib), "--work", str(self.work)],
                           capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_retrieved_only(self):
        code, out = self.run_check(self.record)
        self.assertEqual((code, out["status"], out["causal_improvement"]),
                         (0, "SOURCE_BOUND_RETRIEVAL_RECORDED", "NOT_ESTABLISHED"))

    def test_read_not_success(self):
        self.record["outcome"] = "SUCCESS"
        code, out = self.run_check(self.record)
        self.assertEqual((code, out["status"]), (2, "UNVERIFIED"))

    def test_applied_report_bound(self):
        code, out = self.run_check(self.applied())
        self.assertEqual((code, out["status"]), (0, "APPLICATION_RECORD_BOUND_ONLY"))

    def test_changed_action_mismatch(self):
        r = self.applied()
        r["changed_action"] = "different"
        code, out = self.run_check(r)
        self.assertEqual((code, out["status"]), (2, "UNVERIFIED"))

    def test_result_reference_bound_not_semantic_proof(self):
        r = self.applied("OUTCOME_EVIDENCED", "SUCCESS")
        code, out = self.run_check(r)
        self.assertEqual((code, out["status"]), (0, "OUTCOME_RECORD_AND_EVIDENCE_BOUND_ONLY"))
        r["result_evidence"]["blob"] = "a"*40
        code, out = self.run_check(r)
        self.assertEqual((code, out["status"]), (2, "UNVERIFIED"))

    def test_independence_never_certified(self):
        code, out = self.run_check(self.applied("INDEPENDENTLY_VALIDATED", "MIXED"))
        self.assertEqual((code, out["status"], out["independent_validation"]),
                         (0, "INDEPENDENT_REVIEW_REPORTED_NOT_VERIFIED", "NOT_VERIFIED"))

    def test_invalid_source_revision(self):
        self.record["source_card"]["revision"] = self.record["source_card"]["blob"]
        code, out = self.run_check(self.record)
        self.assertEqual((code, out["status"]), (2, "UNVERIFIED"))

if __name__ == "__main__":
    unittest.main()
