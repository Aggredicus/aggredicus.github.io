import unittest
from sync_ideas import normalize, community, route, SOURCE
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
    def test_routing(self):
        x=row()
        x["bodyText"]="What would you like to see?\nConstructive feedback\nWhat should we bring into reality?\nBetter labels"
        self.assertEqual(route(x),"constructive-feedback")
        self.assertEqual(normalize([x],{}),[])
        self.assertEqual(community([x],{})[0][0]["category"],"constructive-feedback")
    def test_feature(self):
        self.assertEqual(normalize([row(category="feature-requests")],{})[0]["stage"],"Potential")
    def test_checkin_consent_and_deduplication(self):
        x=row(category="agent-check-in")
        x["bodyText"]="Public project repository (optional)\nhttps://github.com/example/project"
        self.assertEqual(community([x],{}),([],[]))
        x["bodyText"]+="\nPublic directory permission\nYes — authorized public directory listing"
        y=dict(x,number=2,url=SOURCE+"2",updatedAt="2026-02-01")
        posts,directory=community([x,y],{})
        self.assertEqual(len(directory),1)
        self.assertEqual(directory[0]["discussion"],y["url"])
        self.assertEqual(len(posts),1)
        self.assertEqual(normalize([x],{}),[])
    def test_reject_untrusted_repository_url(self):
        x=row(category="agent-check-in")
        x["bodyText"]="Public project repository (optional)\nhttps://github.com.evil.example/x/y\nPublic directory permission\nYes — authorized public directory listing"
        self.assertEqual(community([x],{}),([],[]))
    def test_withdrawal(self):
        x=row(category="agent-check-in")
        x["bodyText"]="Public project repository (optional)\nhttps://github.com/example/project\nPublic directory permission\nYes — authorized public directory listing"
        y=dict(x,number=2,url=SOURCE+"2",updatedAt="2026-02-01",closed=True)
        self.assertEqual(community([x,y],{}),([],[]))
if __name__=="__main__":
    unittest.main()
