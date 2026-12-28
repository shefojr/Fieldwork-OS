import time

from app.agents.conflict_detector import ConflictDetector

from app.schemas.analysis import (
    AnalysisResult,
    ResearchClaim,
    EvidenceReference
)

from app.schemas.verification import (
    ClaimVerification,
    VerificationResult
)


# =========================================
# CONTROLLED CONFLICT TEST CASES
# =========================================

TEST_CASES = [

    {
        "id": "T1",
        "name": "Numerical contradiction",
        "claim_a": (
            "Model A achieved exactly 95% accuracy "
            "in experiment E1 on dataset D1."
        ),
        "claim_b": (
            "Model A achieved exactly 72% accuracy "
            "in experiment E1 on dataset D1 "
            "using the same evaluation metric."
        ),
        "expected": True
    },

    {
        "id": "T2",
        "name": "Opposite conclusions",
        "claim_a": (
            "In experiment E2, enabling caching "
            "reduced average response latency."
        ),
        "claim_b": (
            "In experiment E2, enabling caching "
            "increased average response latency "
            "under the same conditions."
        ),
        "expected": True
    },

    {
        "id": "T3",
        "name": "Agreement",
        "claim_a": (
            "RAG retrieves external documents "
            "before generating responses."
        ),
        "claim_b": (
            "RAG uses retrieved external documents "
            "to generate responses."
        ),
        "expected": False
    },

    {
        "id": "T4",
        "name": "Different experimental contexts",
        "claim_a": (
            "Model B achieved 90% accuracy "
            "on dataset Alpha."
        ),
        "claim_b": (
            "Model B achieved 75% accuracy "
            "on dataset Beta."
        ),
        "expected": False
    },

    {
        "id": "T5",
        "name": "Unrelated findings",
        "claim_a": (
            "The database requires 500 GB "
            "of storage capacity."
        ),
        "claim_b": (
            "The application supports "
            "multiple languages."
        ),
        "expected": False
    }
]


# =========================================
# CREATE SYNTHETIC CLAIM
# =========================================

def create_claim(
    claim_id: str,
    source_id: str,
    statement: str,
    theme: str
) -> ResearchClaim:

    return ResearchClaim(
        claim_id=claim_id,
        statement=statement,
        theme=theme,
        evidence=[
            EvidenceReference(
                source_id=source_id,
                quote=statement
            )
        ]
    )


# =========================================
# RUN CONFLICT EVALUATION
# =========================================

def main():

    detector = ConflictDetector()

    correct = 0
    errors = 0
    skipped = 0

    start_time = time.perf_counter()

    print("\n" + "=" * 65)
    print("FIELDWORK OS - CONFLICT DETECTION EVALUATION")
    print("=" * 65)

    for case in TEST_CASES:

        print(f"\nRunning test {case['id']}")
        print(f"Scenario: {case['name']}")

        claim_a = create_claim(
            "C1",
            "S1",
            case["claim_a"],
            "Storage" if case["id"] == "T5" else "Evaluation"
        )

        claim_b = create_claim(
            "C2",
            "S2",
            case["claim_b"],
            "Language" if case["id"] == "T5" else "Evaluation"
        )

        analysis = AnalysisResult(
            claims=[claim_a, claim_b]
        )

        # Simulate previously verified claims.

        verification = VerificationResult(
            decisions=[
                ClaimVerification(
                    claim_id="C1",
                    verdict="supported",
                    reasoning="Controlled evaluation claim."
                ),
                ClaimVerification(
                    claim_id="C2",
                    verdict="supported",
                    reasoning="Controlled evaluation claim."
                )
            ]
        )

        result = detector.detect(
            analysis,
            verification
        )

        expected = case["expected"]

        predicted = result.conflict_count > 0

        print(f"Expected conflict: {expected}")
        print(f"Detected conflict: {predicted}")

        print(
            f"AI comparisons: "
            f"{result.comparisons_performed}"
        )

        for conflict in result.conflicts:

            print(
                f"Explanation: {conflict.explanation}"
            )

        for warning in result.warnings:

            print(f"Warning: {warning}")

        comparison_failed = any(
            "Comparison failed" in warning
            for warning in result.warnings
        )

        if comparison_failed:

            errors += 1
            print("STATUS: ERROR")

        elif result.comparisons_performed == 0:

            skipped += 1

            if case["id"] == "T5" and not predicted:

                correct += 1
                print("STATUS: PASS - FILTERED")

            else:

                print("STATUS: FAIL - NOT COMPARED")

        elif predicted == expected:

            correct += 1
            print("STATUS: PASS")

        else:

            print("STATUS: FAIL")
            print(f"Claim A: {case['claim_a']}")
            print(f"Claim B: {case['claim_b']}")

        print("-" * 65)

    total = len(TEST_CASES)

    accuracy = (correct / total) * 100

    elapsed = time.perf_counter() - start_time

    print("\n" + "=" * 65)
    print("FINAL CONFLICT EVALUATION RESULTS")
    print("=" * 65)

    print(f"Total tests:      {total}")
    print(f"Correct:          {correct}")
    print(f"Incorrect:        {total - correct - errors}")
    print(f"Errors:           {errors}")
    print(f"Filtered pairs:   {skipped}")
    print(f"Accuracy:         {accuracy:.2f}%")
    print(f"Execution time:   {elapsed:.2f} seconds")

    print("=" * 65)


if __name__ == "__main__":
    main()