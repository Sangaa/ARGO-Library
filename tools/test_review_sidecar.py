import unittest
from review_sidecar import check_sidecar
from review_binding import git_blob
class TestSidecar(unittest.TestCase):
    def test_cases(self):
        c=b'{"id":"example"}'; r=b'review'; m={'card_id':'example','card_blob':git_blob(c),'review_blob':git_blob(r)}
        for card,review,record,expected in [(c,r,m,'BOUND_REVIEW_SOURCE'),(c,r+b'!',m,'STALE_REVIEW_SOURCE'),(c,None,m,'MISSING_REVIEW_SOURCE'),(c,r,{**m,'review_blob':'bad'},'INVALID_REVIEW'),(c+b' ',r,m,'STALE_OR_WRONG_SUBJECT'),(c,r,None,'NO_REVIEW')]:
            with self.subTest(expected=expected):
                self.assertEqual(check_sidecar('example',card,review,record),expected)
if __name__=='__main__': unittest.main()
