import time

from app.agents.planner import PlannerAgent
from app.agents.researcher import ResearchAgent
from app.agents.analysis import AnalysisAgent
from app.agents.verification import VerificationAgent


def main():

    start_time = time.perf_counter()

    question = "Compare RAG and LLM fine-tuning."

    print("\n" + "=" * 65)
    print("FIELDWORK OS - FOUR AGENT PIPELINE TEST")
    print("=" * 65)

    print(f"\nResearch Question: {question}")

    # =====================================
    # STEP 1 - PLANNER AGENT
    # =====================================

    print("\n[1/4] Planner Agent is working...")

    stage_start = time.perf_counter()

    planner = PlannerAgent()
    plan = planner.plan(question)

    planner_time = time.perf_counter() - stage_start

    print(f"Tasks generated: {len(plan.tasks)}")
    print(f"Time: {planner_time:.2f} seconds")

    # =====================================
    # STEP 2 - RESEARCHER AGENT
    # =====================================

    print("\n[2/4] Researcher Agent is working...")

    stage_start = time.perf_counter()

    researcher = ResearchAgent()
    research = researcher.research(plan)

    researcher_time = time.perf_counter() - stage_start

    print(f"Sources collected: {len(research.sources)}")
    print(f"Time: {researcher_time:.2f} seconds")

    # =====================================
    # STEP 3 - ANALYSIS AGENT
    # =====================================

    print("\n[3/4] Analysis Agent is working...")

    stage_start = time.perf_counter()

    analyst = AnalysisAgent()
    analysis = analyst.analyze(question, research)

    analysis_time = time.perf_counter() - stage_start

    print(f"Claims extracted: {len(analysis.claims)}")
    print(f"Time: {analysis_time:.2f} seconds")

    # =====================================
    # STEP 4 - VERIFICATION AGENT
    # =====================================

    print("\n[4/4] Verification Agent is working...")

    stage_start = time.perf_counter()

    verifier = VerificationAgent()

    verification = verifier.verify(
        analysis,
        research
    )

    verification_time = (
        time.perf_counter() - stage_start
    )

    print(
        f"Claims reviewed: {len(verification.decisions)}"
    )

    print(f"Time: {verification_time:.2f} seconds")

    # =====================================
    # MAP VERIFICATION RESULTS
    # =====================================

    decision_lookup = {
        decision.claim_id: decision
        for decision in verification.decisions
    }

    # =====================================
    # DISPLAY DETAILED RESULTS
    # =====================================

    print("\n" + "=" * 65)
    print("DETAILED VERIFICATION RESULTS")
    print("=" * 65)

    for claim in analysis.claims:

        print(f"\nClaim ID: {claim.claim_id}")
        print(f"Theme: {claim.theme}")
        print(f"Statement: {claim.statement}")

        print("\nEvidence:")

        for evidence in claim.evidence:

            print(
                f"[{evidence.source_id}] "
                f"{evidence.quote}"
            )

        decision = decision_lookup.get(
            claim.claim_id
        )

        if decision:

            print(
                f"\nVerdict: {decision.verdict.upper()}"
            )

            print(
                f"Reasoning: {decision.reasoning}"
            )

        else:

            print("\nVerdict: UNVERIFIED")

        print("-" * 65)

    # =====================================
    # WARNINGS
    # =====================================

    print("\n" + "=" * 65)
    print("SYSTEM WARNINGS")
    print("=" * 65)

    warnings = (
        analysis.warnings
        + verification.warnings
    )

    if warnings:

        for warning in warnings:
            print(f"- {warning}")

    else:

        print("No warnings detected.")

    # =====================================
    # PERFORMANCE METRICS
    # =====================================

    total_time = time.perf_counter() - start_time

    total_claims = len(analysis.claims)

    supported = verification.supported_count

    partial = verification.partially_supported_count

    unsupported = verification.unsupported_count

    unverified = total_claims - len(
        verification.decisions
    )

    print("\n" + "=" * 65)
    print("PIPELINE SUMMARY")
    print("=" * 65)

    print(f"Research tasks:       {len(plan.tasks)}")
    print(f"Sources collected:    {len(research.sources)}")
    print(f"Claims extracted:     {total_claims}")

    print(f"Supported:            {supported}")
    print(f"Partially supported:  {partial}")
    print(f"Unsupported:          {unsupported}")
    print(f"Unverified:           {unverified}")

    print(f"Total warnings:       {len(warnings)}")

    if total_claims > 0:

        support_rate = (
            supported / total_claims
        ) * 100

        print(
            f"Support rate:         {support_rate:.2f}%"
        )

    print("\n" + "=" * 65)
    print("EXECUTION PERFORMANCE")
    print("=" * 65)

    print(f"Planner:       {planner_time:.2f} seconds")
    print(f"Researcher:    {researcher_time:.2f} seconds")
    print(f"Analysis:      {analysis_time:.2f} seconds")
    print(f"Verification:  {verification_time:.2f} seconds")

    print("-" * 65)

    print(f"Total time:    {total_time:.2f} seconds")

    print("=" * 65)


if __name__ == "__main__":
    main()