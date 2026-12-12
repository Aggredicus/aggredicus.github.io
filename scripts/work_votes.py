"""Owner-issued, immutable-scope public work ballots; fail closed."""
import datetime as dt
import re
from development_registry import own_repo, SOURCE, active_claims, links
VOTERS="Voting contributors (@GitHub usernames)"
QUORUM="Minimum votes for quorum"
THRESHOLD="Minimum approvals (optional)"
HOURS="Voting period in hours"
SCOPE="Approved work scope"
CRITERIA="Acceptance criteria"
ORIGIN="Originating discussion number (optional)"
HEADINGS={VOTERS,QUORUM,THRESHOLD,HOURS,SCOPE,CRITERIA,ORIGIN}
def date(s):
    return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
def ballot(row,fields):
    if (row.get("author") or {}).get("login","").lower()!="aggredicus" or row.get("lastEditedAt") or row["url"]!=SOURCE+str(row["number"]): return None
    f=fields(row["bodyText"])
    raw=f.get(VOTERS,"")
    people=raw.replace(","," ").split()
    if not 1<=len(people)<=20 or any(not re.fullmatch(r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?",x) for x in people): return None
    voters=list(dict.fromkeys(x[1:].lower() for x in people))
    if len(voters)!=len(people): return None
    try:
        quorum=int(f.get(QUORUM,""))
        hours=int(f.get(HOURS,""))
        raw_threshold=f.get(THRESHOLD,"").strip()
        threshold=len(voters)//2+1 if raw_threshold in ("","_No response_","No response") else int(raw_threshold)
        start=date(row["createdAt"])
        if not 1<=quorum<=len(voters) or not len(voters)//2+1<=threshold<=len(voters) or not 1<=hours<=720: return None
        end=start+dt.timedelta(hours=hours)
    except (TypeError,ValueError,KeyError,OverflowError): return None
    target=f.get("Target repository URL (optional)","").strip()
    scope=f.get(SCOPE,"").strip()
    criteria=f.get(CRITERIA,"").strip()
    if not own_repo(target) or target.rstrip("/").lower() in ("https://github.com/aggredicus/.github","https://github.com/aggredicus/aggredicus","https://github.com/aggredicus/aggredicus.github.io","https://github.com/aggredicus/conscios","https://github.com/aggredicus/.","https://github.com/aggredicus/..") or not 1<=len(scope)<=2000 or not 1<=len(criteria)<=2000: return None
    origin=f.get(ORIGIN,"").strip().lstrip("#")
    return dict(voters=voters,quorum=quorum,threshold=threshold,openedAt=start.isoformat(),deadline=end.isoformat(),targetRepository=target,scope=scope,acceptanceCriteria=[criteria],originDiscussion=SOURCE+origin if re.fullmatch(r"[1-9][0-9]*",origin) else None,relatedProjects=links(f.get("Related project links and references (optional)","")))
def tally(row,config,comments,now):
    start=date(config["openedAt"]); deadline=date(config["deadline"])
    votes={}
    for c in sorted(comments,key=lambda x:(x["createdAt"],x["url"])):
        voter=(c.get("author") or {}).get("login","").lower()
        choice=c.get("body","").strip().upper()
        created=date(c["createdAt"])
        if voter not in config["voters"] or voter in votes or c.get("lastEditedAt") or not start<=created<=min(deadline,now) or choice not in ("VOTE APPROVE","VOTE REJECT","VOTE ABSTAIN"): continue
        votes[voter]={"voter":voter,"choice":choice.split()[1].lower(),"url":c["url"],"castAt":created.isoformat()}
    counts={x:sum(v["choice"]==x for v in votes.values()) for x in ("approve","reject","abstain")}
    complete=len(votes)==len(config["voters"]) or now>=deadline
    if row.get("closed") or any(x.get("name") in ("human-review-required","completed") for x in row.get("labels",{}).get("nodes",[])):
        state="withdrawn"
    elif not complete: state="voting"
    elif len(votes)<config["quorum"]: state="no-quorum"
    elif counts["approve"]<config["threshold"]: state="rejected"
    else: state="approved"
    return dict(status=state,votes=list(votes.values()),counts=counts,received=len(votes),waiting=[v for v in config["voters"] if v not in votes],complete=complete)
def compile_votes(rows,decisions,route,fields,load_comments,now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    ballots=[]; approved=[]
    for row in rows:
        if route(row)!="work-approval-votes": continue
        n=row["number"]; decision=decisions.get(str(n),{})
        if decision.get("exclude") is True or row["url"]!=SOURCE+str(n): continue
        base=dict(id=f"VOTE-{n:04d}",discussionNumber=n,sourceUrl=row["url"],title=row["title"][:250],updatedAt=row["updatedAt"])
        config=ballot(row,fields)
        if not config:
            ballots.append(dict(base,status="invalid",notice="Requires an unedited owner-authored ballot with valid electorate, majority threshold, scope, eligible repository and deadline."))
            continue
        result=tally(row,config,load_comments(n),now)
        if decision.get("stage") in ("Closed","Released"): result["status"]="withdrawn"
        record=dict(base,**config,**result)
        ballots.append(record)
        if result["status"]=="approved":
            approved.append(dict(id=f"OPP-{n:04d}",discussionNumber=n,sourceUrl=row["url"],title=base["title"],summary=config["scope"],category="work-approval-votes",status="open",phase="implementation",authorizationSource=base["id"],voteStatus="approved",approvedAtOrBefore=now.isoformat(),authorizedActivities=["scoped-implementation","scoped-testing"],proposedRepository=config["targetRepository"],targetRepository=config["targetRepository"],relatedProjects=config["relatedProjects"],scope=config["scope"],acceptanceCriteria=config["acceptanceCriteria"],activeClaims=active_claims(decision.get("claims"),now),relatedWork=[],originDiscussion=config["originDiscussion"],reviewRequired=True,updatedAt=row["updatedAt"],notice="Vote authorizes scoped contribution only. Check current ballot, repository policies, operator approval and review; never auto-merge or modify protected systems."))
    return ballots,approved
