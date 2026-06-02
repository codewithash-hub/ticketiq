#!/usr/bin/env python3
"""
TicketIQ Enterprise — Database Seed Script
==========================================
Creates:
  - 4 departments: HR, IT, Finance, Operations
  - 3 agent accounts (ai_intern, it_support_technician, junior_operations)
  - 1 admin account
  - 4 employee accounts (one per department)
  - 20 sample tickets with realistic AI classifications

Run from project root:
  python scripts/seed_data.py
"""

import asyncio
import sys
import os
import uuid
from datetime import datetime, timedelta, timezone
import random

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

# Load .env from backend directory before importing app modules
_env_path = os.path.join(os.path.dirname(__file__), '..', 'backend', '.env')
if os.path.exists(_env_path):
    from dotenv import load_dotenv
    load_dotenv(_env_path)
    print(f"✅ Loaded environment from {_env_path}")
else:
    print(f"⚠️  No .env found at {_env_path}, using defaults (copy .env.example to .env)")

from app.db.session import AsyncSessionLocal, init_db
from app.models.models import User, UserRole, Department, Ticket, TicketStatus, TicketPriority
from app.services.auth.auth_service import hash_password
from app.core.config import DEPARTMENTS


def utcnow():
    return datetime.now(timezone.utc)


DEMO_DEPARTMENTS = [
    {
        "name": "Human Resources",
        "slug": "hr",
        "color": "#8B5CF6",
        "description": "Employee relations, benefits, policies, onboarding/offboarding, leave management",
        "routed_agent_role": "ai_intern",
    },
    {
        "name": "Information Technology",
        "slug": "it",
        "color": "#3B82F6",
        "description": "Hardware, software, network, system access, infrastructure, cybersecurity",
        "routed_agent_role": "it_support_technician",
    },
    {
        "name": "Finance",
        "slug": "finance",
        "color": "#10B981",
        "description": "Expenses, payroll, invoices, budget, reimbursements, purchase orders",
        "routed_agent_role": "it_support_technician",
    },
    {
        "name": "Operations",
        "slug": "operations",
        "color": "#F59E0B",
        "description": "Facilities, logistics, procurement, office management, maintenance",
        "routed_agent_role": "junior_operations",
    },
]

DEMO_USERS = [
    # ── Admin ──────────────────────────────────────────────────────────────
    {
        "email": "admin@ticketiq.com",
        "password": "Admin@1234",
        "full_name": "Alex Morgan",
        "role": "admin",
        "employee_id": "EMP-0001",
        "job_title": "System Administrator",
        "office_location": "Head Office — Floor 1",
        "dept_slug": None,
        "agent_role_key": None,
        "agent_departments": [],
    },
    # ── Agents ─────────────────────────────────────────────────────────────
    {
        "email": "ai.intern@ticketiq.com",
        "password": "Agent@1234",
        "full_name": "Priya Sharma",
        "role": "ai_intern",
        "employee_id": "AGT-0001",
        "job_title": "AI Intern — HR Support",
        "office_location": "HR Hub — Floor 2",
        "dept_slug": None,
        "agent_role_key": "ai_intern",
        "agent_departments": ["hr"],
    },
    {
        "email": "it.agent@ticketiq.com",
        "password": "Agent@1234",
        "full_name": "James Okafor",
        "role": "it_support_technician",
        "employee_id": "AGT-0002",
        "job_title": "IT Support Technician",
        "office_location": "IT Support Desk — Floor 1",
        "dept_slug": None,
        "agent_role_key": "it_support_technician",
        "agent_departments": ["it", "finance"],  # handles both IT and Finance
    },
    {
        "email": "ops.agent@ticketiq.com",
        "password": "Agent@1234",
        "full_name": "Naledi Dlamini",
        "role": "junior_operations",
        "employee_id": "AGT-0003",
        "job_title": "Junior Operations Agent",
        "office_location": "Operations Centre — Floor 3",
        "dept_slug": None,
        "agent_role_key": "junior_operations",
        "agent_departments": ["operations"],
    },
    # ── Employees (one per department) ──────────────────────────────────────
    {
        "email": "employee@ticketiq.com",
        "password": "Employee@1234",
        "full_name": "Sam Patel",
        "role": "employee",
        "employee_id": "EMP-1001",
        "job_title": "Marketing Specialist",
        "office_location": "Marketing — Floor 4",
        "dept_slug": "hr",   # employee belongs to HR dept
        "agent_role_key": None,
        "agent_departments": [],
    },
    {
        "email": "it.employee@ticketiq.com",
        "password": "Employee@1234",
        "full_name": "Thabo Nkosi",
        "role": "employee",
        "employee_id": "EMP-1002",
        "job_title": "Data Analyst",
        "office_location": "Analytics — Floor 2",
        "dept_slug": "it",
        "agent_role_key": None,
        "agent_departments": [],
    },
    {
        "email": "finance.employee@ticketiq.com",
        "password": "Employee@1234",
        "full_name": "Amara Diallo",
        "role": "employee",
        "employee_id": "EMP-1003",
        "job_title": "Financial Analyst",
        "office_location": "Finance — Floor 5",
        "dept_slug": "finance",
        "agent_role_key": None,
        "agent_departments": [],
    },
    {
        "email": "ops.employee@ticketiq.com",
        "password": "Employee@1234",
        "full_name": "Keanu Ferreira",
        "role": "employee",
        "employee_id": "EMP-1004",
        "job_title": "Operations Coordinator",
        "office_location": "Operations — Floor 3",
        "dept_slug": "operations",
        "agent_role_key": None,
        "agent_departments": [],
    },
]

SAMPLE_TICKETS = [
    # HR tickets → routed to ai_intern
    {"title": "Annual Leave Request for December", "description": "I would like to request annual leave from December 20 to January 3. I have 15 days remaining. Please confirm availability and process the request in the system.", "dept": "hr", "priority": "low", "category": "Leave Request", "agent_role": "ai_intern"},
    {"title": "Payslip not received for November", "description": "I have not received my payslip for the month of November. The previous months were fine. Please check and resend.", "dept": "hr", "priority": "medium", "category": "Payroll Query", "agent_role": "ai_intern"},
    {"title": "New employee onboarding documents", "description": "I started on Monday but have not received my employment contract, benefits booklet, or IT access credentials. I need these urgently to begin work.", "dept": "hr", "priority": "high", "category": "Onboarding", "agent_role": "ai_intern"},
    {"title": "Maternity leave policy clarification", "description": "I am expecting in April and need to understand the company maternity leave policy — duration, pay, and the process to apply.", "dept": "hr", "priority": "medium", "category": "Policy Query", "agent_role": "ai_intern"},
    {"title": "Performance review schedule", "description": "When will Q4 performance reviews be scheduled? I have not received any invitation from my manager.", "dept": "hr", "priority": "low", "category": "Performance Review", "agent_role": "ai_intern"},

    # IT tickets → routed to it_support_technician
    {"title": "Cannot connect to company VPN", "description": "Since yesterday morning I am unable to connect to the VPN. Error message: 'Authentication failed'. I am working from home and cannot access any internal systems.", "dept": "it", "priority": "high", "category": "VPN Issue", "agent_role": "it_support_technician"},
    {"title": "Laptop extremely slow and crashing", "description": "My Dell laptop has been crashing 3-4 times per day for the past week. It freezes during video calls and when using Excel. I have tried restarting but it continues.", "dept": "it", "priority": "high", "category": "Hardware Issue", "agent_role": "it_support_technician"},
    {"title": "Password reset for company email", "description": "I am locked out of my Microsoft 365 account after too many failed login attempts. I need a password reset urgently as I have a client presentation in 2 hours.", "dept": "it", "priority": "critical", "category": "Password Reset", "agent_role": "it_support_technician"},
    {"title": "New software installation request", "description": "I need Adobe Creative Suite installed on my workstation for the new brand project. I have manager approval from Sarah Williams (attached).", "dept": "it", "priority": "medium", "category": "Software Request", "agent_role": "it_support_technician"},
    {"title": "Printer not working on Floor 4", "description": "The shared printer on Floor 4 is showing offline. Multiple staff members cannot print. We have a board presentation tomorrow morning.", "dept": "it", "priority": "high", "category": "Hardware Issue", "agent_role": "it_support_technician"},

    # Finance tickets → routed to it_support_technician (handles finance too)
    {"title": "Expense claim not reimbursed after 30 days", "description": "I submitted an expense claim on October 15 for a client lunch totaling R1,850. It has been over 30 days and I have not been reimbursed. Claim reference: EXP-2024-0892.", "dept": "finance", "priority": "medium", "category": "Expense Claim", "agent_role": "it_support_technician"},
    {"title": "Incorrect deduction on payslip", "description": "My November payslip shows an unexpected deduction of R3,200 under 'Miscellaneous'. I have not authorised this and need a breakdown immediately.", "dept": "finance", "priority": "high", "category": "Payroll Issue", "agent_role": "it_support_technician"},
    {"title": "Purchase order approval needed", "description": "I need finance approval for a software subscription purchase order for R15,000 (annual). The renewal is due on December 1. PO number: PO-2024-1124.", "dept": "finance", "priority": "high", "category": "Purchase Order", "agent_role": "it_support_technician"},
    {"title": "Budget report for Q4 not available", "description": "The Q4 budget vs actuals report has not been uploaded to the shared drive. We need it for the board meeting on Friday.", "dept": "finance", "priority": "medium", "category": "Financial Report", "agent_role": "it_support_technician"},

    # Operations tickets → routed to junior_operations
    {"title": "Air conditioning broken in open plan office", "description": "The air conditioning in the open plan area on Floor 3 has not been working for 3 days. It is extremely uncomfortable and affecting productivity. Please arrange urgent maintenance.", "dept": "operations", "priority": "high", "category": "Facilities Maintenance", "agent_role": "junior_operations"},
    {"title": "Office supplies order needed", "description": "We are out of printer paper, A4 envelopes, and whiteboard markers in the marketing department. Please arrange a restock urgently.", "dept": "operations", "priority": "low", "category": "Office Supplies", "agent_role": "junior_operations"},
    {"title": "Building access card not working", "description": "My building access card stopped working this morning. I cannot access the parking garage or the server room which I need for my work.", "dept": "operations", "priority": "high", "category": "Building Access", "agent_role": "junior_operations"},
    {"title": "Travel booking for client visit", "description": "I need to book return flights and accommodation to Cape Town for December 12-14 for a client meeting. Please process through the company travel portal.", "dept": "operations", "priority": "medium", "category": "Travel Booking", "agent_role": "junior_operations"},
    {"title": "New desk setup for 3 new starters", "description": "We have 3 new employees starting on January 6. They need desks, chairs, monitors, and keyboards set up in the Marketing area on Floor 4.", "dept": "operations", "priority": "medium", "category": "Facilities Setup", "agent_role": "junior_operations"},
    {"title": "Kitchen appliance broken — microwave", "description": "The microwave in the 3rd floor kitchen has completely stopped working. Approximately 40 staff use this daily. Please replace or repair as soon as possible.", "dept": "operations", "priority": "low", "category": "Facilities Maintenance", "agent_role": "junior_operations"},
]


async def seed():
    print("🌱 TicketIQ Enterprise — Seeding Database...")
    await init_db()

    async with AsyncSessionLocal() as db:
        # ── Departments ─────────────────────────────────────────────────────
        print("\n📁 Creating departments...")
        dept_map = {}  # slug → Department object

        from sqlalchemy import select
        for d in DEMO_DEPARTMENTS:
            existing = await db.execute(select(Department).where(Department.slug == d["slug"]))
            dept = existing.scalar_one_or_none()
            if not dept:
                dept = Department(**{k: v for k, v in d.items()})
                db.add(dept)
                await db.flush()
                print(f"  ✅ {dept.name} → agents: {dept.routed_agent_role}")
            else:
                print(f"  ⏭  {dept.name} already exists")
            dept_map[d["slug"]] = dept

        # ── Users ────────────────────────────────────────────────────────────
        print("\n👤 Creating users...")
        user_map = {}  # email → User

        for u in DEMO_USERS:
            existing = await db.execute(select(User).where(User.email == u["email"]))
            user = existing.scalar_one_or_none()

            dept_id = dept_map[u["dept_slug"]].id if u.get("dept_slug") else None

            if not user:
                role_enum = UserRole(u["role"])
                user = User(
                    email             = u["email"],
                    hashed_password   = hash_password(u["password"]),
                    full_name         = u["full_name"],
                    role              = role_enum,
                    employee_id       = u.get("employee_id"),
                    department_id     = dept_id,
                    agent_role_key    = u.get("agent_role_key"),
                    agent_departments = u.get("agent_departments", []),
                    job_title         = u.get("job_title"),
                    office_location   = u.get("office_location"),
                    is_active         = True,
                )
                db.add(user)
                await db.flush()

                role_label = u.get("job_title", u["role"])
                print(f"  ✅ {u['full_name']} ({u['email']}) — {role_label}")
                if u.get("agent_role_key"):
                    print(f"       Handles: {u.get('agent_departments', [])}")
            else:
                print(f"  ⏭  {u['email']} already exists")

            user_map[u["email"]] = user

        # ── Tickets ──────────────────────────────────────────────────────────
        print("\n🎫 Creating sample tickets...")

        from sqlalchemy import func
        count_result = await db.execute(select(func.count(Ticket.id)))
        existing_count = count_result.scalar() or 0

        if existing_count > 0:
            print(f"  ⏭  {existing_count} tickets already exist, skipping")
        else:
            # Employees to submit tickets from
            employee_emails = ["employee@ticketiq.com", "it.employee@ticketiq.com",
                               "finance.employee@ticketiq.com", "ops.employee@ticketiq.com"]

            for i, t in enumerate(SAMPLE_TICKETS):
                dept = dept_map.get(t["dept"])
                submitter_email = employee_emails[i % len(employee_emails)]
                submitter = user_map.get(submitter_email)

                # Find the correct agent for this ticket
                agent_role = t["agent_role"]
                agent = None
                for u_data in DEMO_USERS:
                    if u_data.get("agent_role_key") == agent_role:
                        agent = user_map.get(u_data["email"])
                        break

                ticket_num = f"TIQ-{1001 + i:04d}"
                priority_val = TicketPriority(t["priority"])
                sla_map = {"critical": 4, "high": 24, "medium": 72, "low": 168}
                sla_hours = sla_map.get(t["priority"], 72)

                status_choices = [TicketStatus.open, TicketStatus.assigned, TicketStatus.in_progress, TicketStatus.resolved]
                weights = [0.2, 0.35, 0.3, 0.15]
                status = random.choices(status_choices, weights=weights)[0]

                days_ago = random.randint(0, 30)
                created = datetime.now(timezone.utc) - timedelta(days=days_ago)

                ticket = Ticket(
                    ticket_number     = ticket_num,
                    title             = t["title"],
                    description       = t["description"],
                    status            = status,
                    priority          = priority_val,
                    submitted_by_id   = submitter.id if submitter else user_map["employee@ticketiq.com"].id,
                    department_id     = dept.id if dept else None,
                    assigned_agent_id = agent.id if agent else None,
                    ai_classification = {
                        "department_slug":  t["dept"],
                        "department_name":  dept.name if dept else t["dept"],
                        "routed_to_role":   t["agent_role"],
                        "confidence":       round(random.uniform(0.85, 0.99), 2),
                        "priority":         t["priority"],
                        "category":         t["category"],
                        "sentiment":        random.choice(["neutral", "frustrated", "urgent", "positive"]),
                        "summary":          t["title"],
                        "classified_by":    "groq",
                    },
                    sla_deadline      = created + timedelta(hours=sla_hours),
                    sla_breached      = days_ago > (sla_hours / 24) and status not in (TicketStatus.resolved, TicketStatus.closed),
                    created_at        = created,
                    resolved_at       = created + timedelta(hours=random.randint(2, 48)) if status == TicketStatus.resolved else None,
                )
                db.add(ticket)

            await db.flush()
            print(f"  ✅ Created {len(SAMPLE_TICKETS)} sample tickets")

        await db.commit()

    print("\n" + "═" * 60)
    print("✅ SEED COMPLETE — TicketIQ Enterprise")
    print("═" * 60)
    print()
    print("🔑 LOGIN CREDENTIALS:")
    print()
    print("  ADMIN")
    print("    admin@ticketiq.com          Admin@1234")
    print()
    print("  AGENTS")
    print("    ai.intern@ticketiq.com      Agent@1234   (handles: HR)")
    print("    it.agent@ticketiq.com       Agent@1234   (handles: IT + Finance)")
    print("    ops.agent@ticketiq.com      Agent@1234   (handles: Operations)")
    print()
    print("  EMPLOYEES")
    print("    employee@ticketiq.com       Employee@1234")
    print("    it.employee@ticketiq.com    Employee@1234")
    print("    finance.employee@ticketiq.com  Employee@1234")
    print("    ops.employee@ticketiq.com   Employee@1234")
    print()
    print("🏢 DEPARTMENTS & ROUTING:")
    print()
    print("  HR         → AI Intern             (ai.intern@ticketiq.com)")
    print("  IT         → IT Support Technician (it.agent@ticketiq.com)")
    print("  Finance    → IT Support Technician (it.agent@ticketiq.com)")
    print("  Operations → Junior Operations     (ops.agent@ticketiq.com)")
    print()
    print("🚀 Start the backend:")
    print("   cd backend && uvicorn app.main:app --reload --port 8000")
    print()
    print("🌐 API Docs: http://localhost:8000/api/v1/docs")


if __name__ == "__main__":
    asyncio.run(seed())
