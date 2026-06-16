"""
Planning Agent — PLAN Layer
Searches the knowledge base, builds a resolution plan, identifies
required tools, and decides auto-resolve vs escalation.
"""

import json
import logging
from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage

from config.llm import get_llm
from config.prompts import PLANNING_AGENT_PROMPT
from config.settings import settings
from models.state import TicketState
from tools.kb_search import search_knowledge_base

logger = logging.getLogger(__name__)


def planning_agent(state: TicketState) -> dict[str, Any]:
    """
    Planning Layer

    Input:
        intent, category, priority, urgency, entities

    Output:
        resolution_plan, required_tools,
        confidence_score, auto_resolve
    """

    logger.info(f"[PLANNING] Building plan for ticket {state['ticket_id']}")

    # Search KB for relevant articles
    kb_results = search_knowledge_base(
        query=f"{state['intent']} {state['category']}",
        category=state["category"],
        top_k=3,
    )

    kb_content = (
        "\n\n".join(article["content"] for article in kb_results)
        if kb_results
        else "No KB articles found."
    )

    logger.info(f"[PLANNING] Found {len(kb_results)} KB articles")

    llm = get_llm(temperature=0)

    prompt = f"""
Analyze the ticket and create a resolution plan.

Ticket Details:

Intent: {state['intent']}
Category: {state['category']}
Priority: {state['priority']}
Urgency: {state['urgency']}
Entities: {json.dumps(state['entities'])}   

Knowledge Base Results:

{kb_content}

Respond ONLY with valid JSON:

{{
    "resolution_plan": [
        "step1",
        "step2",
        "step3"
    ],
    "required_tools": [
        "tool1",
        "tool2"
    ],
    "confidence_score": 0.85
}}

Confidence score must be between 0 and 1.
"""

    messages = [
        SystemMessage(content=PLANNING_AGENT_PROMPT),
        HumanMessage(content=prompt),
    ]

    try:

        response = llm.invoke(messages)

        raw_content = response.content.strip()

        # Convert JSON string → Python dictionary
        data = json.loads(raw_content)

        confidence = float(data["confidence_score"])

        auto_resolve = confidence >= settings.auto_resolve_confidence_threshold

        logger.info(
            f"[PLANNING] Confidence={confidence} | " f"AutoResolve={auto_resolve}"
        )

        return {
            "resolution_plan": data["resolution_plan"],
            "required_tools": data["required_tools"],
            "confidence_score": confidence,
            "auto_resolve": auto_resolve,
            "current_node": "planning",
            "reasoning_trace": [
                f"[PLANNING] Confidence={confidence} | " f"AutoResolve={auto_resolve}"
            ],
        }

    except (json.JSONDecodeError, KeyError, ValueError) as e:

        logger.exception(f"[PLANNING] Failed to build plan: {e}")

        return {
            "resolution_plan": [],
            "required_tools": [],
            "confidence_score": 0.0,
            "auto_resolve": False,
            "current_node": "planning",
            "reasoning_trace": [f"[PLANNING] ERROR: {str(e)}"],
        }


# # Remove markdown code fences if present
# if raw_content.startswith("```"):
#     raw_content = raw_content.split("```")[1]

#     if raw_content.startswith("json"):
#         raw_content = raw_content[4:]
# Entities: {json.dumps(state['entities'])}    it converts the entities dictionary into a JSON string format to be included in the prompt. This allows the LLM to easily parse and understand the entities associated with the ticket when generating the resolution plan.
