"""
End-to-end tests for the Customer Support agent.

Runs all 5 tasks, traces them to LangSmith, and evaluates with 4 metrics.

Usage:
    export OPENAI_API_KEY=sk-...
    export LANGCHAIN_API_KEY=ls__...
    export LANGCHAIN_TRACING_V2=true
    export LANGCHAIN_PROJECT=customer-support-agent
    pytest tests/test_agent.py -v
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.agent import run_agent
from agent.tools import clear_state, get_sent_emails, _ORGS
from evaluation.tasks import TASKS
from evaluation.evaluators import EVALUATORS


# ---------------------------------------------------------------------------
# LangSmith dataset upload
# ---------------------------------------------------------------------------

def _upload_dataset_if_needed() -> str | None:
    api_key = os.environ.get("LANGCHAIN_API_KEY")
    if not api_key:
        return None
    try:
        from langsmith import Client
        client = Client()
        dataset_name = "customer-support-agent-tasks"
        existing = list(client.list_datasets(dataset_name=dataset_name))
        if existing:
            return dataset_name
        dataset = client.create_dataset(dataset_name, description="Customer support eval tasks")
        client.create_examples(
            inputs=[{"email": t["email"]} for t in TASKS],
            outputs=[{
                "expected_tool_calls": t["expected_tool_calls"],
                "expected_tool_args":  t.get("expected_tool_args", {}),
                "success_criteria":    t["success_criteria"],
            } for t in TASKS],
            dataset_id=dataset.id,
        )
        return dataset_name
    except Exception as e:
        print(f"[LangSmith] Dataset upload skipped: {e}")
        return None


# ---------------------------------------------------------------------------
# Pytest fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_state():
    clear_state()
    yield
    clear_state()


# ---------------------------------------------------------------------------
# Parametrized end-to-end tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("task", TASKS, ids=[t["id"] for t in TASKS])
def test_customer_support_task(task: dict):
    """Run a single customer support task and assert all metrics pass."""
    if not os.environ.get("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set")

    result = run_agent(task["email"])

    actual_names = [tc["name"] for tc in result["tool_calls"]]
    expected = task["expected_tool_calls"]

    # --- Metric 1: Trajectory ---
    for tool_name in expected:
        assert tool_name in actual_names, (
            f"[{task['id']}] Expected tool '{tool_name}' not called. Got: {actual_names}"
        )

    # --- Metric 2: send_email is last (unless task is clarification-only) ---
    assert actual_names, f"[{task['id']}] No tools called"
    clarification_only = task.get("expected_tool_calls") == ["get_customer_info"]
    if not clarification_only:
        assert actual_names[-1] == "send_email", (
            f"[{task['id']}] send_email not last. Got: {actual_names}"
        )

    # --- Metric 3: Tool args correctness ---
    expected_args: dict = task.get("expected_tool_args", {})
    for tool_name, exp_args in expected_args.items():
        calls_for_tool = [tc for tc in result["tool_calls"] if tc["name"] == tool_name]
        assert calls_for_tool, f"[{task['id']}] Tool '{tool_name}' not called"
        actual_args = calls_for_tool[0]["args"]
        for k, v in exp_args.items():
            assert actual_args.get(k) == v, (
                f"[{task['id']}] {tool_name} arg '{k}': expected {v}, got {actual_args.get(k)}"
            )

    # --- Metric 4: Email sent (skip for clarification-only tasks) ---
    sent = get_sent_emails()
    if not clarification_only:
        assert len(sent) >= 1, f"[{task['id']}] No email sent"
        body = sent[-1].get("body", "")
        assert body, f"[{task['id']}] Email body empty"
        assert "Harrison Chase" in body, (
            f"[{task['id']}] Email not signed 'Harrison Chase'. Body: {body[:200]}"
        )

    print(f"\n[{task['id']}] PASS")
    print(f"  Trajectory: {actual_names}")
    if sent:
        print(f"  Email to:   {sent[-1].get('to')}")
        print(f"  Response:   {sent[-1].get('body', '')[:120]}...")


# ---------------------------------------------------------------------------
# LangSmith experiment run
# ---------------------------------------------------------------------------

def run_langsmith_experiment(model: str = "gpt-4o") -> None:
    """
    Run all tasks through LangSmith evaluate() for full experiment tracking.
    Call directly:
      python -c "from tests.test_agent import run_langsmith_experiment; run_langsmith_experiment()"
    """
    from langsmith import Client
    from langsmith.evaluation import evaluate

    dataset_name = _upload_dataset_if_needed()
    if not dataset_name:
        print("LangSmith not configured. Set LANGCHAIN_API_KEY.")
        return

    def target(inputs: dict) -> dict:
        clear_state()
        return run_agent(inputs["email"], model=model)

    results = evaluate(
        target,
        data=dataset_name,
        evaluators=EVALUATORS,
        experiment_prefix=f"customer-support-{model}",
        num_repetitions=3,
    )
    print(f"Experiment complete. Results: {results.experiment_name}")
