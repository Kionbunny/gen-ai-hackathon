"""
Ticket Routes — Submit and query IT support tickets.
"""

import logging
from fastapi import APIRouter, HTTPException

from models.ticket import (
    TicketCreateRequest,
    TicketResponse,
    TicketStatusResponse,
    TicketStatus,
)
from workflows.helpdesk_workflow import process_ticket
from tools.itsm_tools import get_ticket

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/", response_model=TicketResponse, status_code=201)
async def submit_ticket(request: TicketCreateRequest):
    """
    Submit a new IT support ticket. The agentic AI pipeline will:
    1. Classify the ticket
    2. Search the knowledge base
    3. Attempt autonomous resolution
    4. Escalate to a human engineer if needed
    """
    logger.info(f"New ticket from user: {request.user_id}")

    try:
        final_state = process_ticket(
            message=request.message,
            user_id=request.user_id,
            user_email=request.user_email,
            channel=request.channel,
        )
    except Exception as e:
        logger.error(f"Ticket processing failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to process ticket: {str(e)}"
        )

    return TicketResponse(
        ticket_id=final_state["ticket_id"],
        status=final_state.get("status", "open"),
        priority=final_state.get("priority"),
        category=final_state.get("category"),
        message=final_state.get("resolution_message")
        or (
            "Your ticket has been received and escalated to our support team."
            if final_state.get("escalated")
            else "Your ticket has been processed."
        ),
        auto_resolved=final_state.get("resolution_verified", False),
        escalated=final_state.get("escalated", False),
        escalation_team=final_state.get("escalation_team"),
        confidence_score=final_state.get("confidence_score", 0.0),
    )


@router.get("/{ticket_id}", response_model=TicketStatusResponse)
async def get_ticket_status(ticket_id: str):
    """Retrieve the current status of a support ticket."""
    result = get_ticket(ticket_id)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")

    ticket = result["ticket"]
    return TicketStatusResponse(
        ticket_id=ticket["ticket_id"],
        status=ticket.get("status", "open"),
        created_at=ticket["created_at"],
        updated_at=ticket["updated_at"],
        category=ticket.get("category"),
        priority=ticket.get("priority"),
        resolution_message=ticket.get("resolution_message"),
        escalated="escalation" in ticket,
        assigned_engineer=ticket.get("escalation", {}).get("assigned_to"),
    )
