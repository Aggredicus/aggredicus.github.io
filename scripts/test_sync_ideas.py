import unittest
from sync_ideas import normalize, SOURCE
def row(n=1,category="ideas",closed=False):
    return dict(number=n,title="Test idea",bodyText="What should we bring into reality?\nBuild a garden planner.\nWho would this help, and how?\nGrowers.",url=SOURCE+str(n),createdAt="2026-01-01",updatedAt="2026-01-02",closed=closed,upvoteCount=2,category={"slug":category},comments={"totalCount":3})
class TestFeed(unittest.TestCase):
    def test_candidate(self):
        x=normalize([row()],{})[0]
        self.assertEqual(x["stage"],"Potential")
        self.assertEqual(x["excerpt"],"Build a garden planner.")
        self.assertEqual(x["votes"],2)
    def test_filter(self):
        self.assertEqual(normalize([row(category="announcements")],{}),[])
        self.assertEqual(normalize([row()],{"1":{"exclude":True}}),[])
    def test_stage(self):
        self.assertEqual(normalize([row()],{"1":{"stage":"Prioritized"}})[0]["stage"],"Prioritized")
        self.assertEqual(normalize([row(closed=True)],{})[0]["stage"],"Closed")
    def test_invalid(self):
        with self.assertRaises(ValueError):
            normalize([row()],{"1":{"stage":"Unknown"}})
if __name__=="__main__":
    unittest.main()
