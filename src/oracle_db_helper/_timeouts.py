"""Shared validation for pool shutdown waits."""

from threading import TIMEOUT_MAX


def validate_close_timeout(timeout: float) -> None:
    """Reject unsupported waits before shutdown changes admission state."""
    if not 0 <= timeout <= TIMEOUT_MAX:
        raise ValueError(f"timeout must be between 0 and {TIMEOUT_MAX} seconds")
