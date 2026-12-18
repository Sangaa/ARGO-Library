"""Cross-repository smoke test: actual decision CLI and actual Library engine.
The ledger is synthetic; no live session or semantic ranking is being measured.
Existing CI already supplies the Research checkout. Missing checkout fails.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LIB = Path(__file__).resolve().parents[1]
RESEARCH = Path(os.environ.get("ARGO_RESEARCH_PATH", str(LIB / ".research-checkout")))
REV = "935054ea5830ffaa7755fa1f12597ab4d8f81797"
CARD = "author-owned-closure-through-cross-seat-reuse-20261214"


class CrossRepository(unittest.TestCase):
    def test_real_engine_with_decision_interface(self):
        tool = RESEARCH / "tools" / "session_decision.py"
        self.assertTrue(tool.is_file(), "actual Research decision interface required: "
                        f"{tool} is missing; set ARGO_RESEARCH_PATH to an ARGO-Research "
                        "checkout (default: .research-checkout beside this Library)")
        head = subprocess.check_output(["git", "-C", str(RESEARCH), "rev-parse", "HEAD"],
                                       text=True).strip()
        print("Research checkout:", head, "Library corpus:", REV, flush=True)
        data = json.loads((RESEARCH / "tools" / "session-decision-example.json").read_text())
        for task in data["ledger"]["tasks"]:
            task["experience"] = dict(query="author-owned closure cross-seat reuse",
                                      revision=REV, own_authors=["HORUS"], own_cards=[CARD])
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "input.json"
            f.write_text(json.dumps(data), encoding="utf-8")
            cmd = [sys.executable, "-I", str(tool), str(f), "--repo", str(RESEARCH),
                   "--library", str(LIB)]
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=150)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            out = json.loads(p.stdout)
            self.assertEqual(out["status"], "CONTINUE_ELIGIBLE_WORK")
            self.assertEqual(out["next"]["method"], "api")
            exp = out["experience"]
            self.assertEqual((exp["status"], exp["library_revision"]),
                             ("LEXICAL_CANDIDATES", REV))
            self.assertGreaterEqual(exp["cards_read"], 138)
            rows = [row for group in exp["groups"].values() for row in group]
            self.assertIn(CARD, [row["card_id"] for row in rows])
            self.assertTrue(all(row["reuse_status"] == "RETRIEVED" and
                                row["outcome"] == "NOT_APPLIED" for row in rows))
            print("Actual cross-repository retrieval:", exp["cards_read"], "cards;",
                  len(rows), "bounded candidates; no application claim", flush=True)

if __name__ == "__main__":
    unittest.main()
