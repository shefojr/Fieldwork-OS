from pathlib import Path
from datetime import datetime

from app.workflows.research_pipeline import ResearchPipeline


# =========================================
# COMPLETE PIPELINE EVALUATION
# =========================================

def main():

    question = "Compare RAG and LLM fine-tuning."

    print("\n" + "=" * 65)
    print("FIELDWORK OS - COMPLETE PIPELINE EVALUATION")
    print("=" * 65)

    print(f"\nQuestion: {question}")

    print("\nInitializing research pipeline...")

    pipeline = ResearchPipeline()

    print("Running all research agents...")
    print("Please wait...\n")

    result = pipeline.run(question)

    # =====================================
    # RESEARCH PLAN
    # =====================================

    print("=" * 65)
    print("RESEARCH PLAN")
    print("=" * 65)

    print(f"\nObjective: {result.plan.objective}")

    for index, task in enumerate(result.plan.tasks, 1):

        print(f"\nTask {index}: {task.goal}")

    # =====================================
    # COLLECTED SOURCES
    # =====================================

    print("\n" + "=" * 65)
    print("COLLECTED SOURCES")
    print("=" * 65)

    for source in result.research.sources:

        print(f"\n[{source.source_id}] {source.title}")
        print(f"URL: {source.url}")

    # =====================================
    # CLAIMS AND VERIFICATION
    # =====================================

    decisions = {
        decision.claim_id: decision
        for decision in result.verification.decisions
    }

    print("\n" + "=" * 65)
    print("CLAIMS AND VERIFICATION")
    print("=" * 65)

    for claim in result.analysis.claims:

        print(f"\nClaim ID: {claim.claim_id}")
        print(f"Theme: {claim.theme}")
        print(f"Statement: {claim.statement}")

        for evidence in claim.evidence:

            print(
                f"Evidence [{evidence.source_id}]: "
                f"{evidence.quote}"
            )

        decision = decisions.get(claim.claim_id)

        if decision:

            print(f"Verdict: {decision.verdict.upper()}")
            print(f"Reasoning: {decision.reasoning}")

        else:

            print("Verdict: UNVERIFIED")

        print("-" * 65)

    # =====================================
    # CONFLICT DETECTION
    # =====================================

    conflicts = result.conflict_detection

    print("\n" + "=" * 65)
    print("CONFLICT DETECTION")
    print("=" * 65)

    print(
        f"Comparisons performed: "
        f"{conflicts.comparisons_performed}"
    )

    print(
        f"Conflicts detected: "
        f"{conflicts.conflict_count}"
    )

    if conflicts.conflicts:

        for conflict in conflicts.conflicts:

            print(
                f"\nConflicting claims: "
                f"{conflict.claim_ids}"
            )

            print(
                f"Explanation: "
                f"{conflict.explanation}"
            )

    else:

        print("\nNo conflicts detected in completed comparisons.")

    # =====================================
    # SYSTEM WARNINGS
    # =====================================

    print("\n" + "=" * 65)
    print("SYSTEM WARNINGS")
    print("=" * 65)

    if result.warnings:

        for warning in result.warnings:
            print(f"- {warning}")

    else:

        print("No warnings detected.")

    # =====================================
    # PIPELINE SUMMARY
    # =====================================

    verification = result.verification

    total_claims = len(result.analysis.claims)

    unverified = (
        total_claims - len(verification.decisions)
    )

    print("\n" + "=" * 65)
    print("FINAL PIPELINE SUMMARY")
    print("=" * 65)

    print(f"Tasks:                 {len(result.plan.tasks)}")
    print(f"Sources:               {len(result.research.sources)}")
    print(f"Claims:                {total_claims}")
    print(f"Supported:             {verification.supported_count}")
    print(f"Partially supported:   {verification.partially_supported_count}")
    print(f"Unsupported:           {verification.unsupported_count}")
    print(f"Unverified:            {unverified}")
    print(f"Conflicts:             {conflicts.conflict_count}")
    print(f"Comparisons:           {conflicts.comparisons_performed}")
    print(f"Distinct warnings:     {len(result.warnings)}")

    # =====================================
    # PERFORMANCE METRICS
    # =====================================

    metrics = result.metrics

    print("\n" + "=" * 65)
    print("EXECUTION PERFORMANCE")
    print("=" * 65)

    print(f"Planner:       {metrics.planner_seconds:.2f}s")
    print(f"Researcher:    {metrics.researcher_seconds:.2f}s")
    print(f"Analysis:      {metrics.analysis_seconds:.2f}s")
    print(f"Verification:  {metrics.verification_seconds:.2f}s")
    print(f"Conflicts:     {metrics.conflict_seconds:.2f}s")

    print("-" * 65)

    print(f"TOTAL TIME:    {metrics.total_seconds:.2f}s")

    # =====================================
    # SAVE COMPLETE RESULTS
    # =====================================

    project_root = Path(__file__).resolve().parent.parent

    output_dir = project_root / "outputs"

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_file = (
        output_dir / f"research_{timestamp}.json"
    )

    output_file.write_text(
        result.model_dump_json(indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("RESEARCH RESULTS SAVED")
    print("=" * 65)

    print(f"File: {output_file}")

    print("\nPIPELINE EXECUTION COMPLETE")


if __name__ == "__main__":
    main()