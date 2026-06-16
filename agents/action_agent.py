"""
Action Agent — ACT Layer
Executes the resolution plan step by step using available IT tools.
"""

import json
import logging
from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage

from config.llm import get_llm
from config.prompts import ACTION_AGENT_PROMPT
from models.state import TicketState
from tools.it_tools import (
    reset_ad_password,
    unlock_ad_account,
    check_vpn_connectivity,
    restart_vpn_service,
    install_software_package,
    grant_system_access,
    restart_service,
    check_email_queue,
)
from tools.kb_search import generate_kb_answer, search_knowledge_base
from tools.notification_tools import notify_user
from tools.itsm_tools import update_ticket_status

logger = logging.getLogger(__name__)


def _tool_search_knowledge_base(
    query: str, category: str = None, top_k: int = 3
) -> dict:
    """Wrapper to expose KB search as a tool with success semantics."""
    articles = search_knowledge_base(query=query, category=category, top_k=top_k)
    return {
        "success": True,
        "articles_found": len(articles),
        "articles": articles,
    }


def _tool_send_user_notification(
    user_id: str, message: str, channel: str = "chat"
) -> dict:
    """Wrapper for user notification tool."""
    return notify_user(user_id=user_id, message=message, channel=channel)


# starting with tool registry mapping tool name to function
TOOL_REGISTRY = {
    "reset_ad_password": reset_ad_password,
    "unlock_ad_account": unlock_ad_account,
    "check_vpn_connectivity": check_vpn_connectivity,
    "restart_vpn_service": restart_vpn_service,
    "install_software_package": install_software_package,
    "grant_system_access": grant_system_access,
    "check_email_queue": check_email_queue,
    "restart_service": restart_service,
    "search_knowledge_base": _tool_search_knowledge_base,
    "send_user_notification": _tool_send_user_notification,
    "update_ticket_status": update_ticket_status,
}


def _execute_tool(tool_name: str, params: dict) -> dict:
    """Execute a tool from the registry safely."""
    if tool_name not in TOOL_REGISTRY:
        return {"success": False, "error": f"Tool '{tool_name}' not found"}
    try:
        result = TOOL_REGISTRY[tool_name](**params)
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


def action_agent(state: TicketState) -> dict[str, Any]:
    """
    Act Layer: Executes the resolution plan and generates a user-facing response.

    Input:  resolution_plan, required_tools, kb_content, entities
    Output: resolution_steps_taken, resolution_outcome, resolution_message
    """
    logger.info(f"[ACTION] Executing plan for ticket {state['ticket_id']}")

    llm = get_llm(temperature=0.2)

    steps_taken = []

    # starting with step 1: generate a KB-based answer first
    kb_answer = generate_kb_answer(
        query=state["raw_message"],
        category=state.get("category", "other"),
        kb_content=state.get("kb_content", ""),
    )

    # starting with step 2: determine which tools to call via LLM
    tool_prompt = f"""
You are executing the action plan for this IT ticket.

Ticket: {state['raw_message']}
Category: {state['category']}
Intent: {state['intent']}
Entities: {json.dumps(state.get('entities', {}))}

Resolution Plan:
{chr(10).join(f'{i+1}. {step}' for i, step in enumerate(state.get('resolution_plan', [])))}

Knowledge Base Answer:
{kb_answer}

Required tools: {state.get('required_tools', [])}

For each tool that should be called, output a JSON array of tool calls:
[
  {{"tool": "reset_ad_password", "params": {{"username": "jdoe", "send_notification": true}}}},
  {{"tool": "send_user_notification", "params": {{"user_id": "jdoe", "message": "Your password has been reset."}}}}
]

Only include tools that are genuinely needed. If KB answer is sufficient, return an empty array [].
"""

    messages = [
        SystemMessage(
            content=ACTION_AGENT_PROMPT.format(
                available_tools=", ".join(TOOL_REGISTRY.keys())
            )
        ),
        HumanMessage(content=tool_prompt),
    ]

    tool_calls = []
    try:
        response = llm.invoke(messages)
        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        # Extract JSON array
        start = raw.find("[")
        end = raw.rfind("]") + 1
        if start != -1 and end > start:
            tool_calls = json.loads(raw[start:end])
    except ValueError as e:
        logger.warning(f"[ACTION] Could not parse tool calls: {e}")

    # starting with step 3: execute tool calls
    all_success = True
    for call in tool_calls:
        tool_name = call.get("tool", "")
        params = call.get("params", {})
        logger.info(f"[ACTION] Calling tool: {tool_name} with {params}")

        result = _execute_tool(tool_name, params)
        step_record = {
            "tool": tool_name,
            "params": params,
            "result": result,
            "success": result.get("success", False),
        }
        steps_taken.append(step_record)

        if not result.get("success", False):
            logger.warning(f"[ACTION] Tool {tool_name} failed: {result.get('error')}")
            all_success = False

    # starting with step 4: determine outcome
    if not tool_calls:
        # KB answer only
        outcome = "success"
        resolution_message = kb_answer
    elif all_success:
        outcome = "success"
        resolution_message = _build_success_message(state, kb_answer, steps_taken)
    elif any(s["success"] for s in steps_taken):
        outcome = "partial"
        resolution_message = _build_partial_message(state, steps_taken)
        all_success = False
    else:
        outcome = "failed"
        resolution_message = None
        all_success = False

    retry_count = state.get("retry_count", 0)
    if not all_success and outcome == "failed":
        retry_count += 1

    logger.info(f"[ACTION] Outcome={outcome}, Steps={len(steps_taken)}")

    return {
        "resolution_steps_taken": state.get("resolution_steps_taken", []) + steps_taken,
        "resolution_outcome": outcome,
        "resolution_message": resolution_message,
        "retry_count": retry_count,
        "current_node": "action",
        "reasoning_trace": [
            f"[ACTION] Outcome: {outcome} | Tools called: {len(tool_calls)} | "
            f"Successful: {sum(1 for s in steps_taken if s['success'])}/{len(steps_taken)}"
        ],
    }


def _build_success_message(state: TicketState, kb_answer: str, steps: list) -> str:
    tools_used = [s["tool"] for s in steps if s["success"]]
    tools_str = ", ".join(tools_used) if tools_used else "knowledge base lookup"
    return (
        f"Your issue has been resolved!\n\n"
        f"{kb_answer}\n\n"
        f"Actions taken: {tools_str}\n\n"
        f"Ticket ID: {state['ticket_id']} — Please let us know if the issue persists."
    )


def _build_partial_message(state: TicketState, steps: list) -> str:
    failed = [s["tool"] for s in steps if not s["success"]]
    return (
        f"We were able to partially resolve your issue, but some steps failed: {', '.join(failed)}. "
        f"We are escalating this to a specialist who will follow up shortly. "
        f"Ticket ID: {state['ticket_id']}"
    )
