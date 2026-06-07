"""Customer Support agent using LangGraph create_react_agent."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from agent.instructions import SYSTEM_PROMPT
from agent.tools import TOOLS


def build_graph(model: str = "gpt-4o", temperature: float = 0):
    """Build the LangGraph ReAct agent graph (agent node ↔ tools node loop)."""
    llm = ChatOpenAI(
        model=model,
        temperature=temperature,
        api_key=os.environ["OPENAI_API_KEY"],
    )
    return create_react_agent(
        model=llm,
        tools=TOOLS,
        state_modifier=SYSTEM_PROMPT,
    )


def run_agent(email_text: str, model: str = "gpt-4o") -> dict[str, Any]:
    """
    Run the customer support agent on an incoming email.
    LangGraph manages the ReAct loop (agent node ↔ tools node) automatically.
    Returns dict with 'tool_calls' and 'final_response'.
    """
    graph = build_graph(model=model)
    result = graph.invoke({"messages": [("human", email_text)]})

    # Collect tool call trajectory from AIMessages
    trajectory: list[dict] = []
    for msg in result["messages"]:
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                trajectory.append({"name": tc["name"], "args": tc["args"]})

    return {
        "tool_calls": trajectory,
        "final_response": result["messages"][-1].content,
    }
