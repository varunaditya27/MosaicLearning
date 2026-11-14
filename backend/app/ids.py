from ulid import ULID


def new_id(prefix: str) -> str:
    """Opaque prefixed ids such as usr_01H... (contracts/README.md). Clients never parse them."""
    return f"{prefix}_{ULID()}"
