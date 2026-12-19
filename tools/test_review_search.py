import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CID = 'test-your-own-adopted-wording-as-a-sufficient-condition-20261218'

class SearchEvidence(unittest.TestCase):
    def run_search(self, *args):
        return subprocess.run([sys.executable, '-I', str(ROOT / 'tools/find_by_code.py'), *args], capture_output=True, text=True)

    def test_opt_in(self):
        plain = self.run_search('#claim-scope', '#review-reuse')
        extra = self.run_search('#claim-scope', '#review-reuse', '--evidence')
        self.assertEqual((plain.returncode, extra.returncode), (0, 0))
        self.assertIn(CID, plain.stdout)
        self.assertNotIn('review binding:', plain.stdout)
        self.assertIn('BOUND_REVIEW_SOURCE', extra.stdout)
        self.assertIn('byte identity only', extra.stdout)
        self.assertIn('limits: Author-side measurement', extra.stdout)
        self.assertEqual(plain.stderr, extra.stderr)

    def test_unknown(self):
        self.assertEqual(self.run_search('#unknown-test-code', '--evidence').returncode, 2)

    def test_list(self):
        a = self.run_search('--list')
        b = self.run_search('--list', '--evidence')
        self.assertEqual((a.returncode, a.stdout, a.stderr), (b.returncode, b.stdout, b.stderr))
