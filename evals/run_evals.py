"""Run the agent on every labeled case and report accuracy, steps, tokens, and latency.

Usage:
    python evals/run_evals.py --model claude-haiku-5-5 --prompt basic --trials 3
    python evals/run_evals.py --model claude-sonnet-5-5 --prompt careful --trials 3
    python evals/run_evals.py --model claude-haiku-5-5 --prompt basic --no-search   # ablation
    python evals/run_evals.py --model claude-haiku-5-5 --prompt basic --max-steps 3  # step budget
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import anthropic  # noqa: E402

from agent import DEFAULT_MODEL, PROMPTS, triage  # noqa: E402


def norm_function(name):
    """'inventory.restock()' -> 'restock'"""
    return (name or "").split(".")[-1].replace("()", "").strip().lower()


def norm_file(path):
    """'sample_app/auth.py' -> 'auth.py'"""
    return Path((path or "").strip()).name


def score(case, diagnosis):
    if diagnosis is None:
        return {"file_ok": False, "function_ok": False, "success": False}
    file_ok = norm_file(diagnosis.file) == norm_file(case["expected_file"])
    function_ok = norm_function(diagnosis.function) == norm_function(case["expected_function"])
    return {"file_ok": file_ok, "function_ok": function_ok, "success": file_ok and function_ok}


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def run_trial(case, args, client, tool_names):
    try:
        diagnosis = triage(
            case["bug_report"], args.repo, model=args.model, prompt=args.prompt,
            max_steps=args.max_steps, client=client, tool_names=tool_names,
        )
        error = None
    except anthropic.APIError as err:
        diagnosis, error = None, str(err)
    return {
        "id": case["id"],
        "bug_class": case["bug_class"],
        **score(case, diagnosis),
        "steps": diagnosis.steps if diagnosis else None,
        "input_tokens": diagnosis.input_tokens if diagnosis else None,
        "output_tokens": diagnosis.output_tokens if diagnosis else None,
        "seconds": diagnosis.seconds if diagnosis else None,
        "predicted_file": diagnosis.file if diagnosis else None,
        "predicted_function": diagnosis.function if diagnosis else None,
        "root_cause": diagnosis.root_cause if diagnosis else None,
        "error": error,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--prompt", choices=PROMPTS, default="careful")
    parser.add_argument("--cases", default=str(ROOT / "evals" / "cases.json"))
    parser.add_argument("--repo", default=str(ROOT / "sample_app"))
    parser.add_argument("--trials", type=int, default=1, help="runs per case (outputs vary between runs)")
    parser.add_argument("--max-steps", type=int, default=10)
    parser.add_argument("--no-search", action="store_true", help="ablation: remove the search_code tool")
    args = parser.parse_args()

    cases = json.loads(Path(args.cases).read_text())
    tool_names = {"list_files", "read_file"} if args.no_search else None
    tools_label = "no-search" if args.no_search else "all-tools"
    client = anthropic.Anthropic()
    rows = []

    for case in cases:
        case_rows = [run_trial(case, args, client, tool_names) for _ in range(args.trials)]
        rows.extend(case_rows)
        wins = sum(r["success"] for r in case_rows)
        status = "PASS" if wins == args.trials else ("FAIL" if wins == 0 else "MIXED")
        print(f"{status:<5} {wins}/{args.trials}  {case['id']:<22} {case['bug_class']}")

    n = len(rows)
    summary = {
        "model": args.model,
        "prompt": args.prompt,
        "tools": tools_label,
        "max_steps": args.max_steps,
        "trials": args.trials,
        "cases": len(cases),
        "success_rate": sum(r["success"] for r in rows) / n,
        "file_accuracy": sum(r["file_ok"] for r in rows) / n,
        "avg_steps": mean(r["steps"] for r in rows),
        "avg_input_tokens": mean(r["input_tokens"] for r in rows),
        "avg_output_tokens": mean(r["output_tokens"] for r in rows),
        "avg_seconds": mean(r["seconds"] for r in rows),
    }
    print(f"\n{args.model} / {args.prompt} / {tools_label} / max {args.max_steps} steps")
    print(f"  correct:       {sum(r['success'] for r in rows)}/{n} ({summary['success_rate']:.0%})")
    print(f"  file accuracy: {summary['file_accuracy']:.0%}")
    if summary["avg_steps"] is not None:
        print(f"  avg steps:     {summary['avg_steps']:.2f}")
        print(f"  avg tokens:    {summary['avg_input_tokens']:.0f} in / {summary['avg_output_tokens']:.0f} out")
        print(f"  avg seconds:   {summary['avg_seconds']:.1f}")

    out_dir = ROOT / "evals" / "results"
    out_dir.mkdir(exist_ok=True)
    name = f"{args.model}_{args.prompt}_{tools_label}_max{args.max_steps}_t{args.trials}.json"
    (out_dir / name).write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    print(f"Saved evals/results/{name}")


if __name__ == "__main__":
    main()