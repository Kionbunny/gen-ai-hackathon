"""
LangGraph State definition — the shared state object passed between all agents.
This is the single source of truth as the ticket flows through the graph.
"""
from typing import TypedDict, Optional, List, Dict, Any, Annotated
from langchain_core.messages import BaseMessage
import operator


class TicketState(TypedDict):
    """
    Shared state for the multi-agent IT helpdesk workflow.
    Each agent reads from and writes to this state.
    """
    # starting with input
    ticket_id: str
    raw_message: str
    user_id: str
    user_email: Optional[str]
    channel: str

    # starting with classification agent outputs
    intent: Optional[str]
    category: Optional[str]
    priority: Optional[str]
    urgency: Optional[str]
    affected_system: Optional[str]
    user_impact: Optional[str]
    entities: Dict[str, Any]
    is_duplicate: bool
    duplicate_of: Optional[str]

    # starting with planning agent outputs
    resolution_plan: List[str]
    required_tools: List[str]
    confidence_score: float
    auto_resolve: bool
    kb_articles_found: List[str]
    kb_content: str  # Full KB text retrieved for context

    # starting with action agent outputs
    resolution_steps_taken: List[Dict[str, Any]]
    resolution_outcome: Optional[str]  # "success" | "partial" | "failed"
    resolution_message: Optional[str]
    retry_count: int

    # starting with reflection agent outputs
    resolution_verified: bool
    follow_up_scheduled: bool
    reasoning_trace: Annotated[List[str], operator.add]  # append-only log

    # starting with escalation agent outputs
    escalated: bool
    escalation_summary: Optional[str]
    escalation_team: Optional[str]
    assigned_engineer: Optional[str]

    # starting with conversation history
    messages: Annotated[List[BaseMessage], operator.add]

    # starting with status and metadata
    status: str
    error: Optional[str]
    current_node: Optional[str]
