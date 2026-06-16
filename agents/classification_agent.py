"""
Classification Agent — PERCEIVE (Perception Layer)
Classifies the incoming ticket, extracts intent/entities, assigns priority.
This is the first node in the LangGraph workflow.
"""

import json
import logging
from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage

from config.llm import get_llm
from config.prompts import CLASSIFICATION_AGENT_PROMPT
from models.state import TicketState

logger = logging.getLogger(__name__)


def classification_agent(state: TicketState) -> dict[str, Any]:
    """
    Perceive Layer: Analyzes the raw ticket message and extracts structured data.

    Input:  raw_message, user_id
    Output: intent, category, priority, urgency, entities
    """

    logger.info(f"[CLASSIFICATION] Processing ticket {state['ticket_id']}")

    # create llm instance with low temperature for deterministic output
    llm = get_llm(temperature=0)

    # create a prompt template that instructs the LLM to classify the ticket and extract relevant information
    prompt = f"""
Analyze the following IT support ticket and extract structured information.

Ticket ID: {state['ticket_id']}
User ID: {state['user_id']}
Message: {state['raw_message']}

Respond ONLY with a valid JSON object with these exact fields:
{{
  "intent": "<brief description of what the user wants>",
  "category": "<one of: password_reset|vpn_issue|software_install|access_request|hardware_issue|network_issue|email_issue|other>",
  "priority": "<one of: low|medium|high|critical>",
  "urgency": "<one of: low|medium|high>",
  "entities": {{
    "username": "<extracted username or null>",
    "system_name": "<extracted system name or null>",
    "error_code": "<extracted error code or null>",
    "software_name": "<extracted software name or null>"
  }}
}}

"""

    messages = [
        SystemMessage(content=CLASSIFICATION_AGENT_PROMPT),
        HumanMessage(content=prompt),
    ]

    try:
        response = llm.invoke(messages)  # llm invocation with messages
        raw_content = response.content.strip()

        # convert the LLM response (string) to a dictionary
        data = json.loads(raw_content)

        logger.info(
            f"[CLASSIFICATION] Category={data['category']}, Priority={data['priority']}"
        )

        return {
            "intent": data["intent"],
            "category": data["category"],
            "priority": data["priority"],
            "urgency": data["urgency"],
            "entities": data["entities"],
            "current_node": "classification",
            "reasoning_trace": [
                f"[CLASSIFICATION] Classified as {data['category']} | "
                f"Priority: {data['priority']} | "
                f"Intent: {data['intent']}"
            ],
        }

    except (json.JSONDecodeError, KeyError) as e:
        logger.exception(f"[CLASSIFICATION] Failed to parse LLM response: {e}")
        return {
            "category": "other",
            "priority": "medium",
            "urgency": "medium",
            "intent": "unknown - intake parsing failed",
            "entities": {},
            "current_node": "classification",
            "error": f"Classification parsing failed: {str(e)}",
            "reasoning_trace": [f"[CLASSIFICATION] ERROR: {str(e)}"],
        }

        # "affected_system": classification_data.get("affected_system", "unknown"),
        #  "is_duplicate": classification_data.get("is_duplicate", False), "duplicate_of": classification_data.get("duplicate_of"),
        #  "status": "in_progress", "affected_system": "<system or application name, or 'unknown'>",
        # "user_impact": "<one of: single|team|department|company_wide>",

        # Strip markdown code fences if present
        # if raw_content.startswith("```"):
        #     raw_content = raw_content.split("```")[1]
        #     if raw_content.startswith("json"):
        #         raw_content = raw_content[4:]
