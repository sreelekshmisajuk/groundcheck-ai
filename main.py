"""Command-line entry point for Grounded or Not."""

import argparse
import json
from pathlib import Path

from checker import check_answer


def report(result: dict) -> str:
    lines = [f"Overall: {result['overall_verdict']}",
             f"Claim support: {result['summary']['support_percentage']:.2f}%"]
    for claim in result["claims"]:
        lines.extend([f"\n{claim['id']}. [{claim['verdict']}] {claim['claim']}",
                      f"   Evidence: {claim['evidence'] or '(none)'}",
                      f"   Reason: {claim['reason']}"])
    if "required_fact_checks" in result:
        lines.append("\nRequired facts (separate from claim support):")
        for check in result["required_fact_checks"]:
            status = "COVERED" if check["covered"] else "NOT COVERED"
            lines.append(f"   [{status}] {check['fact']} (answer: {check['answer_verdict']})")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Check answer claims against a reference offline.")
    parser.add_argument("--reference", type=Path, help="UTF-8 reference text file")
    parser.add_argument("--answer", type=Path, help="UTF-8 answer text file")
    parser.add_argument("--demo", action="store_true", help="Run all original examples")
    parser.add_argument("--required-facts", type=Path, help="UTF-8 file, one required statement per line")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON")
    args = parser.parse_args()
    if args.demo and (args.reference or args.answer or args.required_facts):
        parser.error("--demo cannot be combined with file inputs")
    if not args.demo and not (args.reference and args.answer):
        parser.error("provide both --reference and --answer, or --demo")
    try:
        if args.demo:
            cases = json.loads((Path(__file__).parent / "examples" / "cases.json").read_text(encoding="utf-8"))
            cases += json.loads((Path(__file__).parent / "examples" / "stretch_cases.json").read_text(encoding="utf-8"))
            results = [{"name": case["name"], **check_answer(case["reference"], case["answer"], case.get("required_facts"))}
                       for case in cases]
            print(json.dumps(results, indent=2) if args.json else
                  "\n\n".join(f"{r['name']}\n{report(r)}" for r in results))
        else:
            required = None
            if args.required_facts:
                required = [line.strip() for line in args.required_facts.read_text(encoding="utf-8-sig").splitlines()
                            if line.strip()]
                if not required:
                    raise ValueError("required-facts file must contain at least one statement")
            result = check_answer(args.reference.read_text(encoding="utf-8-sig"),
                                  args.answer.read_text(encoding="utf-8-sig"), required)
            print(json.dumps(result, indent=2) if args.json else report(result))
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
