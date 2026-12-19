import unittest
from review_binding import git_blob, review_status
class TestBinding(unittest.TestCase):
    def setUp(self):
        self.data=b'{"id":"example"}'
        self.review={'card_id':'example','blob':git_blob(self.data)}
    def test_matching(self):
        self.assertEqual(review_status('example',self.data,self.review),'BOUND_REVIEW')
    def test_changed(self):
        self.assertEqual(review_status('example',self.data+b'\n',self.review),'STALE_OR_WRONG_SUBJECT')
    def test_absent(self):
        self.assertEqual(review_status('example',self.data,None),'NO_REVIEW')
    def test_wrong_id(self):
        self.assertEqual(review_status('example',self.data,dict(self.review,card_id='other')),'STALE_OR_WRONG_SUBJECT')
    def test_malformed(self):
        for review in ({}, [], {'card_id':'example'}, {'card_id':'example','blob':None}):
            with self.subTest(review=review):
                self.assertEqual(review_status('example',self.data,review),'INVALID_REVIEW')
    def test_invalid_card(self):
        for data in (b'{}', b'[]', b'broken', b'{"id":"other"}'):
            with self.subTest(data=data):
                self.assertEqual(review_status('example',data,dict(self.review,blob=git_blob(data))),'INVALID_CARD')
    def test_invalid_digest(self):
        self.assertEqual(review_status('example',self.data,dict(self.review,blob='bad')),'INVALID_REVIEW')
if __name__=='__main__': unittest.main()
