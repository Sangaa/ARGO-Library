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

    def applied(self, stage="APPLIED_REPORTED", outcome="UNKNOWN", payload_edit=None):
        r = copy.deepcopy(self.record)
        r.update(status=stage, outcome=outcome, changed_action="use alternate method")
        if stage in ("OUTCOME_EVIDENCED", "INDEPENDENTLY_VALIDATED"):
            rev, blob = self.write(self.work, "result.json", {"exit": 0})
            r["result_evidence"] = dict(revision=rev, blob=blob, path="result.json")
        payload = copy.deepcopy(r)
        if stage == "INDEPENDENTLY_VALIDATED":
            payload["independent_review_ref"] = "reported-review"
        if payload_edit:
            payload_edit(payload)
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

    # CLAUDE tool test I (Research #565): ten guards the tool enforces and this
    # suite did not pin. Each test changes one field of an otherwise valid record
    # and asserts the exact refusal, so a deleted guard turns this file red.
    def refused(self, r, message):
        code, out = self.run_check(r)
        self.assertEqual((code, out["status"], out.get("error")), (2, "UNVERIFIED", message))

    def test_e01_source_blob_not_the_cards(self):
        self.record["source_card"]["blob"] = "a" * 40
        self.refused(self.record, "source binding mismatch")

    def test_e02_artifact_blob_not_the_artifacts(self):
        r = self.applied()
        r["artifact"]["blob"] = "a" * 40
        self.refused(r, "artifact blob mismatch")

    def test_e04_stage_outside_the_ladder(self):
        self.refused(self.applied(stage="PEER_BLESSED"), "unknown reuse stage")

    def test_e05_outcome_outside_the_set(self):
        self.refused(self.applied(outcome="GREAT"), "unknown outcome")

    def test_e07_record_disagrees_with_committed_artifact(self):
        r = self.applied()
        r["artifact_record"] = dict(r["artifact_record"], consumer="someone else")
        self.refused(r, "consuming artifact record mismatch")

    def test_e10_independent_stage_without_review_reference(self):
        r = self.applied("INDEPENDENTLY_VALIDATED", "SUCCESS",
                         payload_edit=lambda p: p.pop("independent_review_ref", None))
        self.refused(r, "missing reported review reference")

    def test_e12_result_evidence_absent_from_artifact(self):
        r = self.applied("OUTCOME_EVIDENCED", "SUCCESS",
                         payload_edit=lambda p: p.pop("result_evidence", None))
        self.refused(r, "unbound result evidence")

    def test_e13_no_stated_limitations(self):
        self.record.pop("limitations")
        self.refused(self.record, "missing reuse context")

    def test_e14_result_blob_not_the_files(self):
        # the artifact carries the same wrong blob, so only the blob guard decides
        fake = "a" * 40
        r = self.applied("OUTCOME_EVIDENCED", "SUCCESS",
                         payload_edit=lambda p: p["result_evidence"].update(blob=fake))
        r["result_evidence"]["blob"] = fake
        self.refused(r, "result evidence blob mismatch")

    def test_e19_source_revision_is_a_mutable_ref(self):
        self.record["source_card"]["revision"] = "HEAD"
        self.refused(self.record, "full commit OID required")

if __name__ == "__main__":
    unittest.main()
