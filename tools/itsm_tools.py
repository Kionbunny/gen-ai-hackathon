"""
ITSM (IT Service Management) Tools — Simulated ticketing system integration.
In production these connect to ServiceNow, Jira Service Desk, Freshservice, etc.
"""
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# In-memory ticket store for hackathon demo
_ticket_store: dict = {}


def create_ticket(
    ticket_id: str,
    user_id: str,
    message: str,
    priority: str = "medium",
    category: str = "other",
) -> dict:
    """Create a new ticket record in the ITSM system."""
    logger.info(f"[ITSM] create_ticket: {ticket_id}")
    _ticket_store[ticket_id] = {
        "ticket_id": ticket_id,
        "user_id": user_id,
        "message": message,
        "priority": priority,
        "category": category,
        "status": "open",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
        "history": [],
    }
    return {"success": True, "ticket_id": ticket_id, "message": "Ticket created"}


def update_ticket_status(
    ticket_id: str,
    status: str,
    resolution_notes: str = "",
) -> dict:
    """Update the status of an existing ticket."""
    logger.info(f"[ITSM] update_ticket_status: {ticket_id} → {status}")
    if ticket_id in _ticket_store:
        _ticket_store[ticket_id]["status"] = status
        _ticket_store[ticket_id]["updated_at"] = datetime.utcnow().isoformat()
        _ticket_store[ticket_id]["history"].append({
            "timestamp": datetime.utcnow().isoformat(),
            "status": status,
            "notes": resolution_notes,
        })
    return {"success": True, "ticket_id": ticket_id, "new_status": status}


def get_ticket(ticket_id: str) -> dict:
    """Retrieve ticket details from the ITSM system."""
    ticket = _ticket_store.get(ticket_id)
    if not ticket:
        return {"success": False, "error": f"Ticket {ticket_id} not found"}
    return {"success": True, "ticket": ticket}


def create_escalation_record(
    ticket_id: str,
    team: str,
    assigned_to: str,
    summary: str,
    priority: str = "medium",
) -> dict:
    """Create an escalation record in the ITSM system."""
    logger.info(f"[ITSM] create_escalation: {ticket_id} → {team}")
    if ticket_id in _ticket_store:
        _ticket_store[ticket_id]["escalation"] = {
            "team": team,
            "assigned_to": assigned_to,
            "summary": summary,
            "escalated_at": datetime.utcnow().isoformat(),
            "priority": priority,
        }
    return {
        "success": True,
        "ticket_id": ticket_id,
        "escalation_id": f"ESC-{ticket_id}",
        "assigned_to": assigned_to,
        "team": team,
    }


def schedule_follow_up(ticket_id: str, user_id: str, delay_hours: int = 2) -> dict:
    """Schedule a follow-up check for a resolved ticket."""
    follow_up_time = (datetime.utcnow() + timedelta(hours=delay_hours)).isoformat()
    logger.info(f"[ITSM] schedule_follow_up: {ticket_id} at {follow_up_time}")
    if ticket_id in _ticket_store:
        _ticket_store[ticket_id]["follow_up_at"] = follow_up_time
        _ticket_store[ticket_id]["follow_up_user"] = user_id
    return {
        "success": True,
        "ticket_id": ticket_id,
        "follow_up_scheduled_at": follow_up_time,
    }


def check_duplicate_ticket(user_id: str, intent: str) -> dict:
    """Check if a similar open ticket already exists for this user."""
    duplicates = [
        t for t in _ticket_store.values()
        if t.get("user_id") == user_id and t.get("status") in ("open", "in_progress")
    ]
    return {
        "success": True,
        "has_duplicate": len(duplicates) > 0,
        "duplicate_ticket_ids": [t["ticket_id"] for t in duplicates],
    }
