"""
Reflection Agent — REFLECT Layer
Verifies resolution success, updates ticket status, schedules follow-up,
and logs the full reasoning trace for auditability.
"""
import json
import logging
from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage

from config.llm import get_llm
from config.settings import settings
from config.prompts import REFLECTION_AGENT_PROMPT
from models.state import TicketState
from tools.itsm_tools import update_ticket_status, schedule_follow_up

logger = logging.getLogger(__name__)


def reflection_agent(state: TicketState) -> dict[str, Any]:
    """
    Reflect Layer: Verifies resolution, updates ITSM, schedules follow-up.

    Input:  resolution_outcome, resolution_steps_taken, resolution_message
    Output: resolution_verified, follow_up_scheduled, status, reasoning_trace
    """
    logger.info(f"[REFLECTION] Verifying resolution for ticket {state['ticket_id']}")

    outcome = state.get("resolution_outcome", "failed")
    steps = state.get("resolution_steps_taken", [])
    retry_count = state.get("retry_count", 0)

    llm = get_llm(temperature=0)

    # Build reflection prompt
    steps_summary = json.dumps(
        [{"tool": s["tool"], "success": s["success"]} for s in steps], indent=2
    ) if steps else "No tool calls were made (KB-only resolution)"

    prompt = f"""
Review the resolution of this IT support ticket and make a quality assessment.

Ticket ID: {state['ticket_id']}
Category: {state['category']}
Priority: {state['priority']}
Original Issue: {state['raw_message']}

Resolution Outcome: {outcome}
Tool Executions:
{steps_summary}

Resolution Message to User:
{state.get('resolution_message', 'None')}

Confidence Score: {state.get('confidence_score', 0)}
Retry Count: {retry_count}

Respond ONLY with a valid JSON object:
{{
  "resolution_verified": true,
  "verification_reason": "Explanation of why this is/isn't resolved",
  "ticket_status": "resolved",
  "follow_up_needed": true,
  "follow_up_delay_hours": 2,
  "quality_score": 0.9,
  "kb_improvement_suggestion": "Consider adding article about X",
  "lessons_learned": "Key insight from this resolution"
}}

ticket_status must be one of: resolved, escalated, pending_verification, closed
"""

    messages = [
        SystemMessage(content=REFLECTION_AGENT_PROMPT),
        HumanMessage(content=prompt),
    ]

    # Defaults
    reflection_data = {
        "resolution_verified": outcome == "success",
        "verification_reason": f"Outcome was '{outcome}'",
        "ticket_status": "resolved" if outcome == "success" else "pending_verification",
        "follow_up_needed": True,
        "follow_up_delay_hours": 2,
        "quality_score": 0.8 if outcome == "success" else 0.4,
        "lessons_learned": "",
    }

    try:
        response = llm.invoke(messages)
        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        reflection_data = json.loads(raw)
    except ValueError as e:
        logger.warning(f"[REFLECTION] LLM parse failed, using defaults: {e}")

    # starting with ITSM ticket update
    new_status = reflection_data.get("ticket_status", "pending_verification")
    update_ticket_status(
        ticket_id=state["ticket_id"],
        status=new_status,
        resolution_notes=state.get("resolution_message", ""),
    )

    # starting with follow-up scheduling
    follow_up_scheduled = False
    if reflection_data.get("follow_up_needed", True) and outcome == "success":
        delay_hours = reflection_data.get("follow_up_delay_hours", 2)
        schedule_follow_up(
            ticket_id=state["ticket_id"],
            user_id=state["user_id"],
            delay_hours=delay_hours,
        )
        follow_up_scheduled = True
        logger.info(f"[REFLECTION] Follow-up scheduled in {delay_hours}h")

    resolution_verified = reflection_data.get("resolution_verified", False)
    quality_score = reflection_data.get("quality_score", 0.0)

    logger.info(f"[REFLECTION] Verified={resolution_verified}, Status={new_status}, Quality={quality_score}")

    trace_entry = (
        f"[REFLECTION] Verified: {resolution_verified} | Status: {new_status} | "
        f"Quality: {quality_score:.2f} | Follow-up: {follow_up_scheduled} | "
        f"Reason: {reflection_data.get('verification_reason', '')[:80]}"
    )
    if reflection_data.get("lessons_learned"):
        trace_entry += f" | Lessons: {reflection_data['lessons_learned'][:80]}"

    return {
        "resolution_verified": resolution_verified,
        "follow_up_scheduled": follow_up_scheduled,
        "status": new_status,
        "current_node": "reflection",
        "reasoning_trace": [trace_entry],
    }
