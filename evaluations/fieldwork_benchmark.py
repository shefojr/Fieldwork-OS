"""Opt-in live pipeline evaluation. Uses real web searches. Logs counts only."""
import argparse,json,statistics,time
from datetime import datetime
from pathlib import Path


QUESTIONS=[
"How does AI affect employment, productivity, wages, job creation, and workforce skills across industries?",
"How do wind and solar compare in terms of cost, environmental impact, and reliability?",
"Compare local and cloud AI in terms of privacy, latency, and cost.",
"How does remote work affect productivity and employee retention?",
"Compare RAG and fine-tuning in terms of cost, accuracy, and latency.",
"Compare electric and gasoline vehicles in terms of lifetime costs and emissions.",
"How does irrigation affect crop yields and water consumption?",
"How does automation affect warehouse safety and productivity?",
"Compare online and classroom education in terms of engagement and completion rates.",
"How does battery storage affect grid reliability and energy costs?"
]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true",help="Allow web search and local model calls")
    parser.add_argument("--count",type=int,choices=range(1,11),default=1)
    args=parser.parse_args()
    if not args.live:
        print("Offline by default. Add --live --count 1 for one real research run.")
        return
    from app.workflows.research_pipeline import ResearchPipeline
    path=Path("outputs")/datetime.now().strftime("evaluation-%Y%m%d-%H%M%S-%f.jsonl")
    path.parent.mkdir(exist_ok=True)
    elapsed=[]
    with path.open("x",encoding="utf-8") as f:
        for i,q in enumerate(QUESTIONS[:args.count],1):
            row=dict(case=i)
            start=time.perf_counter()
            try:
                r=ResearchPipeline().run(q)
                row.update(sources=len(r.research.sources),claims=len(r.analysis.claims),
                           supported=r.verification.supported_count,partial=r.verification.partially_supported_count,
                           unsupported=r.verification.unsupported_count,decisions=len(r.verification.decisions),
                           conflicts=len(r.conflict_detection.conflicts),warnings=len(r.warnings),
                           follow_up=any("Follow-up research" in x for x in r.warnings),timings=r.metrics.model_dump())
                elapsed.append(r.metrics.total_seconds)
            except Exception as e:
                row["error"]=type(e).__name__
            row["seconds"]=round(time.perf_counter()-start,2)
            print(row,flush=True)
            f.write(json.dumps(row)+"\n")
            f.flush()
    if elapsed:
        print("Median successful pipeline seconds",round(statistics.median(elapsed),2))
    print("Saved",path)
if __name__=="__main__":
    main()
