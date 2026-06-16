"""
Loads agent prompts from the prompts/ folder.
Each agent has its own .txt file for easy editing without touching code.
"""

from pathlib import Path

_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


def _load(filename: str) -> str:
    return (_PROMPTS_DIR / filename).read_text(encoding="utf-8")


CLASSIFICATION_AGENT_PROMPT = _load("classification.txt")
PLANNING_AGENT_PROMPT = _load("planning.txt")
ACTION_AGENT_PROMPT = _load("resolution.txt")
REFLECTION_AGENT_PROMPT = _load("reflection.txt")
ESCALATION_AGENT_PROMPT = _load("escalation.txt")
