from pydantic_settings import BaseSettings
from typing import List
import os

# backend/ directory — always correct regardless of working directory
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_DB_PATH = os.path.join(_BACKEND_DIR, "ticketiq.db").replace("\\", "/")


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = f"sqlite+aiosqlite:///{_DB_PATH}"

    # JWT
    SECRET_KEY: str = "change-me-in-production-this-must-be-at-least-32-chars!"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # GROQ
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama3-8b-8192"
    GROQ_CLASSIFICATION_MODEL: str = "llama3-8b-8192"

    # App
    APP_ENV: str = "development"
    CORS_ORIGINS: str = "http://localhost:3000"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


settings = Settings()

# ─── Department → Agent routing table ────────────────────────────────────────
# Defines which agent role handles each department's tickets.
# This is the single source of truth for routing logic.
DEPARTMENT_ROUTING = {
    "hr":         {"agent_role": "ai_intern",            "label": "AI Intern"},
    "it":         {"agent_role": "it_support_technician","label": "IT Support Technician"},
    "finance":    {"agent_role": "it_support_technician","label": "IT Support Technician"},
    "operations": {"agent_role": "junior_operations",    "label": "Junior Operations"},
}

# Department definitions — single source of truth
DEPARTMENTS = [
    {
        "name": "Human Resources",
        "slug": "hr",
        "color": "#8B5CF6",
        "description": "Employee relations, benefits, policies, onboarding/offboarding",
        "routed_agent_role": "ai_intern",
    },
    {
        "name": "Information Technology",
        "slug": "it",
        "color": "#3B82F6",
        "description": "Hardware, software, network, access, infrastructure support",
        "routed_agent_role": "it_support_technician",
    },
    {
        "name": "Finance",
        "slug": "finance",
        "color": "#10B981",
        "description": "Expenses, payroll, invoices, budget, reimbursements",
        "routed_agent_role": "it_support_technician",
    },
    {
        "name": "Operations",
        "slug": "operations",
        "color": "#F59E0B",
        "description": "Facilities, logistics, procurement, processes",
        "routed_agent_role": "junior_operations",
    },
]

# Agent role definitions
AGENT_ROLES = [
    {
        "role_key": "ai_intern",
        "display_name": "AI Intern",
        "handles_departments": ["hr"],
        "description": "Handles HR-related tickets; AI-assisted responses",
        "color": "#8B5CF6",
    },
    {
        "role_key": "it_support_technician",
        "display_name": "IT Support Technician",
        "handles_departments": ["it", "finance"],
        "description": "Handles IT and Finance tickets; technical and financial support",
        "color": "#3B82F6",
    },
    {
        "role_key": "junior_operations",
        "display_name": "Junior Operations",
        "handles_departments": ["operations"],
        "description": "Handles Operations tickets; facilities and logistics",
        "color": "#F59E0B",
    },
]
