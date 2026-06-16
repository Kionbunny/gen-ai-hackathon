"""
Escalation Agent — HUMAN-IN-LOOP Layer
Generates a comprehensive context summary and routes to the correct human team.
This is the confidence-gated exit to human engineers.
"""
import json
import logging
from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage

from config.llm import get_llm
from config.settings import settings
from config.prompts import ESCALATION_AGENT_PROMPT
from models.state import TicketState
from tools.itsm_tools import create_escalation_record, update_ticket_status
from tools.notification_tools import notify_engineer, notify_user

logger = logging.getLogger(__name__)


# starting with routing table from category to team
ROUTING_TABLE = {
    "password_reset": "identity_and_access_management",
    "access_request": "identity_and_access_management",
    "vpn_issue": "network_operations",
    "network_issue": "network_operations",
    "software_install": "desktop_support",
    "hardware_issue": "desktop_support",
    "email_issue": "collaboration_tools",
    "other": "desktop_support",
}


def escalation_agent(state: TicketState) -> dict[str, Any]:
    """
    Human-in-Loop Layer: Generates escalation summary and routes to human engineer.

    Input:  All state accumulated so far
    Output: escalation_summary, escalation_team, assigned_engineer, status
    """
    logger.info(f"[ESCALATION] Escalating ticket {state['ticket_id']}")

    # Determine routing
    category = state.get("category", "other")
    escalation_team = ROUTING_TABLE.get(category, "desktop_support")

    # starting with critical priority handling, also page on-call
    if state.get("priority") == "critical":
        escalation_team = "on_call_engineer"

    llm = get_llm(temperature=0.1)

    # Build the steps-taken summary
    steps_summary = "\n".join([
        f"  - {s['tool']}: {'✓' if s['success'] else '✗'} {s.get('result', {}).get('message', '')}"
        for s in state.get("resolution_steps_taken", [])
    ]) or "  - No automated actions were attempted"

    prompt = f"""
Generate a professional IT escalation summary for the support team.

=== TICKET DETAILS ===
Ticket ID: {state['ticket_id']}
User ID: {state['user_id']}
Channel: {state.get('channel', 'chat')}
Category: {category}
Priority: {state.get('priority', 'medium')}
Intent: {state.get('intent', 'unknown')}
Affected System: {state.get('affected_system', 'unknown')}
User Impact: {state.get('user_impact', 'single')}

=== ORIGINAL MESSAGE ===
{state['raw_message']}

=== AI ACTIONS TAKEN ===
{steps_summary}

=== RESOLUTION OUTCOME ===
Outcome: {state.get('resolution_outcome', 'not attempted')}
Confidence Score: {state.get('confidence_score', 0):.2f}
Retry Count: {state.get('retry_count', 0)}
KB Articles Referenced: {', '.join(state.get('kb_articles_found', [])) or 'none'}

=== REASONING TRACE ===
{chr(10).join(state.get('reasoning_trace', []))}

Escalation Reason: {"Low confidence" if state.get('confidence_score', 0) < settings.auto_resolve_confidence_threshold else "Resolution failed after retries"}

Generate a JSON response:
{{
  "escalation_summary": "Clear, professional 3-5 sentence summary for the engineer...",
  "recommended_engineer": "Senior {escalation_team.replace('_', ' ').title()} Specialist",
  "sla_risk": true,
  "time_to_sla_breach_hours": 2,
  "suggested_first_steps": ["step1", "step2"],
  "priority_note": "any time-sensitive notes"
}}
"""

    messages = [
        SystemMessage(content=ESCALATION_AGENT_PROMPT),
        HumanMessage(content=prompt),
    ]

    # Defaults in case LLM fails
    escalation_data = {
        "escalation_summary": (
            f"Ticket {state['ticket_id']} requires human review. "
            f"AI could not auto-resolve ({state.get('intent', 'unknown issue')}). "
            f"Confidence: {state.get('confidence_score', 0):.2f}. "
            f"Please review the full ticket history."
        ),
        "recommended_engineer": f"Senior {escalation_team.replace('_', ' ').title()} Specialist",
        "suggested_first_steps": [],
        "sla_risk": state.get("priority") in ["high", "critical"],
    }

    try:
        response = llm.invoke(messages)
        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        escalation_data = json.loads(raw)
    except ValueError as e:
        logger.warning(f"[ESCALATION] LLM parse failed, using defaults: {e}")

    # starting with escalation record creation in ITSM
    assigned_engineer = escalation_data.get("recommended_engineer", "Level 2 Support")
    create_escalation_record(
        ticket_id=state["ticket_id"],
        team=escalation_team,
        assigned_to=assigned_engineer,
        summary=escalation_data["escalation_summary"],
        priority=state.get("priority", "medium"),
    )

    update_ticket_status(
        ticket_id=state["ticket_id"],
        status="escalated",
        resolution_notes=f"Escalated to {escalation_team}",
    )

    # starting with notifications for engineer and user
    notify_engineer(
        team=escalation_team,
        ticket_id=state["ticket_id"],
        summary=escalation_data["escalation_summary"],
        priority=state.get("priority", "medium"),
    )
    notify_user(
        user_id=state["user_id"],
        message=(
            f"Your ticket {state['ticket_id']} has been escalated to our "
            f"{escalation_team.replace('_', ' ').title()} team. "
            f"An engineer will contact you shortly."
        ),
    )

    logger.info(f"[ESCALATION] Escalated to {escalation_team}, engineer: {assigned_engineer}")

    return {
        "escalated": True,
        "escalation_summary": escalation_data["escalation_summary"],
        "escalation_team": escalation_team,
        "assigned_engineer": assigned_engineer,
        "status": "escalated",
        "current_node": "escalation",
        "reasoning_trace": [
            f"[ESCALATION] Routed to: {escalation_team} | "
            f"Engineer: {assigned_engineer} | "
            f"SLA Risk: {escalation_data.get('sla_risk', False)} | "
            f"Summary: {escalation_data['escalation_summary'][:100]}"
        ],
    }
