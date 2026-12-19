import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools'
EXPECTED = {'test_review_binding.py', 'test_review_sidecar.py', 'test_review_live_fixture.py', 'test_review_evidence.py', 'test_review_search.py'}

def main():
    if not EXPECTED <= {p.name for p in TOOLS.glob('test_review*.py')}:
        return 1
    suite = unittest.defaultTestLoader.discover(str(TOOLS), pattern='test_review*.py')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return int(not result.wasSuccessful() or bool(result.skipped) or bool(result.expectedFailures) or result.testsRun < 17)

if __name__ == '__main__':
    sys.exit(main())
