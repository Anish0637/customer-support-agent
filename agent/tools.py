"""Mock tools for the Customer Support agent."""
from __future__ import annotations

from langchain_core.tools import tool

# ---------------------------------------------------------------------------
# Simulated database (in-memory for testing)
# ---------------------------------------------------------------------------
_CUSTOMERS = {
    "joe@gmail.com":     {"name": "Joe Smith",    "orgs": [{"org_id": 1, "org_name": "Acme Corp",  "plan": "pro",        "seats": 10, "deployments": 5}]},
    "alice@startup.io":  {"name": "Alice Chen",   "orgs": [{"org_id": 2, "org_name": "StartupIO",  "plan": "starter",    "seats": 3,  "deployments": 1},
                                                             {"org_id": 7, "org_name": "SideProject", "plan": "free",      "seats": 1,  "deployments": 0}]},
    "bob@enterprise.com":{"name": "Bob Martinez", "orgs": [{"org_id": 3, "org_name": "Enterprise", "plan": "enterprise", "seats": 100,"deployments": 20}]},
    "sara@techco.com":   {"name": "Sara Lee",     "orgs": [{"org_id": 4, "org_name": "TechCo",     "plan": "pro",        "seats": 15, "deployments": 8}]},
    "dan@freelance.dev": {"name": "Dan Park",     "orgs": [{"org_id": 5, "org_name": "DanFreelance","plan": "starter",   "seats": 2,  "deployments": 2}]},
}

_ORGS = {
    1: {"org_name": "Acme Corp",   "billing_id": "bill_001", "plan": "pro",        "seats": 10, "deployments": 5},
    2: {"org_name": "StartupIO",   "billing_id": "bill_002", "plan": "starter",    "seats": 3,  "deployments": 1},
    3: {"org_name": "Enterprise",  "billing_id": "bill_003", "plan": "enterprise", "seats": 100,"deployments": 20},
    4: {"org_name": "TechCo",      "billing_id": "bill_004", "plan": "pro",        "seats": 15, "deployments": 8},
    5: {"org_name": "DanFreelance","billing_id": "bill_005", "plan": "starter",    "seats": 2,  "deployments": 2},
    7: {"org_name": "SideProject", "billing_id": "bill_007", "plan": "free",       "seats": 1,  "deployments": 0},
}

_SENT_EMAILS: list[dict] = []


@tool
def get_customer_info(email: str) -> dict:
    """
    Retrieve customer info by email address.
    Returns their name and all organizations they belong to with seats/deployments.
    Args:
        email: Customer email address.
    """
    customer = _CUSTOMERS.get(email)
    if not customer:
        return {"error": f"No customer found for email: {email}"}
    return {"email": email, **customer}


@tool
def get_org_info(org_id: int) -> dict:
    """
    Get organization details by org ID.
    Args:
        org_id: The organization's integer ID.
    """
    org = _ORGS.get(org_id)
    if not org:
        return {"error": f"No org found for org_id: {org_id}"}
    return {"org_id": org_id, **org}


@tool
def set_seats(org_id: int, number: int) -> dict:
    """
    Set the number of seats for an organization.
    Args:
        org_id: The organization's integer ID.
        number: The new total number of seats.
    """
    if org_id not in _ORGS:
        return {"error": f"Org {org_id} not found"}
    if number > 500:
        return {"error": "Seat count exceeds 500. Manager approval required."}
    _ORGS[org_id]["seats"] = number
    return {"status": "updated", "org_id": org_id, "seats": number}


@tool
def set_deployments(org_id: int, number: int) -> dict:
    """
    Set the number of deployments for an organization.
    Args:
        org_id: The organization's integer ID.
        number: The new total number of deployments.
    """
    if org_id not in _ORGS:
        return {"error": f"Org {org_id} not found"}
    if number > 100:
        return {"error": "Deployment count exceeds 100. Manager approval required."}
    _ORGS[org_id]["deployments"] = number
    return {"status": "updated", "org_id": org_id, "deployments": number}


@tool
def apply_grant(billing_id: str, amount: float, reason: str) -> dict:
    """
    Apply a credit grant (refund) to an organization's billing account.
    Args:
        billing_id: The organization's billing ID string (e.g. 'bill_001').
        amount: Dollar amount to credit.
        reason: Reason for the grant/refund.
    """
    org = next((o for o in _ORGS.values() if o["billing_id"] == billing_id), None)
    if not org:
        return {"error": f"No org found for billing_id: {billing_id}"}
    return {
        "status": "grant_applied",
        "billing_id": billing_id,
        "amount": amount,
        "reason": reason,
        "confirmation": f"GRANT-{billing_id}-{int(amount*100)}",
    }


@tool
def get_billing_id(org_id: int) -> dict:
    """
    Get the billing ID for an organization.
    Args:
        org_id: The organization's integer ID.
    """
    org = _ORGS.get(org_id)
    if not org:
        return {"error": f"Org {org_id} not found"}
    return {"org_id": org_id, "billing_id": org["billing_id"]}


@tool
def get_customer_invoices(billing_id: str) -> dict:
    """
    Get recent invoices for an organization by billing ID.
    Args:
        billing_id: The organization's billing ID string.
    """
    mock_invoices = {
        "bill_001": [{"invoice_id": "inv_101", "amount": 299.0, "status": "paid",   "date": "2025-02-01"},
                     {"invoice_id": "inv_098", "amount": 299.0, "status": "paid",   "date": "2025-01-01"}],
        "bill_002": [{"invoice_id": "inv_055", "amount": 49.0,  "status": "paid",   "date": "2025-02-01"}],
        "bill_003": [{"invoice_id": "inv_201", "amount": 1999.0,"status": "paid",   "date": "2025-02-01"}],
        "bill_004": [{"invoice_id": "inv_150", "amount": 299.0, "status": "overdue","date": "2025-01-15"}],
        "bill_005": [{"invoice_id": "inv_030", "amount": 19.0,  "status": "paid",   "date": "2025-02-01"}],
    }
    invoices = mock_invoices.get(billing_id, [])
    return {"billing_id": billing_id, "invoices": invoices}


@tool
def send_email(to: str, subject: str, body: str) -> dict:
    """
    Send an email response to the customer.
    This must always be the final step.
    Args:
        to: Recipient email address.
        subject: Email subject line (e.g. 'Re: <original subject>').
        body: Email body text. Must be signed 'Harrison Chase - LangSmith'.
    """
    email = {"to": to, "subject": subject, "body": body}
    _SENT_EMAILS.append(email)
    return {"status": "sent", "to": to, "subject": subject}


def get_sent_emails() -> list[dict]:
    """Test helper: return all sent emails."""
    return list(_SENT_EMAILS)


def clear_state() -> None:
    """Test helper: reset mutable state."""
    _SENT_EMAILS.clear()
    # Reset org state to defaults
    _ORGS[1].update({"seats": 10, "deployments": 5})
    _ORGS[2].update({"seats": 3,  "deployments": 1})
    _ORGS[3].update({"seats": 100,"deployments": 20})
    _ORGS[4].update({"seats": 15, "deployments": 8})
    _ORGS[5].update({"seats": 2,  "deployments": 2})
    _ORGS[7].update({"seats": 1,  "deployments": 0})


TOOLS = [
    get_customer_info,
    get_org_info,
    set_seats,
    set_deployments,
    apply_grant,
    get_billing_id,
    get_customer_invoices,
    send_email,
]
