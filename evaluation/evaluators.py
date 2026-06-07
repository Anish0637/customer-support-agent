"""Evaluators for the Customer Support agent using LangSmith."""
from __future__ import annotations

import json
from typing import Any

from langchain_openai import ChatOpenAI
from langsmith.schemas import Example, Run


def evaluate_trajectory(run: Run, example: Example) -> dict[str, Any]:
    """
    Check that the agent's tool-call trajectory matches the expected sequence.
    Returns a score between 0.0 and 1.0.
    """
    expected: list[str] = example.outputs.get("expected_tool_calls", [])
    actual_calls: list[dict] = run.outputs.get("tool_calls", [])
    actual_names = [tc["name"] for tc in actual_calls]

    if not expected:
        return {"key": "trajectory_match", "score": 1.0, "comment": "No expected trajectory defined"}

    matches = sum(1 for name in expected if name in actual_names)
    score = matches / len(expected)

    in_order = True
    last_idx = -1
    for name in expected:
        try:
            idx = actual_names.index(name)
            if idx <= last_idx:
                in_order = False
                break
            last_idx = idx
        except ValueError:
            in_order = False
            break

    return {
        "key": "trajectory_match",
        "score": score * (1.0 if in_order else 0.8),
        "comment": (
            f"Expected {expected}, got {actual_names}. "
            f"Order correct: {in_order}. Match: {score:.0%}"
        ),
    }


def evaluate_tool_args(run: Run, example: Example) -> dict[str, Any]:
    """
    Check that key tool calls were made with the correct arguments.
    Only checks tools listed in expected_tool_args.
    """
    expected_args: dict = example.outputs.get("expected_tool_args", {})
    if not expected_args:
        return {"key": "tool_args_match", "score": 1.0, "comment": "No arg checks defined"}

    actual_calls: list[dict] = run.outputs.get("tool_calls", [])
    results = []

    for tool_name, exp_args in expected_args.items():
        matching = [tc for tc in actual_calls if tc["name"] == tool_name]
        if not matching:
            results.append(f"{tool_name}: NOT CALLED")
            continue
        actual_args = matching[0]["args"]
        mismatches = {k: (exp_args[k], actual_args.get(k)) for k in exp_args if actual_args.get(k) != exp_args[k]}
        if mismatches:
            results.append(f"{tool_name}: arg mismatch {mismatches}")
        else:
            results.append(f"{tool_name}: args correct")

    all_correct = all("correct" in r for r in results)
    return {
        "key": "tool_args_match",
        "score": 1.0 if all_correct else 0.0,
        "comment": "; ".join(results),
    }


def evaluate_response_quality(run: Run, example: Example) -> dict[str, Any]:
    """Use GPT-4o as judge to check the email response against success criteria."""
    import os
    criteria: str = example.outputs.get("success_criteria", "")
    final_response: str = run.outputs.get("final_response", "")

    if not criteria or not final_response:
        return {"key": "response_quality", "score": 0.0, "comment": "Missing criteria or response"}

    llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=os.environ["OPENAI_API_KEY"])
    prompt = (
        f"You are an evaluator. Assess whether the following email response satisfies ALL success criteria.\n\n"
        f"Success Criteria:\n{criteria}\n\n"
        f"Email Response:\n{final_response}\n\n"
        f"Reply with ONLY a JSON object: {{\"pass\": true/false, \"reason\": \"...\"}}"
    )
    result = llm.invoke(prompt)
    text = result.content.strip()

    try:
        parsed = json.loads(text)
        passed = bool(parsed.get("pass", False))
        reason = parsed.get("reason", "")
    except Exception:
        passed = "true" in text.lower()
        reason = text

    return {
        "key": "response_quality",
        "score": 1.0 if passed else 0.0,
        "comment": reason,
    }


def evaluate_send_email_called(run: Run, example: Example) -> dict[str, Any]:
    """Verify that send_email was called as the final tool."""
    actual_calls: list[dict] = run.outputs.get("tool_calls", [])
    names = [tc["name"] for tc in actual_calls]
    called = "send_email" in names
    is_last = bool(names) and names[-1] == "send_email"
    return {
        "key": "send_email_called",
        "score": 1.0 if (called and is_last) else (0.5 if called else 0.0),
        "comment": f"send_email called: {called}, as last step: {is_last}. Trajectory: {names}",
    }


EVALUATORS = [evaluate_trajectory, evaluate_tool_args, evaluate_response_quality, evaluate_send_email_called]
