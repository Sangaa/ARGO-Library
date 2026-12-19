"""Regression against the actual pinned library card and review."""
import json
import unittest
from pathlib import Path
from review_sidecar import check_sidecar

ROOT = Path(__file__).resolve().parents[1]

class LiveFixture(unittest.TestCase):
    def test_pinned_review(self):
        record = json.loads((ROOT / "evaluation/THOTH_REVIEW_LINK_173_2026-12-19.json").read_text(encoding="utf-8"))
        cid = record["card_id"]
        card = (ROOT / "cards" / (cid + ".json")).read_bytes()
        review = (ROOT / record["review_path"]).read_bytes()
        self.assertEqual(check_sidecar(cid, card, review, record), "BOUND_REVIEW_SOURCE")
        self.assertEqual(check_sidecar(cid, card, review + b"\n", record), "STALE_REVIEW_SOURCE")
        self.assertIs(record["independent"], False)

if __name__ == "__main__":
    unittest.main()
