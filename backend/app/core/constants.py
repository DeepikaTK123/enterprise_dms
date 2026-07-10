from enum import StrEnum


class RoleName(StrEnum):
    ADMIN = "admin"
    HR = "hr"
    FINANCE = "finance"
    LEGAL = "legal"
    EMPLOYEE = "employee"


DEFAULT_ROLES: list[dict[str, str]] = [
    {"name": RoleName.ADMIN, "description": "Full system access and user management"},
    {"name": RoleName.HR, "description": "Human resources document access"},
    {"name": RoleName.FINANCE, "description": "Financial document access"},
    {"name": RoleName.LEGAL, "description": "Legal document access"},
    {"name": RoleName.EMPLOYEE, "description": "Standard employee access"},
]
