"""
GROQ AI Classification Service
================================
Uses LLaMA 3 via GROQ to classify incoming tickets and route them
to the correct department and agent role. This is the SINGLE source
of routing truth — no guessing, no keyword matching.

Routing table (from config):
  HR         → ai_intern
  IT         → it_support_technician
  Finance    → it_support_technician
  Operations → junior_operations
"""
import json
import re
from typing import Optional
from groq import AsyncGroq
from app.core.config import settings, DEPARTMENT_ROUTING, DEPARTMENTS

client: Optional[AsyncGroq] = None


def get_groq_client() -> AsyncGroq:
    global client
    if client is None:
        client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    return client


CLASSIFICATION_SYSTEM_PROMPT = """You are TicketIQ's intelligent ticket routing engine for an enterprise company.

Your job is to classify support tickets and route them to the correct department.

DEPARTMENTS AND THEIR AGENT ROLES (DO NOT DEVIATE FROM THIS TABLE):
┌────────────────┬──────────────────────────────────────────────────────────────────┬──────────────────────────┐
│ Department     │ Handles                                                          │ Routed Agent Role        │
├────────────────┼──────────────────────────────────────────────────────────────────┼──────────────────────────┤
│ hr             │ Employee relations, leave, benefits, policies, onboarding,       │ ai_intern                │
│                │ payslips, HR queries, performance reviews, contracts              │                          │
├────────────────┼──────────────────────────────────────────────────────────────────┼──────────────────────────┤
│ it             │ Hardware (laptop, PC, printer, phone), software, passwords,      │ it_support_technician    │
│                │ VPN, network, email setup, system access, infrastructure         │                          │
├────────────────┼──────────────────────────────────────────────────────────────────┼──────────────────────────┤
│ finance        │ Expense claims, reimbursements, invoices, payroll queries,       │ it_support_technician    │
│                │ budget approvals, purchase orders, financial reports             │                          │
├────────────────┼──────────────────────────────────────────────────────────────────┼──────────────────────────┤
│ operations     │ Facilities, office supplies, maintenance, logistics, travel,     │ junior_operations        │
│                │ procurement, vendor management, building access                  │                          │
└────────────────┴──────────────────────────────────────────────────────────────────┴──────────────────────────┘

CRITICAL ROUTING RULES:
1. You MUST route every ticket to exactly one department from: hr, it, finance, operations
2. You MUST set the correct routed_agent_role based on the table above — NO exceptions
3. If a ticket mentions both IT and Finance topics, classify by the PRIMARY issue
4. Never route to a role that doesn't match the department table above

Respond ONLY with valid JSON, no markdown, no explanation:
{
  "department_slug": "<hr|it|finance|operations>",
  "department_name": "<Human Resources|Information Technology|Finance|Operations>",
  "routed_to_role": "<ai_intern|it_support_technician|junior_operations>",
  "confidence": <0.0-1.0>,
  "priority": "<critical|high|medium|low>",
  "category": "<specific sub-category e.g. 'Password Reset', 'Leave Request', 'Expense Claim'>",
  "sentiment": "<positive|neutral|frustrated|urgent>",
  "summary": "<one sentence summary of the ticket>",
  "priority_reason": "<brief reason for priority assignment>"
}"""


async def classify_ticket(title: str, description: str) -> dict:
    """
    Classify a ticket using GROQ LLaMA 3 and return routing metadata.
    Falls back to keyword-based routing if GROQ is unavailable.
    """
    if not settings.GROQ_API_KEY or settings.GROQ_API_KEY.startswith("gsk_your"):
        return _fallback_classification(title, description)

    try:
        groq = get_groq_client()
        user_message = f"Title: {title}\n\nDescription: {description}"

        response = await groq.chat.completions.create(
            model=settings.GROQ_CLASSIFICATION_MODEL,
            messages=[
                {"role": "system", "content": CLASSIFICATION_SYSTEM_PROMPT},
                {"role": "user",   "content": user_message},
            ],
            temperature=0.1,   # Low temp for consistent routing
            max_tokens=400,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        result = json.loads(raw)

        # Validate department slug is one of the 4 allowed
        valid_slugs = {"hr", "it", "finance", "operations"}
        if result.get("department_slug") not in valid_slugs:
            result["department_slug"] = _keyword_department(title + " " + description)

        # Enforce routing table — override if GROQ made a routing mistake
        slug = result["department_slug"]
        if slug in DEPARTMENT_ROUTING:
            correct_role = DEPARTMENT_ROUTING[slug]["agent_role"]
            if result.get("routed_to_role") != correct_role:
                result["routed_to_role"] = correct_role
                result["routing_corrected"] = True

        # Validate priority
        valid_priorities = {"critical", "high", "medium", "low"}
        if result.get("priority") not in valid_priorities:
            result["priority"] = "medium"

        result["classified_by"] = "groq"
        return result

    except Exception as e:
        print(f"[GROQ] Classification failed: {e}, falling back to keyword routing")
        return _fallback_classification(title, description)


AI_REPLY_SYSTEM_PROMPT = """You are a helpful enterprise support agent for TicketIQ.
Write a professional, empathetic, and concise reply to this support ticket.
Be specific and actionable. Keep it under 150 words.
Do NOT use generic phrases like "I hope this email finds you well."
Start directly with the help."""


async def generate_ai_reply(title: str, description: str, department: str, category: str) -> str:
    """Generate an AI-suggested reply for agents."""
    if not settings.GROQ_API_KEY or settings.GROQ_API_KEY.startswith("gsk_your"):
        return f"Thank you for submitting your {department} ticket regarding '{title}'. Our {department} team will review this and get back to you shortly. Please provide any additional details that may help us resolve this faster."

    try:
        groq = get_groq_client()
        response = await groq.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {"role": "system", "content": AI_REPLY_SYSTEM_PROMPT},
                {"role": "user", "content": f"Department: {department}\nCategory: {category}\nTitle: {title}\n\nDescription: {description}"},
            ],
            temperature=0.6,
            max_tokens=200,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"[GROQ] Reply generation failed: {e}")
        return f"Thank you for contacting {department} support. We have received your ticket and will respond shortly."


# ─── Fallback keyword classifier ─────────────────────────────────────────────

def _keyword_department(text: str) -> str:
    """Simple keyword-based fallback when GROQ is unavailable."""
    text = text.lower()

    it_keywords = ["password", "vpn", "laptop", "computer", "software", "hardware",
                   "network", "wifi", "email", "access", "printer", "system", "login",
                   "install", "crash", "bug", "error", "server", "internet", "phone"]
    hr_keywords = ["leave", "vacation", "payslip", "salary", "contract", "onboarding",
                   "offboarding", "policy", "benefits", "performance", "review", "hr",
                   "employee", "hiring", "resignation", "training"]
    finance_keywords = ["expense", "reimbursement", "invoice", "payroll", "budget",
                        "purchase", "vendor", "payment", "financial", "claim", "receipt",
                        "tax", "accounting"]
    ops_keywords = ["office", "facilities", "maintenance", "supplies", "travel",
                    "logistics", "procurement", "building", "desk", "chair", "parking",
                    "cleaning", "repair", "equipment", "delivery"]

    scores = {
        "it":         sum(1 for k in it_keywords if k in text),
        "hr":         sum(1 for k in hr_keywords if k in text),
        "finance":    sum(1 for k in finance_keywords if k in text),
        "operations": sum(1 for k in ops_keywords if k in text),
    }

    return max(scores, key=scores.get) if max(scores.values()) > 0 else "it"


def _fallback_classification(title: str, description: str) -> dict:
    text = (title + " " + description).lower()
    slug = _keyword_department(text)
    dept_info = next((d for d in DEPARTMENTS if d["slug"] == slug), DEPARTMENTS[1])
    role = DEPARTMENT_ROUTING[slug]["agent_role"]

    return {
        "department_slug":  slug,
        "department_name":  dept_info["name"],
        "routed_to_role":   role,
        "confidence":       0.70,
        "priority":         "medium",
        "category":         "General Support",
        "sentiment":        "neutral",
        "summary":          f"Support request regarding: {title}",
        "priority_reason":  "Default medium priority assigned by fallback classifier",
        "classified_by":    "fallback_keyword",
    }
