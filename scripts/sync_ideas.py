import json, os, pathlib, re, urllib.request, datetime

STAGES = {"Potential","Under review","Prioritized","In development","Community testing","Released","Closed"}
SOURCE = "https://github.com/Aggredicus/Aggredicus/discussions/"
QUERY = """query($cursor:String) {
 repository(owner:"Aggredicus",name:"Aggredicus") {
  isPrivate
  discussions(first:50,after:$cursor) {
   pageInfo { hasNextPage endCursor }
   nodes { number title bodyText url createdAt updatedAt closed upvoteCount category { slug } comments { totalCount } }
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

def normalize(rows, decisions):
    out = []
    for row in rows:
        if row["category"]["slug"] != "ideas":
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

def main():
    token = os.environ.get("DISCUSSIONS_TOKEN")
    if not token:
        raise RuntimeError("Missing read token")
    decisions = json.loads(pathlib.Path("roadmap.json").read_text())
    items = normalize(collect(token),decisions)
    result = {"status":"ok","generatedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ideas":items}
    path = pathlib.Path("data/ideas.json")
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Synchronized",len(items),"public ideas")

if __name__ == "__main__":
    main()
