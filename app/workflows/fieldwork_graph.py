"""One LangGraph per request. No persistent state or shared progress queue."""
from time import perf_counter
from typing import Any, TypedDict
from langgraph.graph import StateGraph, START, END
from app.agents.writer import topics, matches, unique, complete, profile
from app.agents.fieldwork_passages import is_forecast


class State(TypedDict, total=False):
    question: str
    plan: Any
    research: Any
    analysis: Any
    verification: Any
    conflict_detection: Any
    missing: list[str]
    retried: bool
    notes: list[str]
    elapsed: dict[str,float]


def gaps(state):
    checks = unique([d.model_dump() for d in state["verification"].decisions],"claim_id")
    sources = unique([s.model_dump(mode="json") for s in state["research"].sources],"source_id")
    evidence = []
    for claim in state["analysis"].claims:
        if checks.get(claim.claim_id,{}).get("verdict")!="supported":
            continue
        for e in claim.evidence:
            src=sources.get(e.source_id)
            if src and profile(src) and e.quote in src["content"] and complete(e.quote) and not is_forecast(e.quote):
                evidence.append(e.quote)
    terms=topics(state["question"],[])
    missing=[term for term in terms if not any(matches(term,q) for q in evidence)]
    return missing or ([] if evidence else ["direct evidence"])


def changed(model,**values):
    # Check schema constraints again after combining batches.
    return type(model).model_validate({**model.model_dump(), **values})


def focus(plan,missing):
    tasks=[]
    for i,t in enumerate(plan.tasks):
        term=missing[i%len(missing)]
        query=f"{term} measured outcomes study {t.search_query}"
        # Respect the project's search query length constraint.
        for limit in (300,220,160,120,90):
            try:
                task=changed(t,search_query=query[:limit].rstrip())
                break
            except ValueError:
                continue
        else:
            raise ValueError("Invalid follow-up query")
        tasks.append(task)
    return changed(plan,tasks=tasks)


def run_graph(pipeline,question,progress=None):
    def send(stage,**info):
        if progress is not None:
            progress(stage,**info)

    def timed(times,name,fn,*args):
        start=perf_counter()
        try:
            return fn(*args)
        finally:
            times[name]=times.get(name,0.0)+perf_counter()-start

    def plan(s):
        times={}
        p=timed(times,"planner",pipeline.planner.plan,s["question"])
        send(1,tasks=len(p.tasks))
        return {"plan":p,"elapsed":times}

    def collect(s):
        times=dict(s["elapsed"])
        r=timed(times,"researcher",pipeline.researcher.research,s["plan"])
        send(2,sources=len(r.sources))
        return {"research":r,"elapsed":times}

    def analyze(s):
        times=dict(s["elapsed"])
        a=timed(times,"analysis",pipeline.analyst.analyze,s["question"],s["research"])
        send(3,claims=len(a.claims))
        return {"analysis":a,"elapsed":times}

    def verify(s):
        times=dict(s["elapsed"])
        v=timed(times,"verification",pipeline.verifier.verify,s["analysis"],s["research"])
        return {"verification":v,"elapsed":times}

    def coverage(s):
        missing=gaps(s)
        notes=list(s["notes"])
        if s["retried"] and missing:
            notes.append("Coverage still uncertain after follow-up: "+", ".join(missing)+".")
        return {"missing":missing,"notes":notes}

    def follow_up(s):
        times=dict(s["elapsed"])
        notes=["Follow-up research for "+", ".join(s["missing"])+"."]
        r,a,v=s["research"],s["analysis"],s["verification"]
        send(3,followup="search")
        out={"retried":True,"elapsed":times,"notes":notes}
        try:
            extra=timed(times,"researcher",pipeline.researcher.research,focus(s["plan"],s["missing"]))
            notes.extend(extra.warnings)
            urls={str(x.url).split("#")[0].rstrip("/") for x in r.sources}
            ids={x.source_id for x in r.sources}
            fresh=[]
            num=len(ids)+1
            for x in extra.sources:
                url=str(x.url).split("#")[0].rstrip("/")
                if url in urls:
                    continue
                urls.add(url)
                while f"S{num}" in ids:
                    num+=1
                fresh.append(changed(x,source_id=f"S{num}"))
                num+=1
                if len(fresh)==3:
                    break
            if not fresh:
                notes.append("Follow-up returned no new source URLs.")
                return out
            combined=changed(r,sources=[*r.sources,*fresh])
            subset=changed(extra,sources=fresh)
            send(3,followup="analysis")
            target="Focus on "+", ".join(s["missing"])+" for: "+s["question"]
            more=timed(times,"analysis",pipeline.analyst.analyze,target[:1000],subset)
            notes.extend(more.warnings)
            existing={" ".join(x.statement.casefold().split()) for x in a.claims}
            claim_ids={c.claim_id for c in a.claims}
            num=len(claim_ids)+1
            additions=[]
            for c in more.claims:
                text=" ".join(c.statement.casefold().split())
                if text in existing:
                    continue
                existing.add(text)
                while f"C{num}" in claim_ids:
                    num+=1
                additions.append(changed(c,claim_id=f"C{num}"))
                num+=1
            if not additions:
                notes.append("Follow-up returned no additional distinct claims.")
                return {**out,"research":combined}
            send(3,followup="verification")
            review=timed(times,"verification",pipeline.verifier.verify,changed(more,claims=additions),subset)
            new_a=changed(a,claims=[*a.claims,*additions],warnings=[*a.warnings,*more.warnings])
            new_v=changed(v,decisions=[*v.decisions,*review.decisions],warnings=[*v.warnings,*review.warnings])
            notes.append(f"Follow-up added {len(fresh)} sources and {len(additions)} claims before conflict checks.")
            return {**out,"research":combined,"analysis":new_a,"verification":new_v}
        except Exception as exc:
            notes.append(f"Follow-up failed ({type(exc).__name__}). Original results retained.")
            return out

    def conflicts(s):
        times=dict(s["elapsed"])
        send(4,sources=len(s["research"].sources),claims=len(s["analysis"].claims),followup="")
        d=timed(times,"conflict",pipeline.conflict_detector.detect,s["analysis"],s["verification"])
        return {"conflict_detection":d,"elapsed":times}

    graph=StateGraph(State)
    for node in (plan,collect,analyze,verify,coverage,follow_up,conflicts):
        graph.add_node(node.__name__,node)
    for left,right in [(START,"plan"),("plan","collect"),("collect","analyze"),("analyze","verify"),
                       ("verify","coverage"),("follow_up","coverage"),("conflicts",END)]:
        graph.add_edge(left,right)
    graph.add_conditional_edges("coverage",
        lambda s:"retry" if s["missing"] and not s["retried"] else "finish",
        {"retry":"follow_up","finish":"conflicts"})
    return graph.compile().invoke({"question":question,"retried":False,"notes":[]},
                                  config={"recursion_limit":14})
