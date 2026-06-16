from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
import uuid

# starting with enumerations


class TicketCategory(str, Enum):
    PASSWORD_RESET = "password_reset"
    VPN_ISSUE = "vpn_issue"
    SOFTWARE_INSTALL = "software_install"
    ACCESS_REQUEST = "access_request"
    HARDWARE_ISSUE = "hardware_issue"
    NETWORK_ISSUE = "network_issue"
    EMAIL_ISSUE = "email_issue"
    OTHER = "other"


class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    ESCALATED = "escalated"
    PENDING_VERIFICATION = "pending_verification"
    CLOSED = "closed"


class UserImpact(str, Enum):
    SINGLE = "single"
    TEAM = "team"
    DEPARTMENT = "department"
    COMPANY_WIDE = "company_wide"


class EscalationTeam(str, Enum):
    IAM = "identity_and_access_management"
    NETWORK_OPS = "network_operations"
    DESKTOP_SUPPORT = "desktop_support"
    COLLABORATION = "collaboration_tools"
    SECURITY = "security"
    ON_CALL = "on_call_engineer"


# starting with core ticket model


class Ticket(BaseModel):
    ticket_id: str = Field(
        default_factory=lambda: f"TKT-{uuid.uuid4().hex[:8].upper()}"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Input
    raw_message: str
    user_id: str
    user_email: Optional[str] = None
    channel: str = Field(default="chat")  # chat, email, phone, portal

    # Classification outputs
    intent: Optional[str] = None
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None
    urgency: Optional[str] = None
    affected_system: Optional[str] = None
    user_impact: Optional[UserImpact] = None
    entities: Dict[str, Any] = Field(default_factory=dict)
    is_duplicate: bool = False
    duplicate_of: Optional[str] = None

    # Planning outputs
    resolution_plan: List[str] = Field(default_factory=list)
    required_tools: List[str] = Field(default_factory=list)
    confidence_score: float = 0.0
    auto_resolve: bool = False
    kb_articles_found: List[str] = Field(default_factory=list)

    # Resolution outputs
    resolution_steps_taken: List[Dict[str, Any]] = Field(default_factory=list)
    resolution_outcome: Optional[str] = None
    resolution_message: Optional[str] = None  # Response shown to user
    retry_count: int = 0

    # Reflection outputs
    resolution_verified: bool = False
    follow_up_scheduled: bool = False
    reasoning_trace: List[str] = Field(default_factory=list)

    # Escalation outputs
    escalated: bool = False
    escalation_summary: Optional[str] = None
    escalation_team: Optional[EscalationTeam] = None
    assigned_engineer: Optional[str] = None

    # Final status
    status: TicketStatus = TicketStatus.OPEN
    closed_at: Optional[datetime] = None


# starting with API request and response models


class TicketCreateRequest(BaseModel):
    message: str = Field(
        ..., min_length=10, description="The support ticket message from the user"
    )
    user_id: str = Field(..., description="Unique user identifier")
    user_email: Optional[str] = None
    channel: str = Field(default="chat")


class TicketResponse(BaseModel):
    ticket_id: str
    status: TicketStatus
    priority: Optional[TicketPriority]
    category: Optional[TicketCategory]
    message: str  # Response to show the user
    auto_resolved: bool
    escalated: bool
    escalation_team: Optional[EscalationTeam] = None
    confidence_score: float


class TicketStatusResponse(BaseModel):
    ticket_id: str
    status: TicketStatus
    created_at: datetime
    updated_at: datetime
    category: Optional[TicketCategory]
    priority: Optional[TicketPriority]
    resolution_message: Optional[str]
    escalated: bool
    assigned_engineer: Optional[str]
