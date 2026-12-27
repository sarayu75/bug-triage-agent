"""A bug-triage agent built on the Claude API with tool use.

Given a bug report, the agent explores a repository with tools and submits a
structured diagnosis (file, function, root cause, suggested fix).
"""
import argparse
import time
from dataclasses import dataclass, field
from pathlib import Path

import anthropic

from tools import TOOL_SCHEMAS, run_tool

DEFAULT_MODEL = "claude-sonnet-5-5"

PROMPTS = {
    "basic": (
        "You are a debugging assistant. Given a bug report, find the root cause in the "
        "repository using the tools, then call submit_diagnosis."
    ),
    "careful": (
        "You are a careful debugging assistant. Given a bug report, find the root cause in "
        "the repository.\n"
        "- Start by searching or listing files; do not guess a file you have not read.\n"
        "- Read the actual function, then check that its behavior explains the reported symptom.\n"
        "- If the first candidate does not explain the symptom, keep investigating.\n"
        "- When confident, call submit_diagnosis exactly once."
    ),
}


@dataclass
class Diagnosis:
    file: str
    function: str
    root_cause: str
    suggested_fix: str
    steps: int
    tool_calls: list = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0


def triage(bug_report, repo_root, model=DEFAULT_MODEL, prompt="careful", max_steps=10,
           client=None, tool_names=None):
    """Run the agent loop. Returns a Diagnosis, or None if it never submitted one.

    tool_names limits which investigation tools the model may use (for ablations);
    submit_diagnosis is always available.
    """
    client = client or anthropic.Anthropic()
    tools = [
        t for t in TOOL_SCHEMAS
        if tool_names is None or t["name"] in tool_names or t["name"] == "submit_diagnosis"
    ]
    start = time.perf_counter()
    tokens_in = tokens_out = 0
    messages = [{"role": "user", "content": f"Bug report:\n{bug_report}"}]
    tool_calls = []

    for step in range(1, max_steps + 1):
        response = client.messages.create(
            model=model,
            max_tokens=1500,
            system=PROMPTS[prompt],
            tools=tools,
            messages=messages,
        )
        usage = getattr(response, "usage", None)
        if usage is not None:
            tokens_in += usage.input_tokens
            tokens_out += usage.output_tokens
        messages.append({"role": "assistant", "content": response.content})

        tool_uses = [block for block in response.content if block.type == "tool_use"]
        if not tool_uses:
            # The model replied in text without submitting. Nudge it once per step.
            messages.append({"role": "user", "content": "Please call submit_diagnosis with your final answer."})
            continue

        results = []
        for block in tool_uses:
            if block.name == "submit_diagnosis":
                args = block.input
                return Diagnosis(
                    file=args.get("file", ""),
                    function=args.get("function", ""),
                    root_cause=args.get("root_cause", ""),
                    suggested_fix=args.get("suggested_fix", ""),
                    steps=step,
                    tool_calls=tool_calls,
                    input_tokens=tokens_in,
                    output_tokens=tokens_out,
                    seconds=time.perf_counter() - start,
                )
            tool_calls.append(block.name)
            text, is_error = run_tool(repo_root, block.name, block.input)
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": text,
                "is_error": is_error,
            })
        # Every tool_use block needs a matching tool_result in the next user message.
        messages.append({"role": "user", "content": results})

    return None


def main():
    parser = argparse.ArgumentParser(description="Diagnose a bug report against a repository.")
    parser.add_argument("report", help="Bug report text")
    parser.add_argument("--repo", default=str(Path(__file__).parent / "sample_app"))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--prompt", choices=PROMPTS, default="careful")
    args = parser.parse_args()

    diagnosis = triage(args.report, args.repo, model=args.model, prompt=args.prompt)
    if diagnosis is None:
        print("The agent did not reach a diagnosis.")
        return
    print(f"File:      {diagnosis.file}")
    print(f"Function:  {diagnosis.function}")
    print(f"Cause:     {diagnosis.root_cause}")
    print(f"Fix:       {diagnosis.suggested_fix}")
    print(f"Steps:     {diagnosis.steps} (tools used: {', '.join(diagnosis.tool_calls) or 'none'})")


if __name__ == "__main__":
    main()