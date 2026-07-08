def clean_entity_name(name: str) -> str:
    """Standardizes domain or variable names to uppercase."""
    return name.strip().upper() if name else ""
