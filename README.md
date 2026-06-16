# AI-Powered IT Helpdesk Agent
### Hackathon Submission — Agentic AI | IT Operations / Enterprise Support

> **Autonomous ticket classification and resolution using a multi-agent Perceive → Plan → Act → Reflect pipeline with confidence-gated human escalation.**

---

## Architecture Overview

```mermaid
flowchart TD
    USER([👤 Employee / User]) -->|Submit ticket via chat/API| API[FastAPI Gateway\nPOST /api/v1/tickets]
    API -->|Initialize TicketState| ORCH[LangGraph Orchestrator]

    ORCH --> CLASSIFY

    subgraph PERCEIVE ["🔍 PERCEIVE LAYER — Classification Agent"]
      CLASSIFY[Classification Agent\nLLM Classification]
        CLASSIFY --> |Extracts| CLASSIFY_OUT[Intent · Category · Priority\nUrgency · Entities]
    end

    CLASSIFY_OUT --> DUP{Duplicate\nTicket?}
    DUP -->|Yes| CLOSE[Close Duplicate\nLink to Original]
    DUP -->|No| PLAN

    subgraph PLAN_LAYER ["🧠 PLAN LAYER — Planning Agent"]
        PLAN[Planning Agent]
        PLAN --> KB[(ChromaDB\nVector Store)]
        KB --> |KB Articles Retrieved| PLAN
        PLAN --> CONF{Confidence\nScore ≥ 0.75?}
    end

    CONF -->|Yes → Auto-resolve| ACT
    CONF -->|No → Escalate| ESC

    subgraph ACT_LAYER ["⚡ ACT LAYER — Action Agent"]
      ACT[Action Agent]
        ACT --> TOOLS[IT Tools\nAD Reset · VPN · Software\nAccess Grant · Service Restart]
        ACT --> KB_ANS[LLM + KB\nAnswer Generation]
        TOOLS --> OUTCOME{Resolution\nOutcome}
    end

    OUTCOME -->|Success| REFLECT
    OUTCOME -->|Failed · Retries < Max| PLAN
    OUTCOME -->|Failed · Max Retries| ESC

    subgraph REFLECT_LAYER ["🔄 REFLECT LAYER — Reflection Agent"]
        REFLECT[Reflection Agent]
        REFLECT --> VERIFY{Verified?}
        REFLECT --> ITSM1[Update ITSM\nTicket Status]
        REFLECT --> FOLLOWUP[Schedule\nFollow-up ⏰ 2h]
    end

    VERIFY -->|Yes| END_RESOLVED([✅ Ticket Resolved\nNotify User])
    VERIFY -->|No| ESC

    subgraph HUMAN ["👨‍💻 HUMAN-IN-LOOP — Escalation Agent"]
        ESC[Escalation Agent]
        ESC --> ROUTE[Route by Category\nIAM · Network · Desktop · Collab]
        ESC --> SUMMARY[Generate Context\nSummary for Engineer]
        ESC --> NOTIFY[Notify Engineer\nSlack / PagerDuty]
        ESC --> ITSM2[Create Escalation\nRecord in ITSM]
    end

    ROUTE --> ENGINEER([👩‍💻 Human Engineer\nFull Context Handover])
    ENGINEER --> |Can override any\nagent decision| HUMAN

    CLOSE --> END_DUP([🔗 Duplicate Closed])

    style PERCEIVE fill:#e8f4fd,stroke:#2196F3
    style PLAN_LAYER fill:#f3e8fd,stroke:#9C27B0
    style ACT_LAYER fill:#e8fdf0,stroke:#4CAF50
    style REFLECT_LAYER fill:#fff8e1,stroke:#FF9800
    style HUMAN fill:#fde8e8,stroke:#F44336
```

---

## Multi-Agent System Design

| Agent | Layer | Responsibility |
|-------|-------|----------------|
| **Classification Agent** | Perceive | NLP classification of intent, category, priority, entities |
| **Planning Agent** | Plan | KB search, resolution strategy, confidence scoring |
| **Action Agent** | Act | Execute tool calls (AD, VPN, ITSM), generate KB answers |
| **Reflection Agent** | Reflect | Verify resolution, update ticket, schedule follow-up |
| **Escalation Agent** | Human-in-Loop | Route to right team with full context summary |

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| **Agent Orchestration** | LangGraph (stateful directed graph) |
| **LLM** | Azure AI Foundry (Claude Opus deployment) |
| **Knowledge Base** | ChromaDB + HuggingFace Embeddings |
| **API** | FastAPI |
| **Data Models** | Pydantic v2 |
| **ITSM** | Simulated (pluggable to ServiceNow / Jira) |

---

## Project Structure

```
hackathon-project/
├── agents/
│   ├── classification_agent.py ← Perceive: classify ticket
│   ├── planning_agent.py      ← Plan: KB search + resolution plan
│   ├── action_agent.py        ← Act: execute tools
│   ├── reflection_agent.py    ← Reflect: verify + update ITSM
│   └── escalation_agent.py    ← Human-in-Loop: escalate with context
├── workflows/
│   └── helpdesk_workflow.py   ← LangGraph graph + routing logic
├── tools/
│   ├── kb_search.py           ← Vector search + LLM answer generation
│   ├── it_tools.py            ← AD, VPN, software, access tools
│   ├── itsm_tools.py          ← Ticket create/update/escalate
│   └── notification_tools.py  ← Email, Slack, PagerDuty
├── knowledge_base/
│   ├── loader.py              ← Load articles into ChromaDB
│   ├── vectorstore.py         ← Singleton vector store
│   └── articles/              ← KB markdown articles
│       ├── password_reset.md
│       ├── vpn_issues.md
│       ├── software_install.md
│       ├── access_requests.md
│       └── email_issues.md
├── models/
│   ├── ticket.py              ← Pydantic models (Ticket, Request, Response)
│   └── state.py               ← LangGraph TicketState TypedDict
├── config/
│   ├── settings.py            ← Pydantic settings from .env
│   └── prompts.py             ← System prompts for each agent
├── prompts/
│   ├── classification.txt     ← Classification agent system prompt
│   ├── planning.txt           ← Planning agent system prompt
│   ├── resolution.txt         ← Action agent system prompt
│   ├── reflection.txt         ← Reflection agent system prompt
│   └── escalation.txt         ← Escalation agent system prompt
├── api/
│   ├── main.py                ← FastAPI app
│   └── routes/
│       ├── tickets.py         ← POST /tickets, GET /tickets/{id}
│       └── health.py          ← GET /health
├── main.py                    ← Root entrypoint (exports FastAPI app)
├── data/
│   └── sample_tickets.json    ← 8 test cases (TC-001 to TC-008)
├── tests/
│   └── test_agents.py         ← Unit + integration tests
├── requirements.txt
└── .env.example
```

---

## Agent State Flow (TicketState)

The entire pipeline shares a single `TicketState` object. Each agent reads from and writes to it:

```
TicketState {
  ticket_id, raw_message, user_id, channel     ← Input
  intent, category, priority, entities          ← Classification fills these
  resolution_plan, confidence_score, auto_resolve ← Planning fills these
  resolution_steps_taken, resolution_outcome    ← Action fills these
  resolution_verified, follow_up_scheduled      ← Reflection fills these
  escalated, escalation_summary, escalation_team ← Escalation fills these
  reasoning_trace: List[str]                    ← All agents append (audit log)
}
```

---

## Key Design Decisions

### 1. Confidence-Gated Escalation
The Planning Agent assigns a `confidence_score` (0.0–1.0). If it falls below the configurable threshold (default: 0.75), the ticket is **immediately escalated** — the AI never attempts a resolution it isn't confident about.

### 2. Retry Loop
On partial or failed resolution, the system re-enters the Planning Agent (up to `MAX_RESOLUTION_RETRIES=2`) before forcing escalation.

### 3. Full Reasoning Trace
Every agent appends to `reasoning_trace`. This gives complete auditability — the human engineer can see exactly what the AI tried, why it escalated, and what context was gathered.

### 4. Human Override
Engineers can override any agent decision by updating the ticket status directly in ITSM. The system never locks a human out of the loop.

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env and set AZURE_AI_ENDPOINT, AZURE_AI_API_KEY, AZURE_AI_DEPLOYMENT
```

### 3. Load the Knowledge Base
```bash
python -m knowledge_base.loader
```

### 4. Start the API server
```bash
uvicorn main:app --reload --port 8000
```

### 5. Submit a test ticket
```bash
curl -X POST http://localhost:8000/api/v1/tickets/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "I forgot my password and cannot log in. My username is jsmith.",
    "user_id": "emp-1001",
    "user_email": "john.smith@company.com",
    "channel": "chat"
  }'
```

### 6. Run tests
```bash
pytest tests/ -v
```

---

## Hackathon Scope Coverage

| Requirement | Status | Implementation |
|-------------|--------|---------------|
| Ticket classification & priority assignment | ✅ | `classification_agent.py` — LLM-based |
| Knowledge base retrieval & answer generation | ✅ | `planning_agent.py` + `kb_search.py` + ChromaDB |
| Human escalation with context summary | ✅ | `escalation_agent.py` — confidence-gated |
| Agentic AI (Perceive→Plan→Act→Reflect) | ✅ | `helpdesk_workflow.py` — LangGraph directed graph |
| Multi-agent system | ✅ | 5 specialized agents with shared state |

---

## Submission: 22nd June 2026
"# gen-ai-hackathon" 
