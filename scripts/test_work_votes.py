import unittest, datetime as dt
from work_votes import ballot,tally,compile_votes
from sync_ideas import fields,route,SOURCE
def row():
    return dict(number=77,title="Synthetic ballot",bodyText="What would you like to see?\nWork Approval Vote\nTarget repository URL (optional)\nhttps://github.com/Aggredicus/example\nVoting contributors (@GitHub usernames)\n@alice @bob @carol\nMinimum votes for quorum\n2\nMinimum approvals (optional)\n2\nVoting period in hours\n24\nApproved work scope\nAdd unit tests only\nAcceptance criteria\nTests pass",url=SOURCE+"77",createdAt="2026-12-12T00:00:00Z",updatedAt="2026-12-12T00:00:00Z",closed=False,author={"login":"Aggredicus"},lastEditedAt=None,category={"slug":"ideas"},labels={"nodes":[]})
def vote(who,choice,when="2026-12-12T01:00:00Z",edited=None): return dict(author={"login":who},body="VOTE "+choice,createdAt=when,lastEditedAt=edited,url=SOURCE+"77#"+who+choice)
def at(hour): return dt.datetime(2026,12,12,tzinfo=dt.timezone.utc)+dt.timedelta(hours=hour)
def evaluate(votes,hour=25,r=None): 
    r=r or row()
    return compile_votes([r],{},route,fields,lambda n:votes,at(hour))
class VoteTests(unittest.TestCase):
    def test_early_approval(self):
        b,a=evaluate([vote("alice","APPROVE"),vote("bob","APPROVE"),vote("carol","REJECT")],2)
        self.assertEqual(b[0]["status"],"approved");self.assertEqual(a[0]["phase"],"implementation")
    def test_wait_until_deadline(self):
        votes=[vote("alice","APPROVE"),vote("bob","APPROVE")]
        self.assertEqual(evaluate(votes,2)[0][0]["status"],"voting")
        self.assertEqual(evaluate(votes)[0][0]["status"],"approved")
    def test_no_quorum_and_no_silence_approval(self):
        self.assertEqual(evaluate([])[0][0]["status"],"no-quorum")
        self.assertEqual(evaluate([vote("alice","APPROVE"),vote("bob","ABSTAIN")])[0][0]["status"],"rejected")
    def test_outsider_duplicate_late_edited(self):
        v=[vote("alice","APPROVE"),vote("alice","APPROVE","2026-12-12T02:00:00Z"),vote("mallory","APPROVE"),vote("bob","APPROVE","2026-12-13T01:00:00Z"),vote("carol","APPROVE",edited="2026-12-12T02:00:00Z")]
        self.assertEqual(evaluate(v)[0][0]["received"],1);self.assertEqual(evaluate(v)[1],[])
    def test_owner_and_edit_gate(self):
        for change in [{"author":{"login":"mallory"}},{"lastEditedAt":"2026-12-12T02:00:00Z"}]:
            r=row();r.update(change);self.assertEqual(evaluate([],r=r)[0][0]["status"],"invalid")
    def test_withdrawn(self):
        r=row();r["closed"]=True
        self.assertEqual(evaluate([vote("alice","APPROVE"),vote("bob","APPROVE")],r=r)[1],[])
    def test_bad_threshold_and_target(self):
        for old,new in [("Minimum approvals (optional)\n2","Minimum approvals (optional)\n1"),("Aggredicus/example","other/example"),("Aggredicus/example","Aggredicus/.github"),("Aggredicus/example","Aggredicus/ConsciOS"),("Aggredicus/example","Aggredicus/..")]:
            r=row();r["bodyText"]=r["bodyText"].replace(old,new);self.assertIsNone(ballot(r,fields))
    def test_deleted_author(self):
        r=row();r["author"]=None
        self.assertEqual(evaluate([],r=r)[0][0]["status"],"invalid")
