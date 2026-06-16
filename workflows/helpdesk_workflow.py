"""
LangGraph Orchestrator - the heart of the multi-agent system.
Defines the directed graph that routes tickets through the
Perceive -> Plan -> Act -> Reflect -> Human-in-the-loop pipeline.

Graph topology:
START -> classification agent -> planning agent -> action agent -> reflection agent -> END
classification agent -> close_duplicate (if duplicate)
classification agent -> planning agent (if not duplicate)
planning agent -> action agent (if confidence >= threshold)
planning agent -> escalation agent (if confidence < threshold or planning error)
action agent -> reflection agent (if success)
action agent -> planning agent (if retry is allowed)
action agent -> escalation agent (if retries exhausted)
reflection agent -> END (if verified)
reflection agent -> escalation agent (if not verified)
close_duplicate -> END
escalation agent -> END
"""
import logging
import uuid
from typing import Literal

from langgraph.graph import StateGraph, START, END

from models.state import TicketState
from agents.classification_agent import classification_agent
from agents.planning_agent import planning_agent
from agents.action_agent import action_agent
from agents.reflection_agent import reflection_agent
from agents.escalation_agent import escalation_agent
from tools.itsm_tools import create_ticket
from config.settings import settings

logger = logging.getLogger(__name__)


# Conditional Edge Functions (routing logic)

def route_after_classification(state: TicketState) -> Literal["planning", "close_duplicate"]:
    """After classification: if duplicate, close it; otherwise proceed to planning."""
    if state.get("is_duplicate"):
        logger.info(f"[ROUTER] Ticket {state['ticket_id']} is duplicate → close_duplicate")
        return "close_duplicate"
    return "planning"


def route_after_planning(state: TicketState) -> Literal["action", "escalation"]:
    """After planning: auto-resolve or escalate based on confidence score."""
    confidence = state.get("confidence_score", 0.0)
    auto_resolve = state.get("auto_resolve", False)
    error = state.get("error")

    if error:
        logger.info("[ROUTER] Planning error detected → escalation")
        return "escalation"

    if auto_resolve and confidence >= settings.auto_resolve_confidence_threshold:
        logger.info(f"[ROUTER] Confidence {confidence:.2f} >= threshold → action")
        return "action"

    logger.info(f"[ROUTER] Confidence {confidence:.2f} < threshold → escalation")
    return "escalation"


def route_after_action(state: TicketState) -> Literal["reflection", "planning", "escalation"]:
    """After action: verify success, retry on failure, or escalate."""
    outcome = state.get("resolution_outcome", "failed")
    retry_count = state.get("retry_count", 0)
    max_retries = settings.max_resolution_retries

    if outcome == "success":
        logger.info("[ROUTER] action succeeded → reflection")
        return "reflection"

    if outcome == "partial" or (outcome == "failed" and retry_count < max_retries):
        logger.info(f"[ROUTER] action {outcome}, retry {retry_count}/{max_retries} → planning")
        return "planning"

    logger.info(f"[ROUTER] action failed after {retry_count} retries → escalation")
    return "escalation"


def route_after_reflection(state: TicketState) -> Literal["__end__", "escalation"]:
    """After reflection: if verified close, otherwise escalate."""
    if state.get("resolution_verified"):
        logger.info("[ROUTER] action verified → END")
        return "__end__"
    logger.info("[ROUTER] action not verified → escalation")
    return "escalation"


# starting with utility nodes

def close_duplicate_node(state: TicketState) -> dict:
    """Close a duplicate ticket with reference to the original."""
    original_id = state.get("duplicate_of", "unknown")
    msg = (
        f"Your issue appears to already be tracked in ticket {original_id}. "
        f"We'll update you on that ticket's progress. "
        f"If this is a different issue, please provide more details."
    )
    logger.info(f"[DUPLICATE] Closing {state['ticket_id']} as duplicate of {original_id}")
    return {
        "resolution_message": msg,
        "status": "closed",
        "resolution_outcome": "duplicate",
        "reasoning_trace": [f"[DUPLICATE] Closed as duplicate of {original_id}"],
    }


# starting with graph builder

def build_helpdesk_graph() -> StateGraph:
    """Build and compile the LangGraph multi-agent workflow."""

    graph = StateGraph(TicketState)

    # starting with adding nodes
    graph.add_node("classification_agent", classification_agent)
    graph.add_node("planning_agent", planning_agent)
    graph.add_node("action_agent", action_agent)
    graph.add_node("reflection_agent", reflection_agent)
    graph.add_node("escalation_agent", escalation_agent)
    graph.add_node("duplicate_handler", close_duplicate_node)

    # starting with adding edges
    graph.add_edge(START, "classification_agent")

    graph.add_conditional_edges(
        "classification_agent",
        route_after_classification,
        {
            "planning": "planning_agent",
            "close_duplicate": "duplicate_handler",
        },
    )

    graph.add_conditional_edges(
        "planning_agent",
        route_after_planning,
        {
            "action": "action_agent",
            "escalation": "escalation_agent",
        },
    )

    graph.add_conditional_edges(
        "action_agent",
        route_after_action,
        {
            "reflection": "reflection_agent",
            "planning": "planning_agent",    # retry loop
            "escalation": "escalation_agent",
        },
    )

    graph.add_conditional_edges(
        "reflection_agent",
        route_after_reflection,
        {
            "__end__": END,
            "escalation": "escalation_agent",
        },
    )

    # starting with terminal nodes to END
    graph.add_edge("escalation_agent", END)
    graph.add_edge("duplicate_handler", END)

    return graph.compile()


# starting with public API

# Compiled graph singleton
helpdesk_graph = build_helpdesk_graph()


def process_ticket(
    message: str,
    user_id: str,
    user_email: str = None,
    channel: str = "chat",
) -> TicketState:
    """
    Main entry point: process a support ticket through the full agent pipeline.

    Returns the final TicketState after all agents have run.
    """
    ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"
    logger.info(f"[ORCHESTRATOR] Starting ticket {ticket_id} for user {user_id}")

    # Register ticket in ITSM
    create_ticket(
        ticket_id=ticket_id,
        user_id=user_id,
        message=message,
    )

    # Build initial state
    initial_state: TicketState = {
        "ticket_id": ticket_id,
        "raw_message": message,
        "user_id": user_id,
        "user_email": user_email,
        "channel": channel,
        # classification outputs (to be filled)
        "intent": None,
        "category": None,
        "priority": None,
        "urgency": None,
        "affected_system": None,
        "user_impact": None,
        "entities": {},
        "is_duplicate": False,
        "duplicate_of": None,
        # Planning outputs
        "resolution_plan": [],
        "required_tools": [],
        "confidence_score": 0.0,
        "auto_resolve": False,
        "kb_articles_found": [],
        "kb_content": "",
        # action outputs
        "resolution_steps_taken": [],
        "resolution_outcome": None,
        "resolution_message": None,
        "retry_count": 0,
        # Reflection outputs
        "resolution_verified": False,
        "follow_up_scheduled": False,
        "reasoning_trace": [f"[START] Ticket {ticket_id} received from user {user_id} via {channel}"],
        # Escalation outputs
        "escalated": False,
        "escalation_summary": None,
        "escalation_team": None,
        "assigned_engineer": None,
        # LLM messages
        "messages": [],
        # Metadata
        "status": "open",
        "error": None,
        "current_node": "start",
    }

    # Run the graph
    final_state = helpdesk_graph.invoke(initial_state)

    logger.info(
        f"[ORCHESTRATOR] Ticket {ticket_id} completed | "
        f"Status: {final_state.get('status')} | "
        f"Escalated: {final_state.get('escalated')} | "
        f"Verified: {final_state.get('resolution_verified')}"
    )

    return final_state
