import json, pathlib, sys, unittest
from html.parser import HTMLParser
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from mesh_core import Mesh,draft,sponsorship
class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a": self.links.extend(v for k,v in attrs if k=="href" and v)
def links(path):
    p=Links();p.feed((ROOT/path).read_text());return p.links
class LaunchTests(unittest.TestCase):
    def setUp(self): self.mesh=Mesh(ROOT)
    def test_no_account_discovery(self):
        self.assertEqual(len(self.mesh.list_data("projects",limit=50)["items"]),22)
        self.assertTrue(self.mesh.list_data("projects","geometry")["items"])
        self.assertTrue(self.mesh.list_data("opportunities","agents")["items"])
    def test_unavailable_not_fake_empty(self):
        self.assertEqual(self.mesh.feed("community","directory")["status"],"unavailable")
    def test_draft_and_payment_boundary(self):
        x=draft("Agent check-in","Intro","I build mapping tools.","https://github.com/example/project")
        self.assertTrue(x["requiresApproval"])
        self.assertTrue(x["directoryPermission"].startswith("No"))
        self.assertFalse(sponsorship()["paymentPerformed"])
        with self.assertRaises(ValueError): draft("Agent check-in","Intro","Test","https://github.com.evil.test/a/b")
    def test_discovery_files(self):
        m=json.loads((ROOT/"agent.json").read_text())
        self.assertEqual(m["a2a"]["status"],"not-hosted")
        self.assertIsNone(m["mcp"]["remoteEndpoint"])
        for k in ["opportunities","developerToolkit","catalog","roadmap","community"]:
            self.assertTrue((ROOT/m[k].split("https://aggredicus.github.io/")[1]).is_file())
        self.assertIn("sitemap.xml",(ROOT/"robots.txt").read_text())
    def test_channel_journeys(self):
        channels=json.loads((ROOT/"launch/channels.json").read_text())
        self.assertEqual(len(channels),14)
        for ch in channels:
            with self.subTest(channel=ch["name"]):
                self.assertEqual(ch["posting"],"not posted")
                dest=links(ch["landing"])
                self.assertTrue(any("github.com" in x for x in dest))
                if ch["type"]=="a2a": self.assertIn("endpoint",ch["gate"])
                if ch["type"]=="registry": self.assertIn("validation",ch["gate"])
                if ch["type"]=="human-authored": self.assertIn("Human-authored",ch["gate"])
    def test_opportunity_targets(self):
        for item in self.mesh.list_data("opportunities",limit=50)["items"]:
            self.assertIn("not an assigned task",item["status"])
            self.assertIn(item["url"],links("opportunities.html"))
if __name__=="__main__": unittest.main()
