"""
Ticket Service
==============
Handles ticket creation with AI classification, department routing,
and automatic agent assignment.
"""
import uuid
import random
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.models.models import Ticket, TicketStatus, TicketPriority, User, Department
from app.services.ai.groq_service import classify_ticket
from app.core.config import DEPARTMENT_ROUTING


SLA_HOURS = {
    "critical": 4,
    "high":     24,
    "medium":   72,
    "low":      168,  # 1 week
}


async def generate_ticket_number(db: AsyncSession) -> str:
    result = await db.execute(select(func.count(Ticket.id)))
    count = result.scalar() or 0
    return f"TIQ-{count + 1001:04d}"


async def create_ticket(
    db: AsyncSession,
    title: str,
    description: str,
    submitter_id: str,
) -> Ticket:
    """
    Full ticket creation flow:
    1. AI classifies department + priority + category
    2. Find department record in DB
    3. Auto-assign to available agent in the correct role
    4. Calculate SLA deadline
    5. Persist and return ticket
    """

    # ── Step 1: AI Classification ───────────────────────────────────────────
    ai_result = await classify_ticket(title, description)

    dept_slug = ai_result.get("department_slug", "it")
    priority_str = ai_result.get("priority", "medium")

    # ── Step 2: Resolve department ──────────────────────────────────────────
    dept_result = await db.execute(
        select(Department).where(Department.slug == dept_slug, Department.is_active == True)
    )
    department = dept_result.scalar_one_or_none()

    # ── Step 3: Find best available agent ──────────────────────────────────
    routed_role = ai_result.get("routed_to_role") or (
        DEPARTMENT_ROUTING.get(dept_slug, {}).get("agent_role", "it_support_technician")
    )

    agent = await _find_available_agent(db, routed_role, dept_slug)

    # ── Step 4: Build ticket ────────────────────────────────────────────────
    priority = TicketPriority(priority_str) if priority_str in TicketPriority.__members__ else TicketPriority.medium
    sla_hours = SLA_HOURS.get(priority_str, 72)
    sla_deadline = datetime.now(timezone.utc) + timedelta(hours=sla_hours)

    ticket = Ticket(
        ticket_number    = await generate_ticket_number(db),
        title            = title,
        description      = description,
        status           = TicketStatus.assigned if agent else TicketStatus.open,
        priority         = priority,
        submitted_by_id  = uuid.UUID(submitter_id),
        department_id    = department.id if department else None,
        assigned_agent_id = agent.id if agent else None,
        ai_classification = ai_result,
        sla_deadline     = sla_deadline,
        sla_breached     = False,
    )

    db.add(ticket)
    await db.flush()

    # Reload with relationships
    result = await db.execute(
        select(Ticket)
        .options(
            selectinload(Ticket.department),
            selectinload(Ticket.submitter),
            selectinload(Ticket.assigned_agent),
        )
        .where(Ticket.id == ticket.id)
    )
    return result.scalar_one()


async def _find_available_agent(
    db: AsyncSession,
    role_key: str,
    dept_slug: str,
) -> Optional[User]:
    """
    Find an active agent whose agent_role_key matches the required role.
    Among multiple agents, pick the one with the fewest open tickets.
    """
    agents_result = await db.execute(
        select(User).where(
            User.agent_role_key == role_key,
            User.is_active == True,
        )
    )
    agents = agents_result.scalars().all()

    if not agents:
        return None

    if len(agents) == 1:
        return agents[0]

    # Load-balance: pick agent with fewest active tickets
    best_agent = None
    min_load = float("inf")

    for agent in agents:
        load_result = await db.execute(
            select(func.count(Ticket.id)).where(
                Ticket.assigned_agent_id == agent.id,
                Ticket.status.in_([TicketStatus.assigned, TicketStatus.in_progress]),
            )
        )
        load = load_result.scalar() or 0
        if load < min_load:
            min_load = load
            best_agent = agent

    return best_agent


async def get_tickets_for_user(db: AsyncSession, user: User, params: dict = None) -> list:
    """Return tickets based on user role and department access."""
    params = params or {}

    query = (
        select(Ticket)
        .options(
            selectinload(Ticket.department),
            selectinload(Ticket.submitter),
            selectinload(Ticket.assigned_agent),
        )
    )

    role = user.role.value if hasattr(user.role, 'value') else str(user.role)

    if role == "employee":
        query = query.where(Ticket.submitted_by_id == user.id)

    elif role in ("ai_intern", "it_support_technician", "junior_operations"):
        # Agents only see tickets in their departments
        agent_depts = user.agent_departments or []
        if agent_depts:
            dept_results = await db.execute(
                select(Department).where(Department.slug.in_(agent_depts))
            )
            dept_ids = [d.id for d in dept_results.scalars().all()]
            query = query.where(Ticket.department_id.in_(dept_ids))

    # admin/super_admin: see all tickets

    # Apply filters
    if params.get("status") and params["status"] != "all":
        query = query.where(Ticket.status == params["status"])
    if params.get("priority") and params["priority"] != "all":
        query = query.where(Ticket.priority == params["priority"])

    query = query.order_by(Ticket.created_at.desc())

    result = await db.execute(query)
    return result.scalars().all()
