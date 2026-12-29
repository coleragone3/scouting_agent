#!/usr/bin/env python3
"""Evaluation script for the baseball scouting agent."""

import json
import re
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import initialize_database
from src.agent import run_agent


def load_questions() -> list[dict]:
    """Load test questions from JSON file."""
    questions_path = Path(__file__).parent / "questions.json"
    with open(questions_path) as f:
        return json.load(f)


def score_response(response: str, question: dict) -> tuple[bool, str]:
    """Score a response against expected patterns.

    Returns (passed, reason).
    """
    if not response:
        return False, "No response received"

    response_lower = response.lower()
    patterns = question.get("expected_patterns", [])

    # For unanswerable questions, we're looking for limitation acknowledgment
    if question.get("expected_type") == "limitation":
        for pattern in patterns:
            if re.search(pattern, response_lower):
                return True, f"Correctly acknowledged limitation (matched: '{pattern}')"
        return False, "Did not acknowledge data limitation"

    # For other questions, check if patterns are present
    matched_patterns = []
    for pattern in patterns:
        if re.search(pattern, response, re.IGNORECASE):
            matched_patterns.append(pattern)

    # Require at least half of patterns to match
    min_matches = max(1, len(patterns) // 2)
    if len(matched_patterns) >= min_matches:
        return True, f"Matched {len(matched_patterns)}/{len(patterns)} patterns"
    else:
        return False, f"Only matched {len(matched_patterns)}/{len(patterns)} patterns: {matched_patterns}"


def run_evaluation(verbose: bool = False, questions_to_run: list[int] = None):
    """Run the full evaluation suite.

    Args:
        verbose: If True, print full responses
        questions_to_run: If provided, only run these question IDs
    """
    # Initialize database
    print("Initializing database...")
    conn = initialize_database()
    conn.close()
    print()

    questions = load_questions()

    if questions_to_run:
        questions = [q for q in questions if q["id"] in questions_to_run]

    results = []
    passed_count = 0

    print("=" * 70)
    print("EVALUATION RESULTS")
    print("=" * 70)

    for q in questions:
        print(f"\nQ{q['id']} [{q['category']}]: {q['question']}")
        print("-" * 50)

        try:
            response = run_agent(q["question"], verbose=False)
        except Exception as e:
            response = f"ERROR: {e}"

        if verbose:
            print(f"Response: {response}")
            print()

        passed, reason = score_response(response, q)

        results.append({
            "id": q["id"],
            "category": q["category"],
            "question": q["question"],
            "response": response,
            "passed": passed,
            "reason": reason
        })

        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {reason}")

        if passed:
            passed_count += 1

    # Print summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    total = len(questions)
    score = (passed_count / total) * 100 if total > 0 else 0

    print(f"Passed: {passed_count}/{total} ({score:.1f}%)")
    print()

    # Breakdown by category
    categories = {}
    for r in results:
        cat = r["category"]
        if cat not in categories:
            categories[cat] = {"passed": 0, "total": 0}
        categories[cat]["total"] += 1
        if r["passed"]:
            categories[cat]["passed"] += 1

    print("By category:")
    for cat, stats in sorted(categories.items()):
        cat_score = (stats["passed"] / stats["total"]) * 100
        print(f"  {cat}: {stats['passed']}/{stats['total']} ({cat_score:.0f}%)")

    # List failures
    failures = [r for r in results if not r["passed"]]
    if failures:
        print("\nFailed questions:")
        for f in failures:
            print(f"  Q{f['id']}: {f['question'][:50]}...")

    return results, score


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Evaluate the baseball scouting agent")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show full responses")
    parser.add_argument("--questions", "-q", type=int, nargs="+", help="Specific question IDs to run")
    parser.add_argument("--output", "-o", type=str, help="Save results to JSON file")

    args = parser.parse_args()

    results, score = run_evaluation(
        verbose=args.verbose,
        questions_to_run=args.questions
    )

    if args.output:
        output_path = Path(args.output)
        with open(output_path, "w") as f:
            json.dump({
                "score": score,
                "results": results
            }, f, indent=2)
        print(f"\nResults saved to {output_path}")

    # Exit with non-zero code if score is below 80%
    if score < 80:
        sys.exit(1)


if __name__ == "__main__":
    main()
