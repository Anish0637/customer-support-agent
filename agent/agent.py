"""Customer Support agent using OpenAI tool-calling loop directly."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

from openai import OpenAI

from agent.instructions import SYSTEM_PROMPT
from agent.tools import (
    TOOLS,
    get_customer_info,
    get_org_info,
    set_seats,
    set_deployments,
    apply_grant,
    get_billing_id,
    get_customer_invoices,
    send_email,
)

# Map tool name -> callable
_TOOL_MAP = {
    "get_customer_info": lambda args: get_customer_info.invoke(args),
    "get_org_info": lambda args: get_org_info.invoke(args),
    "set_seats": lambda args: set_seats.invoke(args),
    "set_deployments": lambda args: set_deployments.invoke(args),
    "apply_grant": lambda args: apply_grant.invoke(args),
    "get_billing_id": lambda args: get_billing_id.invoke(args),
    "get_customer_invoices": lambda args: get_customer_invoices.invoke(args),
    "send_email": lambda args: send_email.invoke(args),
}

# Build OpenAI-format tool schemas from LangChain tools
def _openai_tools() -> list[dict]:
    result = []
    for t in TOOLS:
        schema = t.args_schema.model_json_schema() if t.args_schema else {"type": "object", "properties": {}}
        result.append({
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": schema,
            },
        })
    return result


def run_agent(email_text: str, model: str = "gpt-4o") -> dict[str, Any]:
    """
    Run the customer support agent on an incoming email.
    Returns dict with 'tool_calls' and 'final_response'.
    """
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    tools_schema = _openai_tools()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": email_text},
    ]

    trajectory: list[dict] = []
    max_iterations = 10

    for _ in range(max_iterations):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools_schema,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            # No more tool calls — we're done
            return {
                "tool_calls": trajectory,
                "final_response": msg.content or "",
            }

        # Execute each tool call
        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments)
            trajectory.append({"name": name, "args": args})

            fn = _TOOL_MAP.get(name)
            tool_result = fn(args) if fn else {"error": f"Unknown tool: {name}"}

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(tool_result),
            })

    return {"tool_calls": trajectory, "final_response": "Max iterations reached"}
