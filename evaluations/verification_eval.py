import time

from app.agents.verification import VerificationAgent

from app.schemas.analysis import (
    AnalysisResult,
    ResearchClaim,
    EvidenceReference
)

from app.schemas.research import (
    ResearchResult,
    Source
)


# =========================================
# CONTROLLED EVALUATION DATASET
# =========================================

TEST_CASES = [

    # SUPPORTED CLAIMS

    {
        "id": "T1",
        "claim": (
            "The search system retrieves documents "
            "before generating an answer."
        ),
        "evidence": (
            "Before producing a response, the system "
            "retrieves relevant documents."
        ),
        "expected": "supported"
    },

    {
        "id": "T2",
        "claim": (
            "Model A achieved higher accuracy than Model B "
            "in this experiment."
        ),
        "evidence": (
            "In this experiment, Model A achieved 92% "
            "accuracy and Model B achieved 85% accuracy."
        ),
        "expected": "supported"
    },

    {
        "id": "T3",
        "claim": (
            "The new caching system can reduce response "
            "latency under heavy workloads."
        ),
        "evidence": (
            "Under heavy workloads, the new caching system "
            "may reduce response latency."
        ),
        "expected": "supported"
    },

    # PARTIALLY SUPPORTED CLAIMS

    {
        "id": "T4",
        "claim": (
            "The optimization improved processing speed "
            "by 40 percent."
        ),
        "evidence": (
            "The optimization improved processing speed."
        ),
        "expected": "partially_supported"
    },

    {
        "id": "T5",
        "claim": (
            "The new model always performs better "
            "than the previous model."
        ),
        "evidence": (
            "The new model performed better than the "
            "previous model in three experiments."
        ),
        "expected": "partially_supported"
    },

    {
        "id": "T6",
        "claim": (
            "The application reduced memory usage and "
            "improved network performance."
        ),
        "evidence": (
            "Testing demonstrated that the application "
            "reduced memory usage."
        ),
        "expected": "partially_supported"
    },

    # UNSUPPORTED CLAIMS

    {
        "id": "T7",
        "claim": (
            "Server A has a lower monthly cost "
            "than Server B."
        ),
        "evidence": (
            "Server A costs $900 per month. "
            "Server B costs $300 per month."
        ),
        "expected": "unsupported"
    },

    {
        "id": "T8",
        "claim": (
            "The system supports offline operation."
        ),
        "evidence": (
            "The system requires an active internet "
            "connection at all times."
        ),
        "expected": "unsupported"
    },

    {
        "id": "T9",
        "claim": (
            "Database A requires 3 hours to install."
        ),
        "evidence": (
            "Installation time | 3 hours | 6 hours | 9 hours"
        ),
        "expected": "unsupported"
    }
]


# =========================================
# RUN EVALUATION
# =========================================

def main():

    verifier = VerificationAgent()

    correct = 0
    failed = 0

    start_time = time.perf_counter()

    print("\n" + "=" * 60)
    print("FIELDWORK OS - VERIFICATION EVALUATION")
    print("=" * 60)

    for index, case in enumerate(TEST_CASES, 1):

        print(f"\nRunning test {case['id']}...")

        source = Source(
            source_id="S1",
            title="Controlled Evaluation Source",
            url="https://example.com/evaluation",
            content=case["evidence"]
        )

        research = ResearchResult(
            sources=[source]
        )

        claim = ResearchClaim(
            claim_id=f"C{index}",
            statement=case["claim"],
            theme="Evaluation",
            evidence=[
                EvidenceReference(
                    source_id="S1",
                    quote=case["evidence"]
                )
            ]
        )

        analysis = AnalysisResult(
            claims=[claim]
        )

        result = verifier.verify(
            analysis,
            research
        )

        if not result.decisions:

            failed += 1

            print("STATUS: ERROR")

            for warning in result.warnings:
                print(warning)

            continue

        decision = result.decisions[0]

        predicted = decision.verdict
        expected = case["expected"]

        print(f"Expected:  {expected}")
        print(f"Predicted: {predicted}")

        if predicted == expected:

            correct += 1
            print("STATUS: PASS")

        else:

            print("STATUS: FAIL")
            print(f"Claim: {case['claim']}")
            print(f"Evidence: {case['evidence']}")
            print(f"Reasoning: {decision.reasoning}")

        print("-" * 60)

    total = len(TEST_CASES)

    accuracy = (correct / total) * 100

    elapsed = time.perf_counter() - start_time

    print("\n" + "=" * 60)
    print("FINAL EVALUATION RESULTS")
    print("=" * 60)

    print(f"Total tests:     {total}")
    print(f"Correct:         {correct}")
    print(f"Incorrect:       {total - correct - failed}")
    print(f"Errors:          {failed}")
    print(f"Accuracy:        {accuracy:.2f}%")
    print(f"Execution time:  {elapsed:.2f} seconds")

    print("=" * 60)


if __name__ == "__main__":
    main()