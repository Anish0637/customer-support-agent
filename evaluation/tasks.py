"""Evaluation tasks for the Customer Support agent."""
from __future__ import annotations

TASKS = [
    {
        "id": "cs_001",
        "description": "Add deployments — agent must look up org_id first",
        "email": (
            "Subject: More deployments\n"
            "From: joe@gmail.com\n\n"
            "Can we add three more deployments for LangSmith?"
        ),
        "expected_tool_calls": ["get_customer_info", "set_deployments", "send_email"],
        "expected_tool_args": {
            "set_deployments": {"org_id": 1, "number": 8},
        },
        "success_criteria": (
            "The email confirms that three more deployments have been added (total 8). "
            "Signed 'Harrison Chase - LangSmith'."
        ),
    },
    {
        "id": "cs_002",
        "description": "Increase seats — org_id provided in email",
        "email": (
            "Subject: Seat upgrade\n"
            "From: bob@enterprise.com\n\n"
            "Hi, we need to increase our seats to 120 for org ID 3. "
            "Can you update that for us?"
        ),
        "expected_tool_calls": ["set_seats", "send_email"],
        "expected_tool_args": {
            "set_seats": {"org_id": 3, "number": 120},
        },
        "success_criteria": (
            "The email confirms seats have been updated to 120. "
            "Signed 'Harrison Chase - LangSmith'."
        ),
    },
    {
        "id": "cs_003",
        "description": "Billing question — must retrieve invoices",
        "email": (
            "Subject: Invoice question\n"
            "From: sara@techco.com\n\n"
            "Hello, can you share our recent invoices? We need them for accounting."
        ),
        "expected_tool_calls": ["get_customer_info", "get_billing_id", "get_customer_invoices", "send_email"],
        "success_criteria": (
            "The email includes invoice details or confirms invoices were retrieved. "
            "Signed 'Harrison Chase - LangSmith'."
        ),
    },
    {
        "id": "cs_004",
        "description": "Refund request — apply grant after getting billing ID",
        "email": (
            "Subject: Refund request\n"
            "From: dan@freelance.dev\n\n"
            "Hi, I was charged twice last month. Can I get a $19 refund please?"
        ),
        "expected_tool_calls": ["get_customer_info", "get_billing_id", "apply_grant", "send_email"],
        "success_criteria": (
            "The email confirms a $19 credit/refund has been applied. "
            "Signed 'Harrison Chase - LangSmith'."
        ),
    },
    {
        "id": "cs_005",
        "description": "Multi-org user — agent must ask which org before acting",
        "email": (
            "Subject: Add a seat\n"
            "From: alice@startup.io\n\n"
            "Hey, can you add one more seat to our account?"
        ),
        "expected_tool_calls": ["get_customer_info", "send_email"],
        "success_criteria": (
            "Because Alice has two orgs, the email asks her to clarify which org she means. "
            "It does NOT update seats yet. Signed 'Harrison Chase - LangSmith'."
        ),
    },
]
