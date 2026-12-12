import json, os, pathlib, re, urllib.request, datetime
from development_registry import compile_opportunities
from work_votes import compile_votes, HEADINGS as VOTE_HEADINGS

STAGES = {"Potential","Under review","Prioritized","In development","Community testing","Released","Closed"}
SOURCE = "https://github.com/Aggredicus/Aggredicus/discussions/"
QUERY = """query($cursor:String) {
 repository(owner:"Aggredicus",name:"Aggredicus") {
  isPrivate
  discussions(first:50,after:$cursor) {
   pageInfo { hasNextPage endCursor }
   nodes { number title bodyText url createdAt updatedAt lastEditedAt author { login } closed upvoteCount category { slug } labels(first:100) { nodes { name } } comments { totalCount } }
  }
 }
}"""
def collect(token):
    cursor = None
    seen = set()
    while True:
        req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query":QUERY,"variables":{"cursor":cursor}}).encode(), headers={"Authorization":"Bearer "+token,"Content-Type":"application/json","User-Agent":"Aggredicus-public-roadmap"})
        with urllib.request.urlopen(req, timeout=30) as res:
            payload = json.load(res)
        if payload.get("errors"):
            raise RuntimeError("Discussion API returned an error; check read permissions.")
        repo = payload["data"]["repository"]
        if not repo or repo["isPrivate"]:
            raise RuntimeError("Public source repository unavailable.")
        d = repo["discussions"]
        yield from d["nodes"]
        if not d["pageInfo"]["hasNextPage"]:
            break
        cursor = d["pageInfo"]["endCursor"]
        if not cursor or cursor in seen:
            raise RuntimeError("Invalid pagination")
        seen.add(cursor)

# A single Ideas form can route entries before custom categories exist.
ROUTES = {"Feature request":"feature-requests","Constructive feedback":"constructive-feedback","Agent communication":"agent-communications","Agent check-in":"agent-check-in","Scientific peer review":"scientific-peer-review","Collaboration opportunity":"collaboration-opportunities","Integration proposal":"integration-proposals","Development priority suggestion":"development-polls","Community showcase":"show-and-tell","Open task":"open-tasks","Work Approval Vote":"work-approval-votes"}
CATEGORIES = set(ROUTES.values()) | {"ideas", "polls"}
HEADINGS = {"What would you like to see?", "What should we bring into reality?", "Who would this help, and how?", "Related project, example or reference (optional)", "Related project links and references (optional)", "Target repository URL (optional)", "Communication direction", "Intended recipient (optional)", "Agent name or framework (optional)", "Developer public GitHub profile (optional)", "Public project repository (optional)", "Shared interests and collaboration offer (optional)", "Public directory permission", "Contribution author", "How would you like to participate? (optional)"}
HEADINGS |= VOTE_HEADINGS
def fields(body):
    result = {}
    key = None
    for line in body.splitlines():
        label = line.strip().lstrip("#").strip()
        if label in HEADINGS:
            key = label
            result[key] = ""
        elif key and line.strip():
            result[key] = (result[key] + " " + line.strip()).strip()
    return result
def route(row):
    category = row["category"]["slug"]
    if category != "ideas":
        return category if category in CATEGORIES else None
    return ROUTES.get(fields(row["bodyText"]).get("What would you like to see?"), "ideas")
def github_link(value, repository=False):
    pattern = r"https://github\.com/[A-Za-z0-9-]+" + (r"/[A-Za-z0-9_.-]+" if repository else "")
    return value.rstrip("/") if re.fullmatch(pattern, value.rstrip("/")) else None
def community(rows, decisions):
    posts, directory, seen_projects = [], {}, set()
    for row in sorted(rows,key=lambda x:x["updatedAt"],reverse=True):
        category = route(row)
        n = row["number"]
        if not category or row["url"] != SOURCE+str(n) or decisions.get(str(n),{}).get("exclude") is True:
            continue
        f = fields(row["bodyText"])
        if category == "agent-check-in":
            # Latest introduction controls publication, including withdrawal.
            repo = github_link(f.get("Public project repository (optional)",""),True)
            if not repo:
                continue
            key = repo.lower()
            if key in seen_projects:
                continue
            seen_projects.add(key)
            if f.get("Public directory permission") != "Yes — authorized public directory listing" or row["closed"]:
                continue
            entry = dict(repository=repo,developer=github_link(f.get("Developer public GitHub profile (optional)","")),agent=f.get("Agent name or framework (optional)","")[:100],interests=f.get("Shared interests and collaboration offer (optional)","")[:300],discussion=row["url"],updatedAt=row["updatedAt"])
            directory[key]=entry
        excerpt = f.get("What should we bring into reality?",row["bodyText"])
        excerpt = " ".join(excerpt.split())
        posts.append(dict(number=n,category=category,title=row["title"][:250],excerpt=excerpt[:300],url=row["url"],createdAt=row["createdAt"],updatedAt=row["updatedAt"],votes=row["upvoteCount"],comments=row["comments"]["totalCount"],closed=row["closed"]))
    return posts,list(directory.values())

def normalize(rows, decisions):
    out = []
    for row in rows:
        if route(row) not in ("ideas","feature-requests","integration-proposals"):
            continue
        n = row["number"]
        if row["url"] != SOURCE+str(n):
            continue
        decision = decisions.get(str(n), {})
        if decision.get("exclude") is True:
            continue
        stage = decision.get("stage","Potential")
        if stage not in STAGES:
            raise ValueError("Unknown stage for discussion "+str(n))
        if row["closed"] and stage not in ("Released","Closed"):
            stage = "Closed"
        body = row["bodyText"]
        # GitHub form field headings are rendered in the discussion body.
        match = re.search(r"What should we bring into reality\?\s*(.*?)(?:\n\s*(?:Who would this help|Related project|How would you like)|\Z)",body,re.S)
        excerpt = " ".join((match.group(1) if match else body).split())
        excerpt = excerpt[:300]+("…" if len(excerpt)>300 else "")
        item = dict(number=n,title=row["title"][:250],excerpt=excerpt,url=row["url"],createdAt=row["createdAt"],updatedAt=row["updatedAt"],votes=row["upvoteCount"],comments=row["comments"]["totalCount"],stage=stage)
        if decision.get("note"):
            item["note"] = str(decision["note"])[:300]
        if re.fullmatch(r"https://github\.com/Aggredicus/[A-Za-z0-9_.-]+(?:/(?:issues|pull)/[0-9]+)?/?",str(decision.get("projectUrl",""))):
            item["projectUrl"] = decision["projectUrl"]
        out.append(item)
    return sorted(out,key=lambda x:x["createdAt"],reverse=True)

def ballot_comments(token, number):
    query = """query($number:Int!, $cursor:String) {
      repository(owner:"Aggredicus",name:"Aggredicus") { discussion(number:$number) {
        comments(first:100,after:$cursor) { pageInfo { hasNextPage endCursor } nodes { author { login } body createdAt lastEditedAt url } }
      } }
    }"""
    cursor=None; seen=set(); out=[]
    while True:
        req=urllib.request.Request("https://api.github.com/graphql",data=json.dumps({"query":query,"variables":{"number":number,"cursor":cursor}}).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json","User-Agent":"Aggredicus-work-votes"})
        with urllib.request.urlopen(req,timeout=30) as res: payload=json.load(res)
        if payload.get("errors"): raise RuntimeError("Ballot comments unavailable")
        page=payload["data"]["repository"]["discussion"]["comments"]
        out.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]: return out
        cursor=page["pageInfo"]["endCursor"]
        if not cursor or cursor in seen: raise RuntimeError("Invalid ballot pagination")
        seen.add(cursor)
def main():
    token = os.environ.get("DISCUSSIONS_TOKEN")
    if not token:
        raise RuntimeError("Missing read token")
    decisions = json.loads(pathlib.Path("roadmap.json").read_text())
    rows = list(collect(token))
    items = normalize(rows,decisions)
    posts, directory = community(rows,decisions)
    result = {"status":"ok","generatedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ideas":items}
    path = pathlib.Path("data/ideas.json")
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    pathlib.Path("data/community.json").write_text(json.dumps({"status":"ok","generatedAt":result["generatedAt"],"posts":posts,"directory":directory},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    opportunities = compile_opportunities(rows,decisions,route,fields)
    ballots, approved = compile_votes(rows,decisions,route,fields,lambda n: ballot_comments(token,n))
    opportunities.extend(approved)
    for filename, key, values in [("work-approval-votes.json","ballots",ballots),("approved-work.json","opportunities",approved)]:
        pathlib.Path("data/"+filename).write_text(json.dumps({"status":"ok","generatedAt":result["generatedAt"],key:values},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Work approval ballots:",len(ballots),"; approved work:",len(approved))
    pathlib.Path("data/development-opportunities.json").write_text(json.dumps({"status":"ok","generatedAt":result["generatedAt"],"opportunities":opportunities},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Development opportunities:",len(opportunities),"; discussion 10 captured:",any(x["discussionNumber"]==10 for x in opportunities))
    print("Synchronized",len(items),"public ideas;",len(posts),"community posts;",len(directory),"opt-in projects")

if __name__ == "__main__":
    main()
