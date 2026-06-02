from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text,
    ForeignKey, JSON, Enum as SAEnum, Uuid
)
from sqlalchemy.orm import relationship, DeclarativeBase
from datetime import datetime, timezone
import uuid
import enum


def utcnow():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


# ─── Enums ────────────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    employee       = "employee"
    ai_intern      = "ai_intern"
    it_support     = "it_support_technician"
    junior_ops     = "junior_operations"
    admin          = "admin"
    super_admin    = "super_admin"


class TicketStatus(str, enum.Enum):
    open             = "open"
    pending          = "pending"
    assigned         = "assigned"
    in_progress      = "in_progress"
    escalated        = "escalated"
    waiting_for_user = "waiting_for_user"
    resolved         = "resolved"
    closed           = "closed"


class TicketPriority(str, enum.Enum):
    critical = "critical"
    high     = "high"
    medium   = "medium"
    low      = "low"


# ─── Department ───────────────────────────────────────────────────────────────

class Department(Base):
    __tablename__ = "departments"

    id              = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name            = Column(String(100), nullable=False, unique=True)
    slug            = Column(String(50), nullable=False, unique=True)  # hr, it, finance, operations
    color           = Column(String(10), default="#3B82F6")
    description     = Column(Text, nullable=True)
    routed_agent_role = Column(String(50), nullable=True)  # which agent role handles this dept
    is_active       = Column(Boolean, default=True)
    created_at      = Column(DateTime(timezone=True), default=utcnow)

    users           = relationship("User", back_populates="department")
    tickets         = relationship("Ticket", back_populates="department")


# ─── User ─────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id              = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email           = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name       = Column(String(200), nullable=False)
    role            = Column(SAEnum(UserRole), nullable=False, default=UserRole.employee)
    employee_id     = Column(String(50), unique=True, nullable=True)

    # For employees: their home department
    department_id   = Column(Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    # For agents: the department(s) they serve (stored as slug list in agent_departments JSON)
    agent_departments = Column(JSON, default=list)  # e.g. ["hr"] or ["it","finance"]
    agent_role_key  = Column(String(50), nullable=True)  # ai_intern / it_support_technician / junior_operations

    job_title       = Column(String(100), nullable=True)
    office_location = Column(String(100), nullable=True)
    avatar_url      = Column(String(500), nullable=True)
    is_active       = Column(Boolean, default=True)
    permissions     = Column(JSON, default=list)
    last_login      = Column(DateTime(timezone=True), nullable=True)
    created_at      = Column(DateTime(timezone=True), default=utcnow)
    updated_at      = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    department      = relationship("Department", back_populates="users")
    submitted_tickets  = relationship("Ticket", foreign_keys="Ticket.submitted_by_id", back_populates="submitter")
    assigned_tickets   = relationship("Ticket", foreign_keys="Ticket.assigned_agent_id", back_populates="assigned_agent")
    comments           = relationship("TicketComment", back_populates="author")
    refresh_tokens     = relationship("RefreshToken", back_populates="user")


# ─── Ticket ───────────────────────────────────────────────────────────────────

class Ticket(Base):
    __tablename__ = "tickets"

    id              = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_number   = Column(String(20), unique=True, nullable=False, index=True)

    # Content
    title           = Column(String(500), nullable=False)
    description     = Column(Text, nullable=False)
    status          = Column(SAEnum(TicketStatus), default=TicketStatus.open, nullable=False)
    priority        = Column(SAEnum(TicketPriority), default=TicketPriority.medium, nullable=False)

    # Relationships
    submitted_by_id    = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    department_id      = Column(Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    assigned_agent_id  = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # AI metadata (stored as JSON)
    ai_classification  = Column(JSON, nullable=True)
    # e.g. {
    #   "department_slug": "hr",
    #   "department_name": "Human Resources",
    #   "routed_to_role": "ai_intern",
    #   "confidence": 0.95,
    #   "category": "Leave Request",
    #   "sentiment": "neutral",
    #   "priority_reason": "...",
    #   "summary": "..."
    # }

    # SLA
    sla_deadline    = Column(DateTime(timezone=True), nullable=True)
    sla_breached    = Column(Boolean, default=False)

    # Flags
    is_escalated    = Column(Boolean, default=False)
    resolution_note = Column(Text, nullable=True)

    created_at      = Column(DateTime(timezone=True), default=utcnow)
    updated_at      = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    resolved_at     = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    submitter       = relationship("User", foreign_keys=[submitted_by_id], back_populates="submitted_tickets")
    department      = relationship("Department", back_populates="tickets")
    assigned_agent  = relationship("User", foreign_keys=[assigned_agent_id], back_populates="assigned_tickets")
    comments        = relationship("TicketComment", back_populates="ticket", cascade="all, delete-orphan")
    audit_logs      = relationship("AuditLog", back_populates="ticket", cascade="all, delete-orphan")


# ─── Ticket Comment ───────────────────────────────────────────────────────────

class TicketComment(Base):
    __tablename__ = "ticket_comments"

    id          = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id   = Column(Uuid(as_uuid=True), ForeignKey("tickets.id"), nullable=False)
    author_id   = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    content     = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=False)  # Internal agent notes
    is_ai       = Column(Boolean, default=False)   # AI-generated suggestion
    created_at  = Column(DateTime(timezone=True), default=utcnow)

    ticket      = relationship("Ticket", back_populates="comments")
    author      = relationship("User", back_populates="comments")


# ─── Audit Log ────────────────────────────────────────────────────────────────

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id          = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id   = Column(Uuid(as_uuid=True), ForeignKey("tickets.id"), nullable=True)
    user_id     = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    action      = Column(String(100), nullable=False)
    details     = Column(JSON, nullable=True)
    created_at  = Column(DateTime(timezone=True), default=utcnow)

    ticket      = relationship("Ticket", back_populates="audit_logs")


# ─── Refresh Token ────────────────────────────────────────────────────────────

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id          = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id     = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    token       = Column(String(500), unique=True, nullable=False, index=True)
    expires_at  = Column(DateTime(timezone=True), nullable=False)
    revoked     = Column(Boolean, default=False)
    created_at  = Column(DateTime(timezone=True), default=utcnow)

    user        = relationship("User", back_populates="refresh_tokens")
