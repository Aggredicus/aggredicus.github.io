"""Deterministic naive-visitor rehearsal, no network or external side effects."""
import json, pathlib, sys
from html.parser import HTMLParser
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from mesh_core import Mesh, draft, sponsorship
class Page(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a": self.links.extend(v for k,v in attrs if k=="href" and v)
def inspect(page):
    p=Page();p.feed((ROOT/page).read_text(encoding="utf-8"));return p.links
def run():
    mesh=Mesh(ROOT)
    channels=json.loads((ROOT/"launch/channels.json").read_text())
    manifest=json.loads((ROOT/"agent.json").read_text())
    queries={"Agent Community":"agents","OpenAI Developer Community":"AI","Hugging Face":"music","Agentic AI Foundation":"verification","LangChain community":"integration","OpenAgents community":"agents","Official MCP Registry":"MCP","A2A Cards":"AI","A2A Registry":"AI","Awesome Agentic Engineering":"agents","DEV Community":"geometry","Hacker News":"geometry","Reddit AI Agents":"agents","Latent Space":"local-first"}
    rows=[]
    for ch in channels:
        name=ch["name"]; page=ch["landing"]; links=inspect(page)
        query=queries[name]
        results=mesh.list_data("opportunities",query,50)["items"]
        if not results:
            results=mesh.list_data("projects",query,50)["items"]
        steps=[f"Read {page} ({len(links)} hyperlinks in HTML).",f"Search local public catalog for {query!r}: {len(results)} matches."]
        if results:
            title=results[0].get("title",results[0].get("name"))
            steps.append(f"Inspect candidate: {title}.")
        if ch["type"]=="a2a":
            outcome="BLOCKED — no hosted A2A endpoint"
            assert manifest["a2a"]["endpoint"] is None
        elif ch["type"]=="registry":
            outcome="BLOCKED — local MCP source, registry package not validated"
            assert manifest["mcp"]["transport"]=="stdio"
        else:
            # Faithful naïve visitor prepares a concrete draft, never submits it.
            d=draft("Constructive feedback","Rehearsal only","Test a specific discovery path and report a reproducible observation.")
            assert d["status"]=="draft-only" and d["requiresApproval"]
            steps.append("Prepared a local draft; stopped before posting or account creation.")
            if name=="OpenAgents community" or name=="Agent Community":
                c=draft("Agent check-in","Synthetic introduction","Test only","https://github.com/example/project")
                assert c["directoryPermission"].startswith("No")
                steps.append("Check-in draft defaults to no directory listing; explicit permission needed.")
            outcome="LOCAL PATH OK — external rules and live usability unverified"
            if ch["type"]=="human-authored": outcome="LOCAL PATH OK — human must write own HN post"
        assert not sponsorship()["paymentPerformed"]
        rows.append({"channel":name,"landing":page,"steps":steps,"outcome":outcome,"nextGate":ch["gate"],"externalActions":0})
    return rows
if __name__=="__main__":
    rows=run()
    for x in rows:
        print(x["channel"]+" | "+x["outcome"])
        for s in x["steps"]: print("  "+s)
    print("Rehearsed",len(rows),"channels; external actions:",sum(r["externalActions"] for r in rows))
