CANONICAL_ROLES = {"farmer", "officer", "researcher", "admin"}
PUBLIC_ROLES = {"farmer", "officer", "researcher"}
ROLE_ALIASES = {"student": "researcher"}


def normalize_role(role: str | None) -> str:
    normalized = str(role or "").strip().lower()
    return ROLE_ALIASES.get(normalized, normalized)


def is_public_role(role: str | None) -> bool:
    return normalize_role(role) in PUBLIC_ROLES


def is_admin_role(role: str | None) -> bool:
    return normalize_role(role) == "admin"
